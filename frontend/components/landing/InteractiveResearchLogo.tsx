"use client";

import React, { useState } from "react";
import { FacetGroupId, Point2D, SegmentTransform } from "./types";
import { DEFAULT_TRANSFORM } from "./constants";

interface InteractiveResearchLogoProps {
  readonly transforms?: Readonly<Record<FacetGroupId, SegmentTransform>>;
  readonly activeAnchorPoint?: Point2D;
  readonly activeAccentHex?: string;
  readonly className?: string;
  readonly isHeroMode?: boolean;
  readonly priority?: boolean;
}

export default function InteractiveResearchLogo({
  transforms,
  activeAnchorPoint,
  activeAccentHex = "#BF1E4B",
  className = "w-full max-w-[420px] aspect-[600/560]",
  isHeroMode = false,
}: InteractiveResearchLogoProps) {
  const [isHovered, setIsHovered] = useState(false);

  const currentTransforms = transforms || {
    rubyApex: DEFAULT_TRANSFORM,
    westGold: DEFAULT_TRANSFORM,
    centralEmeraldRibbon: DEFAULT_TRANSFORM,
    eastEmeraldMethodology: DEFAULT_TRANSFORM,
    southeastCyanGraph: DEFAULT_TRANSFORM,
    outerFrame: DEFAULT_TRANSFORM,
  };

  const getGroupStyle = (groupId: FacetGroupId): React.CSSProperties => {
    const t = currentTransforms[groupId] || DEFAULT_TRANSFORM;
    const hoverScale = isHeroMode && isHovered ? 1.03 : 1;
    const hoverBrightness = isHeroMode && isHovered ? 1.06 : 1;

    return {
      transform: `translate3d(${t.translateX}px, ${t.translateY}px, 0) scale(${t.scale * hoverScale})`,
      opacity: t.opacity,
      filter:
        t.glowIntensity > 0
          ? `drop-shadow(0 0 ${12 * t.glowIntensity}px ${t.glowColor}) brightness(${t.brightness * hoverBrightness})`
          : `brightness(${t.brightness * hoverBrightness})`,
      transformOrigin: "300px 280px",
      transformBox: "view-box",
      transition: isHeroMode
        ? "transform 0.45s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.3s ease, filter 0.3s ease"
        : "transform 0.16s cubic-bezier(0.2, 0.8, 0.2, 1), opacity 0.2s ease, filter 0.2s ease",
      willChange: "transform, opacity, filter",
    };
  };

  return (
    <div
      className={`relative select-none ${className}`}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      {/* Multi-facet Spectral Caustic Halo behind the Prism */}
      <div
        className="absolute -inset-10 pointer-events-none rounded-full blur-3xl opacity-45 transition-all duration-700"
        style={{
          background: `radial-gradient(circle at 50% 45%, ${activeAccentHex}44 0%, rgba(246, 190, 50, 0.20) 35%, rgba(61, 214, 140, 0.18) 58%, rgba(56, 182, 216, 0.16) 76%, transparent 100%)`,
        }}
      />

      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 600 560"
        width="100%"
        height="100%"
        className="w-full h-full relative z-10 overflow-visible drop-shadow-[0_18px_36px_rgba(22,27,38,0.16)]"
      >
        <defs>
          <linearGradient id="landingFrameGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#414d63" />
            <stop offset="50%" stopColor="#2a3547" />
            <stop offset="100%" stopColor="#1f2837" />
          </linearGradient>

          <linearGradient id="landingRedLeft" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#e03b68" />
            <stop offset="40%" stopColor="#bf1e4b" />
            <stop offset="100%" stopColor="#931338" />
          </linearGradient>
          <linearGradient id="landingRedRight" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#b0163e" />
            <stop offset="60%" stopColor="#7e0d29" />
            <stop offset="100%" stopColor="#54081b" />
          </linearGradient>

          <linearGradient id="landingYellowTop" x1="20%" y1="0%" x2="80%" y2="100%">
            <stop offset="0%" stopColor="#ffe875" />
            <stop offset="45%" stopColor="#f6be32" />
            <stop offset="100%" stopColor="#d89617" />
          </linearGradient>
          <linearGradient id="landingYellowBot" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#efb025" />
            <stop offset="60%" stopColor="#d18610" />
            <stop offset="100%" stopColor="#b26707" />
          </linearGradient>

          <linearGradient id="landingGreenTopRight" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#3dd68c" />
            <stop offset="60%" stopColor="#1eb36e" />
            <stop offset="100%" stopColor="#138b53" />
          </linearGradient>
          <linearGradient id="landingGreenMidRight" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#1baa67" />
            <stop offset="60%" stopColor="#0f7e4a" />
            <stop offset="100%" stopColor="#095732" />
          </linearGradient>
          <linearGradient id="landingGreenBandTop" x1="0%" y1="100%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#48db94" />
            <stop offset="50%" stopColor="#2cc47d" />
            <stop offset="100%" stopColor="#1ba867" />
          </linearGradient>
          <linearGradient id="landingGreenBandBot" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#1ba162" />
            <stop offset="50%" stopColor="#127f4c" />
            <stop offset="100%" stopColor="#0a5c36" />
          </linearGradient>

          <linearGradient id="landingCyanTop" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#38b6d8" />
            <stop offset="60%" stopColor="#248fad" />
            <stop offset="100%" stopColor="#14667d" />
          </linearGradient>
          <linearGradient id="landingCyanBot" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#46c8eb" />
            <stop offset="50%" stopColor="#2ba3ce" />
            <stop offset="100%" stopColor="#1d7fa3" />
          </linearGradient>

          <filter id="landingSoftGlow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="2" result="blur" />
            <feComposite in="SourceGraphic" in2="blur" operator="over" />
          </filter>
        </defs>

        <g id="official-prism-logo">
          <g id="frame-chassis" style={getGroupStyle("outerFrame")}>
            <polygon
              points="300,32 546,458 54,458"
              fill="url(#landingFrameGrad)"
              stroke="#1e2634"
              strokeWidth="3"
              strokeLinejoin="round"
            />
            <polygon points="300,48 532,450 68,450" fill="#ffffff" />
          </g>

          <g id="group-ruby-apex" style={getGroupStyle("rubyApex")}>
            <polygon points="300,56 248,168 300,274" fill="url(#landingRedLeft)" />
            <polygon points="300,56 300,274 352,168" fill="url(#landingRedRight)" />
            <line
              x1="300"
              y1="56"
              x2="300"
              y2="274"
              stroke="#ffffff"
              strokeWidth="1.8"
              opacity="0.8"
              strokeLinecap="round"
              filter="url(#landingSoftGlow)"
            />
            <line
              x1="300"
              y1="56"
              x2="248"
              y2="168"
              stroke="#ffffff"
              strokeWidth="1.2"
              opacity="0.6"
              strokeLinecap="round"
            />
            <line
              x1="300"
              y1="56"
              x2="352"
              y2="168"
              stroke="#ffffff"
              strokeWidth="1.2"
              opacity="0.5"
              strokeLinecap="round"
            />
          </g>

          <g id="group-west-gold" style={getGroupStyle("westGold")}>
            <polygon points="248,168 300,274 200,296 142,328" fill="url(#landingYellowTop)" />
            <polygon points="248,168 142,328 76,444 200,296" fill="url(#landingYellowBot)" />
          </g>

          <g id="group-emerald-ribbon" style={getGroupStyle("centralEmeraldRibbon")}>
            <polygon points="76,444 200,296 300,274 326,300 178,382" fill="url(#landingGreenBandTop)" />
            <polygon points="76,444 178,382 326,300 406,276 364,396 300,444" fill="url(#landingGreenBandBot)" />
            <line x1="76" y1="444" x2="200" y2="296" stroke="#ffffff" strokeWidth="1.5" opacity="0.6" />
            <line x1="200" y1="296" x2="300" y2="274" stroke="#ffffff" strokeWidth="1.5" opacity="0.7" />
            <line x1="76" y1="444" x2="178" y2="382" stroke="#a7f3d0" strokeWidth="1.8" opacity="0.8" />
            <line x1="178" y1="382" x2="326" y2="300" stroke="#a7f3d0" strokeWidth="1.8" opacity="0.8" />
            <line x1="326" y1="300" x2="406" y2="276" stroke="#a7f3d0" strokeWidth="1.5" opacity="0.7" />
          </g>

          <g id="group-east-methodology" style={getGroupStyle("eastEmeraldMethodology")}>
            <polygon points="300,56 352,168 406,276 300,274" fill="url(#landingGreenTopRight)" />
            <polygon points="352,168 458,358 406,276" fill="url(#landingGreenMidRight)" />
          </g>

          <g id="group-southeast-cyan" style={getGroupStyle("southeastCyanGraph")}>
            <polygon points="406,276 458,358 364,396" fill="url(#landingCyanTop)" />
            <polygon points="458,358 524,444 300,444 364,396" fill="url(#landingCyanBot)" />
            <line x1="406" y1="276" x2="364" y2="396" stroke="#ffffff" strokeWidth="1.2" opacity="0.5" />
            <line x1="364" y1="396" x2="300" y2="444" stroke="#ffffff" strokeWidth="1.5" opacity="0.6" />
            <line x1="76" y1="444" x2="524" y2="444" stroke="#ffffff" strokeWidth="1.2" opacity="0.4" />
          </g>

          {!isHeroMode && activeAnchorPoint && (
            <g
              id="active-anchor-beacon"
              transform={`translate(${activeAnchorPoint.x}, ${activeAnchorPoint.y})`}
              className="transition-all duration-300 pointer-events-none"
            >
              <circle
                r="14"
                fill="none"
                stroke={activeAccentHex}
                strokeWidth="1.5"
                opacity="0.6"
                className="animate-ping"
              />
              <circle r="6" fill="#ffffff" stroke={activeAccentHex} strokeWidth="2.5" />
              <circle r="2.5" fill={activeAccentHex} />
            </g>
          )}
        </g>
      </svg>
    </div>
  );
}
