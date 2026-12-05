"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { useOptionalPaperContext } from "@/lib/context/PaperContext";
import { useAuth } from "@/lib/context/AuthContext";

export default function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const paperContext = useOptionalPaperContext();
  const { user, logout } = useAuth();

  const papers = paperContext?.papers || [];
  const selectPaper = paperContext?.selectPaper;
  const isLandingPage = pathname === "/" || pathname === "/landing";

  const [searchQuery, setSearchQuery] = useState("");
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const searchContainerRef = useRef<HTMLDivElement>(null);

  const searchResults = papers.filter((p) => {
    if (!searchQuery.trim()) return false;
    const q = searchQuery.toLowerCase();
    return (
      p.title.toLowerCase().includes(q) ||
      (p.authors && p.authors.some((a) => a.toLowerCase().includes(q))) ||
      (p.venue && p.venue.toLowerCase().includes(q))
    );
  });

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (searchContainerRef.current && !searchContainerRef.current.contains(event.target as Node)) {
        setIsSearchOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        searchContainerRef.current?.querySelector("input")?.focus();
        setIsSearchOpen(true);
      }
      if (e.key === "Escape") setIsSearchOpen(false);
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  if (isLandingPage) {
    return (
      <header className="h-16 px-6 md:px-12 border-b border-[#E5E7EB] flex justify-between items-center bg-white sticky top-0 z-30 font-sans">
        <Link href="/" className="flex items-center gap-2.5">
          <Image src="/logo.svg" alt="Prism Logo" width={24} height={24} priority />
          <span className="text-lg font-bold tracking-tight text-[#171717]">Prism</span>
        </Link>
        <nav className="hidden md:flex items-center gap-8 text-[13px] text-[#646873] font-medium">
          <Link href="#showcase" className="hover:text-[#171717] transition-colors">Showcase</Link>
          <Link href="#story" className="hover:text-[#171717] transition-colors">Story</Link>
          <Link href="#capabilities" className="hover:text-[#171717] transition-colors">Capabilities</Link>
          <Link href="#workflow" className="hover:text-[#171717] transition-colors">Workflow</Link>
        </nav>
        <div className="flex items-center gap-4">
          <Link href="/login" className="text-[13px] font-medium text-[#646873] hover:text-[#171717]">
            Log In
          </Link>
          <Link href="/signup" className="btn-primary text-[13px] px-5 py-2 flex items-center gap-1.5">
            <span>Get Started</span>
            <span className="material-symbols-outlined text-[15px]">arrow_outward</span>
          </Link>
        </div>
      </header>
    );
  }

  const initials = (user?.name || user?.email || "PR")
    .split(" ")
    .map((s) => s[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <header className="h-16 px-5 md:px-7 border-b border-[#E5E7EB] bg-white flex justify-between items-center fixed top-0 left-0 w-full z-30 font-sans">
      {/* Brand */}
      <div className="flex items-center gap-3.5">
        <Link href="/dashboard" className="flex items-center gap-2.5 shrink-0">
          <Image src="/logo.svg" alt="Prism Logo" width={26} height={26} priority />
          <span className="text-lg font-bold tracking-tight text-[#171717] hidden sm:block">Prism</span>
        </Link>
      </div>

      {/* Global Paper Search (⌘K) */}
      <div ref={searchContainerRef} className="relative w-64 sm:w-80 md:w-96 mx-2">
        <div className="relative">
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-[#9CA3AF] text-[18px]">
            search
          </span>
          <input
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              setIsSearchOpen(true);
            }}
            onFocus={() => setIsSearchOpen(true)}
            className="w-full pl-9 pr-12 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-[13px] text-[#171717] placeholder:text-[#9CA3AF] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/20 focus:border-[#F05A28] transition-all"
            placeholder="Search your papers..."
            type="text"
          />
          <kbd className="hidden sm:inline-block absolute right-2.5 top-1/2 -translate-y-1/2 text-[10px] font-mono text-[#9CA3AF] bg-white border border-[#E5E7EB] px-1.5 py-0.5 rounded">
            ⌘K
          </kbd>
        </div>

        {isSearchOpen && searchQuery.trim().length > 0 && (
          <div className="absolute left-0 right-0 top-full mt-2 bg-white rounded-2xl border border-[#E5E7EB] shadow-xl overflow-hidden z-50">
            <div className="px-3.5 py-2 bg-[#F7F8FA] border-b border-[#E5E7EB] flex justify-between text-[11px] text-[#646873] font-medium">
              <span>Matches ({searchResults.length})</span>
              <span>ESC</span>
            </div>
            <div className="max-h-64 overflow-y-auto divide-y divide-[#E5E7EB]">
              {searchResults.length > 0 ? (
                searchResults.map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => {
                      selectPaper?.(p.id);
                      setIsSearchOpen(false);
                      setSearchQuery("");
                      router.push("/summary");
                    }}
                    className="w-full text-left p-3 hover:bg-[#FFF1EB]/60 transition-colors flex items-start gap-2.5 cursor-pointer"
                  >
                    <span className="material-symbols-outlined text-[#F05A28] text-[18px] mt-0.5">description</span>
                    <div className="overflow-hidden">
                      <p className="text-[13px] font-semibold text-[#171717] truncate">{p.title}</p>
                      <p className="text-[11px] text-[#646873] truncate">
                        {p.authors?.join(", ") || "Unknown Authors"}
                      </p>
                    </div>
                  </button>
                ))
              ) : (
                <div className="p-4 text-center text-xs text-[#646873]">No matching papers found.</div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* User Menu */}
      <div className="relative flex items-center gap-2">
        <button
          type="button"
          onClick={() => setMenuOpen((o) => !o)}
          className="flex items-center gap-2.5 pl-1.5 pr-3 py-1 rounded-full border border-[#E5E7EB] hover:bg-[#F7F8FA] transition-colors cursor-pointer"
        >
          <div className="h-7 w-7 rounded-full bg-[#F05A28] text-white flex items-center justify-center text-xs font-bold">
            {initials}
          </div>
          <span className="text-xs font-semibold text-[#171717] hidden md:block max-w-[120px] truncate">
            {user?.name || "Researcher"}
          </span>
          <span className="material-symbols-outlined text-[16px] text-[#9CA3AF]">expand_more</span>
        </button>

        {menuOpen && (
          <div className="absolute right-0 top-full mt-2 w-52 bg-white border border-[#E5E7EB] rounded-2xl shadow-lg py-1.5 z-50">
            <div className="px-3.5 py-2 border-b border-[#E5E7EB]">
              <p className="text-xs font-semibold text-[#171717] truncate">{user?.name || "Researcher"}</p>
              <p className="text-[11px] text-[#9CA3AF] truncate">{user?.email}</p>
            </div>
            <Link
              href="/settings"
              onClick={() => setMenuOpen(false)}
              className="flex items-center gap-2 px-3.5 py-2 text-xs text-[#171717] hover:bg-[#F7F8FA]"
            >
              <span className="material-symbols-outlined text-[16px] text-[#7B3FF2]">tune</span>
              <span>Profile & Note Templates</span>
            </Link>
            <button
              type="button"
              onClick={async () => {
                setMenuOpen(false);
                await logout();
                router.push("/login");
              }}
              className="w-full flex items-center gap-2 px-3.5 py-2 text-xs text-[#F05A28] font-semibold hover:bg-[#FFF1EB] cursor-pointer"
            >
              <span className="material-symbols-outlined text-[16px]">logout</span>
              <span>Sign Out</span>
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
