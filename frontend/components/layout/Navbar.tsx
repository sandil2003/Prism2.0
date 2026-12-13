"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { useOptionalPaperContext } from "@/lib/context/PaperContext";
import { useAuth } from "@/lib/context/AuthContext";
import PrismIcon from "@/components/ui/PrismIcon";

const LANDING_NAV_ITEMS = [
  { label: "Showcase", href: "#showcase", dotColor: "#E03B68" },
  { label: "Story", href: "#story", dotColor: "#F6BE32" },
  { label: "Capabilities", href: "#capabilities", dotColor: "#2CC47D" },
  { label: "Workflow", href: "#workflow", dotColor: "#38B6D8" },
];

interface NavbarProps {
  onToggleUsagePanel?: () => void;
  isUsagePanelOpen?: boolean;
  onToggleMobileNav?: () => void;
  isMobileNavOpen?: boolean;
}

export default function Navbar({
  onToggleUsagePanel,
  isUsagePanelOpen = false,
  onToggleMobileNav,
  isMobileNavOpen = false,
}: NavbarProps = {}) {
  const pathname = usePathname();
  const router = useRouter();
  const paperContext = useOptionalPaperContext();
  const { user, isAuthenticated, logout } = useAuth();

  const papers = paperContext?.papers || [];
  const selectPaper = paperContext?.selectPaper;
  const isLandingPage = pathname === "/";

  const [searchQuery, setSearchQuery] = useState("");
  const [isSearchOpen, setIsSearchOpen] = useState(false);
  const [mobileSearchActive, setMobileSearchActive] = useState(false);
  const [landingMenuOpen, setLandingMenuOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const searchContainerRef = useRef<HTMLDivElement>(null);
  const mobileSearchInputRef = useRef<HTMLInputElement>(null);
  const userMenuRef = useRef<HTMLDivElement>(null);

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
      const target = event.target as Node;
      if (searchContainerRef.current && !searchContainerRef.current.contains(target)) {
        setIsSearchOpen(false);
      }
      if (userMenuRef.current && !userMenuRef.current.contains(target)) {
        setMenuOpen(false);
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
      if (e.key === "Escape") {
        setIsSearchOpen(false);
        setMenuOpen(false);
        setMobileSearchActive(false);
        setLandingMenuOpen(false);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  useEffect(() => {
    if (mobileSearchActive) {
      mobileSearchInputRef.current?.focus();
    }
  }, [mobileSearchActive]);

  if (isLandingPage) {
    return (
      <header className="sticky top-0 z-30 bg-[#FAF9F6]/88 backdrop-blur-xl border-b border-[#E8E6DF]/90 font-sans">
        <div className="h-[3px] w-full prism-hairline" />
        <div className="max-w-7xl mx-auto h-[68px] sm:h-[73px] px-4 sm:px-10 lg:px-14 flex justify-between items-center gap-3 sm:gap-6">
          <Link href="/" className="flex items-center gap-2.5 sm:gap-3 group shrink-0">
            <Image
              src="/logo.svg"
              alt="Prism Logo"
              width={28}
              height={28}
              priority
              className="transition-transform duration-300 group-hover:scale-105"
            />
            <span className="font-editorial text-xl sm:text-2xl font-semibold tracking-tight text-[#161B26]">
              Prism
            </span>
          </Link>

          <nav className="hidden md:flex items-center gap-2 lg:gap-3 text-[14px] text-[#4A5468] font-medium">
            {LANDING_NAV_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="group inline-flex items-center gap-2 px-3 py-1.5 rounded-full hover:bg-[#161B26]/[0.045] hover:text-[#161B26] transition-colors"
              >
                <span
                  className="w-1.5 h-1.5 rounded-full opacity-70 group-hover:opacity-100 group-hover:scale-125 transition-all"
                  style={{ backgroundColor: item.dotColor }}
                />
                <span>{item.label}</span>
              </Link>
            ))}
          </nav>

          <div className="flex items-center gap-2 sm:gap-2.5">
            {isAuthenticated ? (
              <Link
                href="/dashboard"
                data-testid="landing-dashboard-button"
                className="group inline-flex items-center justify-center gap-1.5 h-9 px-3.5 sm:px-[18px] rounded-full bg-[#161B26] hover:bg-[#242C3D] text-white text-[13px] sm:text-[14px] font-medium tracking-[-0.01em] shadow-[0_1px_2px_rgba(22,27,38,0.12),0_4px_12px_-4px_rgba(22,27,38,0.28)] hover:shadow-[0_2px_4px_rgba(22,27,38,0.16),0_6px_16px_-4px_rgba(22,27,38,0.34)] transition-all duration-150 whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#161B26]/30 focus-visible:ring-offset-2 focus-visible:ring-offset-[#FAF9F6]"
              >
                <span>Dashboard</span>
                <PrismIcon
                  name="arrow_outward"
                  size={15}
                  className="transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                />
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className="inline-flex items-center justify-center h-9 px-3 sm:px-4 rounded-full text-[13px] sm:text-[14px] font-medium text-[#161B26] bg-white/80 border border-[#E2DFD7] hover:bg-white hover:border-[#C9C4B8] shadow-[0_1px_2px_rgba(22,27,38,0.04)] transition-all duration-150 whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#161B26]/20"
                >
                  Sign In
                </Link>
                <Link
                  href="/signup"
                  className="group inline-flex items-center justify-center gap-1 sm:gap-1.5 h-9 px-3.5 sm:px-[18px] rounded-full bg-[#161B26] hover:bg-[#242C3D] text-white text-[13px] sm:text-[14px] font-medium tracking-[-0.01em] shadow-[0_1px_2px_rgba(22,27,38,0.12),0_4px_12px_-4px_rgba(22,27,38,0.28)] hover:shadow-[0_2px_4px_rgba(22,27,38,0.16),0_6px_16px_-4px_rgba(22,27,38,0.34)] transition-all duration-150 whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#161B26]/30 focus-visible:ring-offset-2 focus-visible:ring-offset-[#FAF9F6]"
                >
                  <span>Get Started</span>
                  <PrismIcon
                    name="arrow_outward"
                    size={15}
                    className="hidden sm:inline-block transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                  />
                </Link>
              </>
            )}

            <button
              type="button"
              data-testid="landing-mobile-menu-btn"
              aria-label={landingMenuOpen ? "Close navigation menu" : "Toggle navigation menu"}
              aria-expanded={landingMenuOpen}
              onClick={() => setLandingMenuOpen((open) => !open)}
              className="md:hidden min-h-[38px] min-w-[38px] rounded-full border border-[#E2DFD7] bg-white/85 text-[#161B26] flex items-center justify-center cursor-pointer"
            >
              <PrismIcon name={landingMenuOpen ? "close" : "menu"} size={18} />
            </button>
          </div>
        </div>

        {landingMenuOpen && (
          <nav
            data-testid="landing-mobile-menu"
            aria-label="Mobile landing navigation"
            className="md:hidden border-t border-[#E8E6DF] bg-[#FAF9F6]/98 px-4 py-3 grid grid-cols-2 gap-2"
          >
            {LANDING_NAV_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setLandingMenuOpen(false)}
                className="min-h-[42px] px-3.5 py-2 rounded-2xl bg-white border border-[#E8E6DF] flex items-center gap-2.5 text-[14px] font-medium text-[#161B26]"
              >
                <span
                  className="w-2 h-2 rounded-full shrink-0"
                  style={{ backgroundColor: item.dotColor }}
                />
                <span>{item.label}</span>
              </Link>
            ))}
          </nav>
        )}
      </header>
    );
  }

  const initials = (user?.name || user?.email || "PR")
    .split(" ")
    .map((s) => s[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  const renderSearchDropdown = () =>
    searchQuery.trim().length > 0 && (
      <div className="absolute left-0 right-0 top-full mt-2.5 bg-white rounded-3xl border border-[#E8E6DF] shadow-2xl overflow-hidden z-50">
        <div className="px-4 py-2.5 bg-[#FAF9F6] border-b border-[#E8E6DF] flex justify-between text-[13px] text-[#4A5468] font-medium">
          <span>Matches ({searchResults.length})</span>
          <span className="font-mono text-[#596377]">ESC</span>
        </div>
        <div className="max-h-72 overflow-y-auto divide-y divide-[#E8E6DF]">
          {searchResults.length > 0 ? (
            searchResults.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => {
                  selectPaper?.(p.id);
                  setIsSearchOpen(false);
                  setMobileSearchActive(false);
                  setSearchQuery("");
                  router.push(`/papers/${p.id}/summary`);
                }}
                className="w-full text-left px-4 py-3.5 hover:bg-[#FEF9E7]/70 transition-colors flex items-start gap-3 cursor-pointer"
              >
                <PrismIcon name="description" size={20} className="text-[#BF1E4B] mt-0.5" />
                <div className="overflow-hidden">
                  <p className="text-[14px] font-semibold text-[#161B26] truncate">{p.title}</p>
                  <p className="text-[13px] text-[#4A5468] truncate">
                    {p.authors?.join(", ") || "Unknown Authors"}
                  </p>
                </div>
              </button>
            ))
          ) : (
            <div className="p-5 text-center text-[14px] text-[#4A5468]">No matching papers found.</div>
          )}
        </div>
      </div>
    );

  return (
    <header className="fixed top-0 left-0 w-full z-30 bg-[#FFFFFF]/90 backdrop-blur-xl border-b border-[#E8E6DF] font-sans">
      <div className="h-[3px] w-full prism-hairline" />

      {mobileSearchActive ? (
        <div
          data-testid="mobile-search-overlay"
          className="sm:hidden h-[69px] px-3.5 flex items-center gap-2 relative"
        >
          <div className="relative flex-1">
            <PrismIcon
              name="search"
              size={18}
              className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#596377]"
            />
            <input
              ref={mobileSearchInputRef}
              aria-label="Search papers mobile"
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setIsSearchOpen(true);
              }}
              className="w-full min-h-[44px] pl-10 pr-4 py-2 bg-[#FAF9F6] border border-[#248FAD] rounded-full text-[14px] text-[#161B26] placeholder:text-[#596377] focus:bg-white focus:outline-none"
              placeholder="Search papers, authors..."
              type="text"
            />
            {renderSearchDropdown()}
          </div>
          <button
            type="button"
            data-testid="mobile-search-close"
            aria-label="Close paper search"
            onClick={() => {
              setMobileSearchActive(false);
              setIsSearchOpen(false);
            }}
            className="min-h-[42px] min-w-[42px] rounded-full border border-[#E8E6DF] bg-[#FAF9F6] text-[#161B26] flex items-center justify-center shrink-0 cursor-pointer"
          >
            <PrismIcon name="close" size={18} />
          </button>
        </div>
      ) : (
        <div className="h-[69px] px-3.5 sm:px-5 md:px-8 flex justify-between items-center gap-2 sm:gap-4">
          {/* Mobile Menu Toggle & Brand */}
          <div className="flex items-center gap-2 sm:gap-3.5 shrink-0">
            {onToggleMobileNav && (
              <button
                type="button"
                data-testid="navbar-mobile-menu-button"
                aria-label={isMobileNavOpen ? "Close navigation menu" : "Open navigation menu"}
                aria-expanded={isMobileNavOpen}
                aria-controls="workspace-mobile-sidebar"
                onClick={() => {
                  setMenuOpen(false);
                  setIsSearchOpen(false);
                  onToggleMobileNav();
                }}
                className="md:hidden min-h-[42px] min-w-[42px] rounded-full border border-[#E8E6DF] bg-[#FAF9F6] hover:bg-white text-[#161B26] flex items-center justify-center cursor-pointer"
              >
                <PrismIcon name={isMobileNavOpen ? "close" : "menu"} size={20} />
              </button>
            )}
            <Link href="/dashboard" className="flex items-center gap-2.5 sm:gap-3 group">
              <Image
                src="/logo.svg"
                alt="Prism Logo"
                width={28}
                height={28}
                priority
                className="transition-transform duration-300 group-hover:scale-105"
              />
              <span className="font-editorial text-[20px] sm:text-[22px] font-semibold tracking-tight text-[#161B26]">
                Prism
              </span>
            </Link>
          </div>

          {/* Global Paper Search (⌘K) — Desktop / Tablet */}
          <div ref={searchContainerRef} className="hidden sm:block relative flex-1 max-w-md mx-2">
            <div className="relative">
              <PrismIcon name="search" size={19} className="absolute left-4 top-1/2 -translate-y-1/2 text-[#596377]" />
              <input
                aria-label="Search papers"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                  setIsSearchOpen(true);
                }}
                onFocus={() => setIsSearchOpen(true)}
                className="w-full min-h-[44px] pl-11 pr-14 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-full text-[14px] text-[#161B26] placeholder:text-[#596377] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#248FAD]/25 focus:border-[#248FAD] transition-all"
                placeholder="Search your papers, authors, venues..."
                type="text"
              />
              <kbd className="hidden md:inline-block absolute right-3.5 top-1/2 -translate-y-1/2 text-[12px] font-mono text-[#596377] bg-white border border-[#E8E6DF] px-2 py-0.5 rounded-full">
                ⌘K
              </kbd>
            </div>

            {isSearchOpen && renderSearchDropdown()}
          </div>

          {/* Search (Mobile), Usage, Home & User Menu */}
          <div className="relative flex items-center gap-1.5 sm:gap-2.5 shrink-0">
            <button
              type="button"
              data-testid="mobile-search-toggle"
              aria-label="Search papers"
              onClick={() => {
                setMobileSearchActive(true);
                setIsSearchOpen(true);
              }}
              className="sm:hidden min-h-[42px] min-w-[42px] rounded-full border border-[#E8E6DF] bg-[#FAF9F6] hover:bg-white text-[#161B26] flex items-center justify-center cursor-pointer"
            >
              <PrismIcon name="search" size={18} />
            </button>

            {onToggleUsagePanel && (
              <button
                data-testid="navbar-usage-button"
                type="button"
                onClick={() => {
                  setMenuOpen(false);
                  onToggleUsagePanel();
                }}
                aria-expanded={isUsagePanelOpen}
                aria-controls="usage-side-panel"
                title="Token Usage & RPM"
                className={`min-h-[42px] inline-flex items-center gap-2 px-2.5 sm:px-3.5 py-1.5 rounded-full border text-[14px] font-semibold transition-colors cursor-pointer ${
                  isUsagePanelOpen
                    ? "bg-[#ECF8FC] border-[#B6E2EF] text-[#14667D]"
                    : "border-[#E8E6DF] bg-[#FAF9F6] hover:bg-white hover:border-[#D5D2C8] text-[#161B26]"
                }`}
              >
                <PrismIcon
                  name="activity"
                  size={17}
                  className={isUsagePanelOpen ? "text-[#248FAD]" : "text-[#4A5468]"}
                />
                <span className="hidden sm:inline">Usage</span>
              </button>
            )}
            <Link
              href="/"
              data-testid="navbar-home-button"
              title="Go to Home Page"
              className="min-h-[42px] inline-flex items-center gap-2 px-2.5 sm:px-3.5 py-1.5 rounded-full border border-[#E8E6DF] bg-[#FAF9F6] hover:bg-white hover:border-[#D5D2C8] text-[14px] font-semibold text-[#161B26] transition-colors"
            >
              <PrismIcon name="home" size={17} className="text-[#4A5468]" />
              <span className="hidden sm:inline">Home</span>
            </Link>

            <div ref={userMenuRef} className="relative">
              <button
                data-testid="navbar-user-menu"
                type="button"
                aria-expanded={menuOpen}
                aria-haspopup="menu"
                onClick={() => setMenuOpen((o) => !o)}
                className="min-h-[42px] flex items-center gap-2 pl-1.5 pr-2 sm:pr-3.5 py-1.5 rounded-full border border-[#E8E6DF] bg-[#FAF9F6] hover:bg-white transition-colors cursor-pointer"
            >
              <div className="h-8 w-8 rounded-full p-[2px] prism-hairline flex items-center justify-center">
                <div className="h-full w-full rounded-full bg-[#161B26] text-white flex items-center justify-center text-[12px] font-bold">
                  {initials}
                </div>
              </div>
              <span className="text-[14px] font-semibold text-[#161B26] hidden md:block max-w-[140px] truncate">
                {user?.name || "Researcher"}
              </span>
              <PrismIcon name="expand_more" size={18} className="text-[#596377]" />
            </button>

            {menuOpen && (
              <div
                role="menu"
                className="absolute right-0 top-full mt-2.5 w-60 bg-white border border-[#E8E6DF] rounded-3xl shadow-2xl py-2 z-50 overflow-hidden"
              >
                <div className="px-4 py-3 border-b border-[#E8E6DF] bg-[#FAF9F6]/70">
                  <p className="text-[14px] font-semibold text-[#161B26] truncate">
                    {user?.name || "Researcher"}
                  </p>
                  <p className="text-[13px] text-[#596377] truncate">{user?.email}</p>
                </div>
                <Link
                  href="/settings"
                  role="menuitem"
                  onClick={() => setMenuOpen(false)}
                  className="flex items-center gap-2.5 px-4 py-3 text-[14px] text-[#161B26] hover:bg-[#EDFBF3] transition-colors"
                >
                  <PrismIcon name="tune" size={18} className="text-[#1EB36E]" />
                  <span>Profile &amp; Note Templates</span>
                </Link>
                <button
                  data-testid="logout-button"
                  type="button"
                  role="menuitem"
                  onClick={async () => {
                    setMenuOpen(false);
                    await logout();
                    router.push("/login");
                  }}
                  className="w-full flex items-center gap-2.5 px-4 py-3 text-[14px] text-[#BF1E4B] font-semibold hover:bg-[#FDF1F5] transition-colors cursor-pointer"
                >
                  <PrismIcon name="logout" size={18} />
                  <span>Sign Out</span>
                </button>
              </div>
            )}
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
