"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import InteractiveResearchLogo from "./InteractiveResearchLogo";
import PrismIcon from "@/components/ui/PrismIcon";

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
    <section className="relative bg-[#FAF9F6] text-[#161B26] pt-10 sm:pt-20 pb-14 md:pb-32 px-4 sm:px-10 lg:px-16 overflow-hidden">
      {/* Top-scoped daylight wash fading cleanly before the showcase video */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-[620px]"
        style={{
          backgroundImage:
            "radial-gradient(62% 72% at 14% 18%, rgba(224, 59, 104, 0.09) 0%, transparent 72%), radial-gradient(54% 68% at 86% 22%, rgba(246, 190, 50, 0.11) 0%, transparent 70%)",
          maskImage: "linear-gradient(to bottom, black 55%, transparent 100%)",
          WebkitMaskImage: "linear-gradient(to bottom, black 55%, transparent 100%)",
        }}
      />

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
          <div className="w-[104px] sm:w-[152px] mx-auto animate-prism-drift">
            <InteractiveResearchLogo isHeroMode={true} priority={true} activeAccentHex="#BF1E4B" />
          </div>
        </div>

        {/* Expressive Editorial Headline */}
        <h1
          className={`font-editorial text-[36px] sm:text-6xl lg:text-[74px] font-semibold text-[#161B26] tracking-[-0.03em] leading-[1.08] mb-5 sm:mb-6 max-w-4xl transition-all duration-700 delay-100 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          Read dense papers
          <br />
          <span className="italic font-normal prism-text-gradient">through a clearer light.</span>
        </h1>

        {/* Warm Supporting Copy */}
        <p
          className={`text-base sm:text-xl text-[#4A5468] max-w-2xl mx-auto leading-[1.68] mb-8 sm:mb-10 transition-all duration-700 delay-200 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          Prism unfolds complex research into a calm Summary calibrated to your background—illuminating math intuition, extracted figures, and connected citations.
        </p>

        {/* Generous Ergonomic Actions */}
        <div
          className={`flex flex-col sm:flex-row flex-wrap items-stretch sm:items-center justify-center gap-3 sm:gap-4 w-full sm:w-auto mb-12 sm:mb-16 transition-all duration-700 delay-300 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          <Link
            href="/signup"
            className="btn-prism w-full sm:w-auto justify-center min-h-[50px] sm:min-h-[52px] text-[15px] px-8 py-3.5 inline-flex items-center gap-2.5"
          >
            <span>Start Reading Free</span>
            <PrismIcon name="arrow_outward" size={18} />
          </Link>

          <Link
            href="#story"
            className="btn-prism-ghost w-full sm:w-auto justify-center min-h-[50px] sm:min-h-[52px] inline-flex items-center gap-2.5 text-[15px] px-7 py-3.5"
          >
            <span>Experience the Prism</span>
            <PrismIcon name="south" size={18} className="text-[#248FAD]" />
          </Link>
        </div>

        {/* Showcase Video */}
        <div
          id="showcase"
          className={`relative w-full max-w-5xl mx-auto transition-all duration-700 delay-300 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-4"
          }`}
        >
          <div className="relative rounded-[20px] overflow-hidden bg-white border border-[#E8E6DF] aspect-video">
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

            <div className="absolute bottom-3 right-3 sm:bottom-4 sm:right-4 flex items-center gap-2">
              <button
                type="button"
                onClick={togglePlay}
                aria-label={isPlaying ? "Pause showcase video" : "Play showcase video"}
                className="w-9 h-9 sm:w-10 sm:h-10 rounded-full bg-white/90 hover:bg-white border border-[#E8E6DF] text-[#161B26] shadow-md flex items-center justify-center transition-all hover:scale-105 cursor-pointer"
              >
                <PrismIcon name={isPlaying ? "pause" : "play_arrow"} size={18} />
              </button>
              <button
                type="button"
                onClick={toggleMute}
                aria-label={isMuted ? "Unmute showcase video" : "Mute showcase video"}
                className="w-9 h-9 sm:w-10 sm:h-10 rounded-full bg-white/90 hover:bg-white border border-[#E8E6DF] text-[#161B26] shadow-md flex items-center justify-center transition-all hover:scale-105 cursor-pointer"
              >
                <PrismIcon name={isMuted ? "volume_off" : "volume_up"} size={18} />
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
