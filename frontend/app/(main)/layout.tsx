"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/layout/Sidebar";
import Navbar from "@/components/layout/Navbar";
import MobileBottomNav from "@/components/layout/MobileBottomNav";
import { JobProgressProvider } from "@/lib/context/JobProgressContext";
import { PaperProvider } from "@/lib/context/PaperContext";
import { useAuth } from "@/lib/context/AuthContext";

const UsageSidePanel = dynamic(() => import("@/components/usage/UsageSidePanel"), {
  ssr: false,
});

export default function MainLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { isAuthenticated, isAuthLoading } = useAuth();
  const [isUsageOpen, setIsUsageOpen] = useState(false);
  const [isMobileNavOpen, setIsMobileNavOpen] = useState(false);

  useEffect(() => {
    if (!isAuthLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isAuthLoading, isAuthenticated, router]);

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen prism-caustic-bg flex items-center justify-center px-6">
        <div className="flex flex-col items-center gap-4 text-[15px] text-[#4A5468]">
          <div className="flex items-center gap-2.5">
            <span className="w-3 h-3 rounded-full bg-[#E03B68] animate-pulse" />
            <span className="w-3 h-3 rounded-full bg-[#F6BE32] animate-pulse [animation-delay:150ms]" />
            <span className="w-3 h-3 rounded-full bg-[#2CC47D] animate-pulse [animation-delay:300ms]" />
            <span className="w-3 h-3 rounded-full bg-[#38B6D8] animate-pulse [animation-delay:450ms]" />
          </div>
          <span className="font-medium">Opening your Prism workspace...</span>
        </div>
      </div>
    );
  }

  return (
    <JobProgressProvider>
      <PaperProvider>
        <div className="flex min-h-screen bg-[#FAF9F6] text-[#161B26] font-sans antialiased">
          <Navbar
            onToggleUsagePanel={() => {
              setIsMobileNavOpen(false);
              setIsUsageOpen((open) => !open);
            }}
            isUsagePanelOpen={isUsageOpen}
            onToggleMobileNav={() => {
              setIsUsageOpen(false);
              setIsMobileNavOpen((open) => !open);
            }}
            isMobileNavOpen={isMobileNavOpen}
          />
          <Sidebar
            isMobileOpen={isMobileNavOpen}
            onCloseMobile={() => setIsMobileNavOpen(false)}
          />
          <main className="w-full md:ml-[280px] pt-[72px] pb-24 md:pb-0 min-h-screen overflow-y-auto">
            {children}
          </main>
          <MobileBottomNav />
          {isUsageOpen && (
            <UsageSidePanel isOpen={isUsageOpen} onClose={() => setIsUsageOpen(false)} />
          )}
        </div>
      </PaperProvider>
    </JobProgressProvider>
  );
}