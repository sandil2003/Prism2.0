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
    <section className="relative bg-white text-[#171717] pt-14 pb-20 px-6 md:px-12 overflow-hidden">
      <div className="max-w-5xl mx-auto flex flex-col items-center text-center">
        {/* Minimal Prism Logo Mark */}
        <div
          className={`mb-7 transition-all duration-700 ease-out ${
            mounted ? "opacity-100 scale-100" : "opacity-0 scale-95"
          }`}
        >
          <div className="w-[108px] sm:w-[128px] mx-auto">
            <InteractiveResearchLogo isHeroMode={true} priority={true} />
          </div>
        </div>

        {/* Display Headline */}
        <h1
          className={`font-display text-4xl sm:text-5xl md:text-[56px] font-bold text-[#171717] tracking-tight leading-[1.12] mb-5 transition-all duration-700 delay-100 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          Read research papers
          <br />
          with clarity.
        </h1>

        {/* Concise Supporting Copy */}
        <p
          className={`text-base sm:text-lg text-[#646873] max-w-2xl mx-auto leading-relaxed mb-8 transition-all duration-700 delay-200 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          Prism parses dense PDFs into structured 4–5 section comprehension guides tailored to your background—complete with KaTeX math intuition, extracted figures, and Zotero-style research projects.
        </p>

        {/* Clean Primary + Secondary Actions */}
        <div
          className={`flex flex-wrap items-center justify-center gap-3.5 mb-14 transition-all duration-700 delay-300 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-3"
          }`}
        >
          <Link
            href="/signup"
            className="btn-primary text-sm px-7 py-3 inline-flex items-center gap-2"
          >
            <span>Get Started</span>
            <span className="material-symbols-outlined text-[16px]">arrow_outward</span>
          </Link>

          <Link
            href="#story"
            className="inline-flex items-center gap-2 bg-white hover:bg-[#F7F8FA] text-[#171717] border border-[#E5E7EB] text-sm font-semibold px-6 py-3 rounded-full transition-colors"
          >
            <span>Explore Story</span>
            <span className="material-symbols-outlined text-[17px] text-[#646873]">
              south
            </span>
          </Link>
        </div>

        {/* Minimal Product Showcase Video */}
        <div
          id="showcase"
          className={`w-full max-w-4xl mx-auto rounded-2xl border border-[#E5E7EB] bg-white p-2 shadow-[0_24px_60px_-24px_rgba(23,23,23,0.14)] transition-all duration-700 delay-300 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-4"
          }`}
        >
          <div className="relative rounded-xl overflow-hidden bg-[#F7F8FA] aspect-video">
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

            <div className="absolute bottom-3 right-3 flex items-center gap-1.5">
              <button
                type="button"
                onClick={togglePlay}
                aria-label={isPlaying ? "Pause showcase video" : "Play showcase video"}
                className="w-8 h-8 rounded-full bg-white/90 hover:bg-white border border-[#E5E7EB] text-[#171717] flex items-center justify-center transition-colors cursor-pointer"
              >
                <span className="material-symbols-outlined text-[16px]">
                  {isPlaying ? "pause" : "play_arrow"}
                </span>
              </button>
              <button
                type="button"
                onClick={toggleMute}
                aria-label={isMuted ? "Unmute showcase video" : "Mute showcase video"}
                className="w-8 h-8 rounded-full bg-white/90 hover:bg-white border border-[#E5E7EB] text-[#171717] flex items-center justify-center transition-colors cursor-pointer"
              >
                <span className="material-symbols-outlined text-[16px]">
                  {isMuted ? "volume_off" : "volume_up"}
                </span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
