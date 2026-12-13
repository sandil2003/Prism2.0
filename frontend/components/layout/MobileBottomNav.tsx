"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { usePaperContext } from "@/lib/context/PaperContext";
import { prismSpectrum, type PrismFacetId } from "@/lib/theme/prismSpectrum";
import PrismIcon, { type PrismIconName } from "@/components/ui/PrismIcon";

interface BottomNavItem {
  label: string;
  href: string;
  matchSuffix?: string;
  icon: PrismIconName;
  facet: PrismFacetId;
}

export default function MobileBottomNav() {
  const pathname = usePathname();
  const { selectedPaper } = usePaperContext();

  const items: readonly BottomNavItem[] = [
    { label: "Overview", href: "/dashboard", icon: "grid_view", facet: "obsidian" },
    { label: "Bank", href: "/bank", icon: "folder_open", facet: "ruby" },
    { label: "Projects", href: "/projects", icon: "workspaces", facet: "cerulean" },
    {
      label: "Summary",
      href: selectedPaper ? `/papers/${selectedPaper.id}/summary` : "/summary",
      matchSuffix: "/summary",
      icon: "auto_awesome",
      facet: "gold",
    },
  ];

  return (
    <nav
      data-testid="mobile-bottom-nav"
      aria-label="Mobile navigation"
      className="md:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 backdrop-blur-xl border-t border-[#E8E6DF] px-2 pt-1.5 pb-[max(0.45rem,env(safe-area-inset-bottom))] font-sans"
    >
      <div className="grid grid-cols-4 gap-1 max-w-md mx-auto">
        {items.map((item) => {
          const isActive =
            pathname === item.href ||
            pathname.startsWith(`${item.href}/`) ||
            Boolean(
              item.matchSuffix &&
                pathname.startsWith("/papers/") &&
                pathname.endsWith(item.matchSuffix)
            );
          const palette = prismSpectrum.getFacet(item.facet);

          return (
            <Link
              key={item.label}
              href={item.href}
              className={`min-h-[46px] flex flex-col items-center justify-center gap-0.5 rounded-2xl px-1 py-1.5 text-[11px] transition-colors ${
                isActive ? "font-semibold" : "font-medium text-[#596377] hover:text-[#161B26]"
              }`}
              style={
                isActive
                  ? {
                      backgroundColor: palette.softWash,
                      color: palette.textOnSoft,
                    }
                  : undefined
              }
            >
              <PrismIcon
                name={item.icon}
                size={19}
                style={{ color: isActive ? palette.base : "#596377" }}
              />
              <span className="truncate max-w-full">{item.label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
