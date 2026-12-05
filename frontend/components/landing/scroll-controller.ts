import {
  FacetGroupId,
  IScrollProgressService,
  ResearchCharacteristic,
  ScrollProgressState,
  SegmentTransform,
} from "./types";
import { DEFAULT_TRANSFORM, RESEARCH_CHARACTERISTICS } from "./constants";

/**
 * Encapsulated Scroll Progress Service.
 * Implements deterministic scroll calculations, mathematical easing,
 * reversible stage transitions, and facet transform matrices.
 */
export class ScrollProgressService implements IScrollProgressService {
  private _characteristics: readonly ResearchCharacteristic[];
  private _isReducedMotion: boolean = false;
  private _lastState: ScrollProgressState;

  constructor(characteristics: readonly ResearchCharacteristic[] = RESEARCH_CHARACTERISTICS) {
    this._characteristics = characteristics;
    this._lastState = this._createInitialState();
  }

  public setReducedMotion(enabled: boolean): void {
    this._isReducedMotion = enabled;
  }

  public getCharacteristics(): readonly ResearchCharacteristic[] {
    return this._characteristics;
  }

  /**
   * Main calculation from DOM scroll metrics.
   */
  public update(
    scrollY: number,
    containerTop: number,
    containerHeight: number,
    viewportHeight: number
  ): ScrollProgressState {
    const scrollableDistance = containerHeight - viewportHeight;
    if (scrollableDistance <= 0) {
      return this._lastState;
    }

    // Calculate how far past containerTop the viewport top has traveled
    const distanceIntoSection = -containerTop;
    const rawProgress = distanceIntoSection / scrollableDistance;
    const clampedProgress = Math.max(0, Math.min(1, rawProgress));

    const state = this.calculateState(clampedProgress);
    this._lastState = state;
    return state;
  }

  /**
   * Pure deterministic calculation given progress in [0, 1].
   */
  public calculateState(progress: number): ScrollProgressState {
    const stageCount = this._characteristics.length;
    // Map progress to active stage index with small buffer
    const rawIndex = Math.floor(progress * stageCount);
    const activeStageIndex = Math.min(stageCount - 1, Math.max(0, rawIndex));

    const activeCharacteristic = this._characteristics[activeStageIndex];
    const activeGroupId = activeCharacteristic.facetGroupId;

    // Sub-progress within the active stage [0, 1]
    const stageSpan = 1 / stageCount;
    const stageStart = activeStageIndex * stageSpan;
    const localStageProgress = Math.min(1, Math.max(0, (progress - stageStart) / stageSpan));
    const easedLocalProgress = this._easeInOutQuad(localStageProgress);

    const transforms = this._computeFacetTransforms(
      activeGroupId,
      activeCharacteristic,
      easedLocalProgress,
      activeStageIndex === stageCount - 1 // is final convergence stage
    );

    return {
      progress,
      activeStageIndex,
      isReducedMotion: this._isReducedMotion,
      isStickyActive: progress > 0.01 && progress < 0.99,
      transforms,
    };
  }

  /**
   * Compute per-segment transforms based on active characteristic.
   */
  private _computeFacetTransforms(
    activeGroupId: FacetGroupId,
    activeCharacteristic: ResearchCharacteristic,
    localProgress: number,
    isConvergenceStage: boolean
  ): Record<FacetGroupId, SegmentTransform> {
    const groups: FacetGroupId[] = [
      "rubyApex",
      "westGold",
      "centralEmeraldRibbon",
      "eastEmeraldMethodology",
      "southeastCyanGraph",
      "outerFrame",
    ];

    const result = {} as Record<FacetGroupId, SegmentTransform>;

    // If reduced motion is active, preserve geometry without translation
    if (this._isReducedMotion) {
      for (const group of groups) {
        const isActive = group === activeGroupId || (isConvergenceStage && group !== "outerFrame");
        result[group] = {
          ...DEFAULT_TRANSFORM,
          opacity: isActive ? 1.0 : 0.65,
          brightness: isActive ? 1.1 : 0.9,
          glowIntensity: isActive ? 0.6 : 0,
          glowColor: isActive ? activeCharacteristic.accentHex : "transparent",
        };
      }
      return result;
    }

    // Displacement vectors per group when active (subtle, controlled, clearly visible)
    const displacementMap: Record<FacetGroupId, { x: number; y: number; scale: number }> = {
      rubyApex: { x: 0, y: -22, scale: 1.06 },
      westGold: { x: -22, y: -6, scale: 1.05 },
      centralEmeraldRibbon: { x: -6, y: 18, scale: 1.04 },
      eastEmeraldMethodology: { x: 18, y: -12, scale: 1.05 },
      southeastCyanGraph: { x: 22, y: 14, scale: 1.05 },
      outerFrame: { x: 0, y: 0, scale: 1.02 },
    };

    for (const group of groups) {
      const isTarget = group === activeGroupId;

      if (isConvergenceStage) {
        // In the final stage (Future Work / Convergence), all facets harmonize together
        const vector = displacementMap[group] || { x: 0, y: 0, scale: 1 };
        // Gentle breathing synthesis
        const convergenceFactor = 0.35;
        result[group] = {
          translateX: vector.x * convergenceFactor,
          translateY: vector.y * convergenceFactor,
          scale: 1.02,
          opacity: 1.0,
          brightness: 1.12,
          glowIntensity: 0.8,
          glowColor: activeCharacteristic.accentHex,
        };
      } else if (isTarget) {
        const vector = displacementMap[group];
        // Dynamic subtle movement interpolated by local stage progress
        const intensity = 0.85 + 0.15 * Math.sin(localProgress * Math.PI);
        result[group] = {
          translateX: vector.x * intensity,
          translateY: vector.y * intensity,
          scale: vector.scale,
          opacity: 1.0,
          brightness: 1.15,
          glowIntensity: 1.0,
          glowColor: activeCharacteristic.accentHex,
        };
      } else {
        // Non-active segments remain clearly visible but step back to focus attention
        result[group] = {
          translateX: 0,
          translateY: 0,
          scale: 0.985,
          opacity: 0.55,
          brightness: 0.88,
          glowIntensity: 0,
          glowColor: "transparent",
        };
      }
    }

    return result;
  }

  private _easeInOutQuad(t: number): number {
    return t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t;
  }

  private _createInitialState(): ScrollProgressState {
    const defaultTransforms = {
      rubyApex: DEFAULT_TRANSFORM,
      westGold: DEFAULT_TRANSFORM,
      centralEmeraldRibbon: DEFAULT_TRANSFORM,
      eastEmeraldMethodology: DEFAULT_TRANSFORM,
      southeastCyanGraph: DEFAULT_TRANSFORM,
      outerFrame: DEFAULT_TRANSFORM,
    };

    return {
      progress: 0,
      activeStageIndex: 0,
      isReducedMotion: false,
      isStickyActive: false,
      transforms: defaultTransforms,
    };
  }
}
