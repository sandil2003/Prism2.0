"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/layout/Sidebar";
import Navbar from "@/components/layout/Navbar";
import { PaperProvider } from "@/lib/context/PaperContext";
import { useAuth } from "@/lib/context/AuthContext";

export default function MainLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { isAuthenticated, isAuthLoading } = useAuth();

  useEffect(() => {
    if (!isAuthLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isAuthLoading, isAuthenticated, router]);

  if (isAuthLoading || !isAuthenticated) {
    return (
      <div className="min-h-screen bg-[#F7F8FA] flex items-center justify-center">
        <div className="flex items-center gap-3 text-sm text-[#646873]">
          <span className="w-2.5 h-2.5 rounded-full bg-[#F05A28] animate-ping" />
          <span>Loading your research workspace...</span>
        </div>
      </div>
    );
  }

  return (
    <PaperProvider>
      <div className="flex h-screen bg-[#F7F8FA] text-[#171717] font-sans antialiased">
        <Navbar />
        <Sidebar />
        <main className="w-full md:ml-64 pt-16 min-h-screen overflow-y-auto">{children}</main>
      </div>
    </PaperProvider>
  );
}
