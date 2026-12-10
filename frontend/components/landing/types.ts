/**
 * Type definitions and contracts for Prism Landing Page and Interactive Logo Parallax.
 * Adheres to OOP principles, strong encapsulation, and structural typing.
 */

export type FacetGroupId =
  | "rubyApex"
  | "westGold"
  | "centralEmeraldRibbon"
  | "eastEmeraldMethodology"
  | "southeastCyanGraph"
  | "outerFrame";

export interface Point2D {
  readonly x: number;
  readonly y: number;
}

/**
 * Immutable Value Object representing GPU-accelerated transform parameters
 * for a specific SVG facet group.
 */
export interface SegmentTransform {
  readonly translateX: number;
  readonly translateY: number;
  readonly scale: number;
  readonly opacity: number;
  readonly brightness: number;
  readonly glowIntensity: number;
  readonly glowColor: string;
}

/**
 * Domain entity representing a Research Characteristic mapped to a logo region.
 */
export interface ResearchCharacteristic {
  readonly id: string;
  readonly stageIndex: number;
  readonly facetGroupId: FacetGroupId;
  readonly badge: string;
  readonly title: string;
  readonly subtitle: string;
  readonly description: string;
  readonly keyFeatures: readonly string[];
  readonly accentColor: string;
  readonly accentHex: string;
  readonly anchorPoint: Point2D;
  readonly targetRoute: string;
  readonly routeLabel: string;
}

/**
 * State object emitted by the scroll controller on each frame.
 */
export interface ScrollProgressState {
  readonly progress: number; // 0.0 to 1.0 within the section
  readonly activeStageIndex: number;
  readonly isReducedMotion: boolean;
  readonly isStickyActive: boolean;
  readonly transforms: Readonly<Record<FacetGroupId, SegmentTransform>>;
}

/**
 * Contract for the OOP Scroll Progress Service.
 */
export interface IScrollProgressService {
  update(scrollY: number, containerTop: number, containerHeight: number, viewportHeight: number): ScrollProgressState;
  calculateState(progress: number): ScrollProgressState;
  getCharacteristics(): readonly ResearchCharacteristic[];
  setReducedMotion(enabled: boolean): void;
}

/**
 * Feature capability showcase item for Section 3.
 */
export interface PlatformCapability {
  readonly id: string;
  readonly title: string;
  readonly subtitle: string;
  readonly description: string;
  readonly icon: string;
  readonly badge: string;
  readonly route: string;
  readonly previewMetric: string;
  readonly highlights: readonly string[];
}

/**
 * Node in the research transformation workflow for Section 4.
 */
export interface WorkflowStep {
  readonly stepNumber: number;
  readonly title: string;
  readonly role: string;
  readonly description: string;
  readonly icon: string;
  readonly inputArtifact: string;
  readonly outputArtifact: string;
}
