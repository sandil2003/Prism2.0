"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import InteractiveResearchLogo from "./InteractiveResearchLogo";

export default function LandingHero() {
  const [mounted, setMounted] = useState(false);
  const [isPlaying, setIsPlaying] = useState(true);
  const [isMuted, setIsMuted] = useState(true);
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    const timer = setTimeout(() => setMounted(true), 40);
    return () => clearTimeout(timer);
  }, []);

  const togglePlay = () => {
    const video = videoRef.current;
    if (!video) return;
    if (video.paused) {
      void video.play();
      setIsPlaying(true);
    } else {
      video.pause();
      setIsPlaying(false);
    }
  };

  const toggleMute = () => {
    const video = videoRef.current;
    if (!video) return;
    video.muted = !video.muted;
    setIsMuted(video.muted);
  };

  return (
    <section className="relative prism-caustic-bg text-[#161B26] pt-16 sm:pt-20 pb-24 md:pb-32 px-6 sm:px-10 lg:px-16 overflow-hidden">
      {/* Artistic diagonal spectral light beams fanning from behind the Prism */}
      <svg
        aria-hidden="true"
        viewBox="0 0 1440 720"
        className="pointer-events-none absolute inset-x-0 top-0 w-full h-[640px] opacity-60"
        preserveAspectRatio="xMidYMin slice"
      >
        <defs>
          <linearGradient id="beamRuby" x1="50%" y1="15%" x2="100%" y2="85%">
            <stop offset="0%" stopColor="#E03B68" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#E03B68" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="beamGold" x1="50%" y1="15%" x2="85%" y2="95%">
            <stop offset="0%" stopColor="#F6BE32" stopOpacity="0.24" />
            <stop offset="100%" stopColor="#F6BE32" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="beamEmerald" x1="50%" y1="15%" x2="15%" y2="95%">
            <stop offset="0%" stopColor="#3DD68C" stopOpacity="0.22" />
            <stop offset="100%" stopColor="#3DD68C" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="beamCerulean" x1="50%" y1="15%" x2="0%" y2="85%">
            <stop offset="0%" stopColor="#38B6D8" stopOpacity="0.24" />
            <stop offset="100%" stopColor="#38B6D8" stopOpacity="0" />
          </linearGradient>
        </defs>
        <polygon points="720,115 1380,480 1200,660" fill="url(#beamRuby)" />
        <polygon points="720,115 1120,680 860,720" fill="url(#beamGold)" />
        <polygon points="720,115 580,720 320,680" fill="url(#beamEmerald)" />
        <polygon points="720,115 240,660 60,480" fill="url(#beamCerulean)" />
      </svg>

      <div className="relative z-10 max-w-7xl mx-auto flex flex-col items-center text-center">
        {/* Sculpted Prism Emblem */}
        <div
          className={`mb-8 transition-all duration-700 ease-out ${
            mounted ? "opacity-100 scale-100" : "opacity-0 scale-95"
          }`}
        >
          <div className="w-[132px] sm:w-[152px] mx-auto animate-prism-drift">
            <InteractiveResearchLogo isHeroMode={true} priority={true} activeAccentHex="#BF1E4B" />
          </div>
        </div>

        {/* Expressive Editorial Headline */}
        <h1
          className={`font-editorial text-5xl sm:text-6xl lg:text-[74px] font-semibold text-[#161B26] tracking-[-0.03em] leading-[1.06] mb-6 max-w-4xl transition-all duration-700 delay-100 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          Read dense papers
          <br />
          <span className="italic font-normal prism-text-gradient">through a clearer light.</span>
        </h1>

        {/* Warm Supporting Copy */}
        <p
          className={`text-lg sm:text-xl text-[#4A5468] max-w-2xl mx-auto leading-[1.68] mb-10 transition-all duration-700 delay-200 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          Prism unfolds complex research into calm 4–5 section guides calibrated to your background—illuminating math intuition, extracted figures, and connected citations.
        </p>

        {/* Generous Ergonomic Actions */}
        <div
          className={`flex flex-wrap items-center justify-center gap-4 mb-16 transition-all duration-700 delay-300 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          <Link
            href="/signup"
            className="btn-prism min-h-[52px] text-[15px] px-8 py-3.5 inline-flex items-center gap-2.5"
          >
            <span>Start Reading Free</span>
            <span className="material-symbols-outlined text-[18px]">arrow_outward</span>
          </Link>

          <Link
            href="#story"
            className="btn-prism-ghost min-h-[52px] inline-flex items-center gap-2.5 text-[15px] px-7 py-3.5"
          >
            <span>Experience the Prism</span>
            <span className="material-symbols-outlined text-[18px] text-[#248FAD]">
              south
            </span>
          </Link>
        </div>

        {/* Floating Showcase Video inside a Soft Prismatic Halo */}
        <div
          id="showcase"
          className={`relative w-full max-w-5xl mx-auto transition-all duration-700 delay-300 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-4"
          }`}
        >
          {/* Ambient spectral aura behind showcase */}
          <div
            aria-hidden="true"
            className="absolute -inset-4 rounded-[36px] blur-2xl opacity-55 pointer-events-none"
            style={{
              background:
                "linear-gradient(120deg, rgba(224,59,104,0.20) 0%, rgba(246,190,50,0.22) 34%, rgba(61,214,140,0.20) 68%, rgba(56,182,216,0.22) 100%)",
            }}
          />

          <div className="relative rounded-[28px] p-2.5 glass-surface">
            <div className="relative rounded-[20px] overflow-hidden bg-[#161B26] aspect-video">
              <video
                ref={videoRef}
                src="/videos/prism-showcase.mp4"
                poster="/videos/prism-showcase-poster.png"
                autoPlay
                muted
                loop
                playsInline
                className="w-full h-full object-cover block"
              />

              <div className="absolute bottom-4 right-4 flex items-center gap-2">
                <button
                  type="button"
                  onClick={togglePlay}
                  aria-label={isPlaying ? "Pause showcase video" : "Play showcase video"}
                  className="w-10 h-10 rounded-full bg-white/90 hover:bg-white border border-[#E8E6DF] text-[#161B26] shadow-md flex items-center justify-center transition-all hover:scale-105 cursor-pointer"
                >
                  <span className="material-symbols-outlined text-[19px]">
                    {isPlaying ? "pause" : "play_arrow"}
                  </span>
                </button>
                <button
                  type="button"
                  onClick={toggleMute}
                  aria-label={isMuted ? "Unmute showcase video" : "Mute showcase video"}
                  className="w-10 h-10 rounded-full bg-white/90 hover:bg-white border border-[#E8E6DF] text-[#161B26] shadow-md flex items-center justify-center transition-all hover:scale-105 cursor-pointer"
                >
                  <span className="material-symbols-outlined text-[19px]">
                    {isMuted ? "volume_off" : "volume_up"}
                  </span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
