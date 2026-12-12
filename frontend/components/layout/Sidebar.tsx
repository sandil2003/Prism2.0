"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import { usePaperContext } from "@/lib/context/PaperContext";
import { useJobProgress, useJobProgressActions } from "@/lib/context/JobProgressContext";
import { prismSpectrum, type PrismFacetId } from "@/lib/theme/prismSpectrum";
import PrismIcon, { type PrismIconName } from "@/components/ui/PrismIcon";

const UploadPaperModal = dynamic(() => import("@/components/ui/UploadPaperModal"), {
  ssr: false,
});

interface NavItem {
  label: string;
  href: string;
  matchSuffix?: string;
  icon: PrismIconName;
  facet: PrismFacetId;
  comingSoon?: boolean;
}

interface SidebarProps {
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

const WORKSPACE_LINKS: readonly NavItem[] = [
  { label: "Overview", href: "/dashboard", icon: "grid_view", facet: "obsidian" },
  { label: "Paper Bank", href: "/bank", icon: "folder_open", facet: "ruby" },
  { label: "Research Projects", href: "/projects", icon: "workspaces", facet: "cerulean" },
];

function formatJobStep(step?: string | null): string {
  const cleaned = (step || "")
    .replace(/\bdocling\b/gi, "")
    .replace(/\s{2,}/g, " ")
    .trim();
  return cleaned || "Preparing your paper for analysis...";
}

/**
 * Isolated subscriber to JobProgressContext so SSE progress ticks only re-render
 * this small card instead of the entire Sidebar or workspace.
 */
function ActiveJobPill() {
  const { activeJob } = useJobProgress();
  const { clearActiveJob } = useJobProgressActions();
  if (!activeJob || activeJob.status === "COMPLETED") return null;

  const isFailed = activeJob.status === "FAILED";
  const clampedProgress = Math.max(0, Math.min(100, Math.round(activeJob.progress)));
  const displayStep = isFailed
    ? activeJob.error || formatJobStep(activeJob.currentStep) || "Analysis failed."
    : formatJobStep(activeJob.currentStep);

  return (
    <div
      data-testid="active-job-pill"
      className={`shrink-0 mt-2 mb-4 p-4 rounded-2xl border ${
        isFailed
          ? "bg-[#FDF1F5] border-[#F3C4D3]"
          : "bg-[#ECF8FC] border-[#B6E2EF]"
      }`}
    >
      <div className="flex items-center justify-between gap-2 mb-2">
        <div
          className={`flex items-center gap-2 min-w-0 text-[13px] font-semibold ${
            isFailed ? "text-[#931338]" : "text-[#14667D]"
          }`}
        >
          <PrismIcon
            name={isFailed ? "error" : "auto_awesome"}
            size={15}
            className={isFailed ? "text-[#BF1E4B]" : "text-[#248FAD] animate-pulse"}
          />
          <span className="truncate">{isFailed ? "Analysis failed" : "Analysing..."}</span>
        </div>
        {isFailed ? (
          <button
            data-testid="active-job-dismiss-btn"
            type="button"
            onClick={clearActiveJob}
            aria-label="Dismiss failed job"
            className="p-1 rounded-lg text-[#931338] hover:bg-[#FCE2EB] transition-colors cursor-pointer shrink-0"
          >
            <PrismIcon name="close" size={15} />
          </button>
        ) : (
          <span className="shrink-0 px-2 py-0.5 rounded-full bg-white/85 border border-[#B6E2EF] text-[11px] font-mono font-semibold text-[#14667D] tabular-nums">
            {clampedProgress}%
          </span>
        )}
      </div>

      <div className="w-full h-1.5 bg-white/90 rounded-full overflow-hidden mb-2">
        <div
          className={`h-full transition-all duration-300 ${isFailed ? "bg-[#BF1E4B]" : "prism-hairline"}`}
          style={{ width: `${isFailed ? 100 : clampedProgress}%` }}
        />
      </div>

      <p
        className={`text-[12px] leading-snug ${
          isFailed ? "text-[#931338] line-clamp-3" : "text-[#4A5468] line-clamp-2"
        }`}
      >
        {displayStep}
      </p>
    </div>
  );
}

export default function Sidebar({ isMobileOpen = false, onCloseMobile }: SidebarProps = {}) {
  const pathname = usePathname();
  const { selectedPaper } = usePaperContext();
  const [isUploadOpen, setIsUploadOpen] = useState(false);

  useEffect(() => {
    if (!isMobileOpen) return;
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onCloseMobile?.();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isMobileOpen, onCloseMobile]);

  const paperPrefix = selectedPaper ? `/papers/${selectedPaper.id}` : null;
  const readerLinks: readonly NavItem[] = [
    {
      label: "Summary",
      href: paperPrefix ? `${paperPrefix}/summary` : "/summary",
      matchSuffix: "/summary",
      icon: "auto_awesome",
      facet: "gold",
    },
    {
      label: "Math Intuition",
      href: paperPrefix ? `${paperPrefix}/intuition` : "/intuition",
      matchSuffix: "/intuition",
      icon: "calculate",
      facet: "emerald",
    },
    {
      label: "Citation Map",
      href: paperPrefix ? `${paperPrefix}/citations` : "/citation-map",
      matchSuffix: "/citations",
      icon: "account_tree",
      facet: "cerulean",
      comingSoon: true,
    },
    {
      label: "Future Work",
      href: paperPrefix ? `${paperPrefix}/future` : "/future-work",
      matchSuffix: "/future",
      icon: "explore",
      facet: "ruby",
    },
  ];

  const renderNavLink = (item: NavItem, onNavigate?: () => void) => {
    const isActive =
      !item.comingSoon &&
      (pathname === item.href ||
        pathname.startsWith(`${item.href}/`) ||
        Boolean(item.matchSuffix && pathname.startsWith("/papers/") && pathname.endsWith(item.matchSuffix)));
    const palette = prismSpectrum.getFacet(item.facet);

    if (item.comingSoon) {
      return (
        <div
          key={item.label}
          aria-disabled="true"
          data-testid="sidebar-citation-map-coming-soon"
          className="flex items-center justify-between gap-2 px-3.5 py-2.5 rounded-2xl text-[14px] font-medium text-[#6E788C] border border-transparent cursor-not-allowed opacity-75 select-none"
        >
          <span className="flex items-center gap-3 min-w-0">
            <PrismIcon name={item.icon} size={20} style={{ color: "#8B95A7" }} />
            <span className="truncate">{item.label}</span>
          </span>
          <span className="px-2 py-0.5 rounded-full bg-[#ECF8FC] border border-[#B6E2EF] text-[#14667D] text-[10px] font-semibold uppercase tracking-wide whitespace-nowrap shrink-0">
            Coming Soon
          </span>
        </div>
      );
    }

    return (
      <Link
        key={item.label}
        href={item.href}
        onClick={onNavigate}
        className={`flex items-center justify-between min-h-[44px] px-3.5 py-2.5 rounded-2xl text-[14px] transition-all ${
          isActive
            ? "font-semibold shadow-2xs"
            : "font-medium text-[#4A5468] hover:text-[#161B26] hover:bg-[#FAF9F6]"
        }`}
        style={
          isActive
            ? {
                backgroundColor: palette.softWash,
                color: palette.textOnSoft,
                border: `1px solid ${palette.borderTint}`,
              }
            : { border: "1px solid transparent" }
        }
      >
        <span className="flex items-center gap-3">
          <PrismIcon
            name={item.icon}
            size={20}
            className="transition-colors"
            style={{ color: isActive ? palette.base : "#596377" }}
          />
          <span>{item.label}</span>
        </span>
      </Link>
    );
  };

  const renderSidebarContent = (onNavigate?: () => void) => (
    <>
      <div className="shrink-0 mb-6">
        <p className="px-3.5 mb-2.5 text-[12px] font-semibold tracking-wide text-[#596377]">
          Workspace
        </p>
        <div className="flex flex-col gap-1.5">
          {WORKSPACE_LINKS.map((item) => renderNavLink(item, onNavigate))}
        </div>
      </div>

      <div className="shrink-0 mb-6">
        <p className="px-3.5 mb-2.5 text-[12px] font-semibold tracking-wide text-[#596377]">
          Paper Reader
        </p>
        <div className="flex flex-col gap-1.5">
          {readerLinks.map((item) => renderNavLink(item, onNavigate))}
        </div>
      </div>

      <div className="shrink-0 mb-6">
        <p className="px-3.5 mb-2.5 text-[12px] font-semibold tracking-wide text-[#596377]">
          Preferences
        </p>
        {renderNavLink(
          {
            label: "Profile & Templates",
            href: "/settings",
            icon: "tune",
            facet: "obsidian",
          },
          onNavigate
        )}
      </div>

      <ActiveJobPill />

      <div className="shrink-0 mt-auto mb-4 relative overflow-hidden p-4 bg-[#FAF9F6] rounded-2xl border border-[#E8E6DF]">
        <div className="absolute left-0 top-0 bottom-0 w-[4px] prism-hairline-vertical" />
        <div className="pl-2">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[12px] font-semibold text-[#596377]">Active Paper</span>
          </div>
          {selectedPaper ? (
            <div>
              <Link
                href={`/papers/${selectedPaper.id}/summary`}
                onClick={onNavigate}
                className="text-[14px] font-semibold text-[#161B26] hover:text-[#BF1E4B] line-clamp-2 leading-snug transition-colors"
              >
                {selectedPaper.title}
              </Link>
              <div className="flex items-center justify-between mt-3 pt-2.5 border-t border-[#E8E6DF]">
                <span className="text-[13px] text-[#4A5468] font-mono">
                  {selectedPaper.publication_year || "Paper"}
                </span>
                <Link
                  href="/bank"
                  onClick={onNavigate}
                  className="text-[13px] text-[#BF1E4B] hover:text-[#931338] font-semibold"
                >
                  Switch
                </Link>
              </div>
            </div>
          ) : (
            <p className="text-[13px] text-[#4A5468] leading-relaxed">
              Pick a paper from your Bank or upload a PDF.
            </p>
          )}
        </div>
      </div>

      <button
        data-testid="sidebar-upload-btn"
        type="button"
        onClick={() => {
          onNavigate?.();
          setIsUploadOpen(true);
        }}
        className="shrink-0 w-full btn-prism min-h-[46px] text-[14px] py-2.5 px-5 flex items-center justify-center gap-2 cursor-pointer"
      >
        <PrismIcon name="upload_file" size={19} />
        <span>Upload Paper</span>
        <PrismIcon name="arrow_outward" size={16} />
      </button>
    </>
  );

  return (
    <>
      <nav className="hidden md:flex flex-col h-[calc(100vh-72px)] fixed left-0 top-[72px] py-6 px-5 bg-white/95 backdrop-blur-md border-r border-[#E8E6DF] w-[280px] z-20 font-sans overflow-y-auto">
        {renderSidebarContent()}
      </nav>

      {isMobileOpen && (
        <div className="md:hidden">
          <div
            data-testid="mobile-sidebar-backdrop"
            onClick={onCloseMobile}
            className="fixed inset-0 z-40 bg-[#161B26]/35 backdrop-blur-[2px]"
          />
          <aside
            id="workspace-mobile-sidebar"
            data-testid="mobile-sidebar-drawer"
            role="dialog"
            aria-modal="true"
            aria-label="Workspace navigation"
            className="fixed inset-y-0 left-0 z-50 w-[min(300px,86vw)] bg-white border-r border-[#E8E6DF] shadow-2xl flex flex-col font-sans overflow-y-auto"
          >
            <div className="h-[3px] w-full prism-hairline shrink-0" />
            <div className="px-5 py-4 border-b border-[#E8E6DF] flex items-center justify-between shrink-0">
              <Link
                href="/dashboard"
                onClick={onCloseMobile}
                className="flex items-center gap-2.5"
              >
                <Image src="/logo.svg" alt="Prism Logo" width={24} height={24} />
                <span className="font-editorial text-xl font-semibold tracking-tight text-[#161B26]">
                  Prism
                </span>
              </Link>
              <button
                data-testid="mobile-sidebar-close"
                type="button"
                onClick={onCloseMobile}
                aria-label="Close navigation menu"
                className="min-h-[40px] min-w-[40px] rounded-xl text-[#4A5468] hover:text-[#161B26] hover:bg-[#FAF9F6] flex items-center justify-center cursor-pointer"
              >
                <PrismIcon name="close" size={20} />
              </button>
            </div>
            <div className="flex-1 flex flex-col py-5 px-4 pb-8">
              {renderSidebarContent(onCloseMobile)}
            </div>
          </aside>
        </div>
      )}

      {isUploadOpen && (
        <UploadPaperModal isOpen={isUploadOpen} onClose={() => setIsUploadOpen(false)} />
      )}
    </>
  );
}