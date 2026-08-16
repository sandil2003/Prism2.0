"use client";

import Link from "next/link";

export default function TopNav() {
  return (
    <header className="hidden md:flex justify-between items-center h-16 px-6 md:px-8 ml-64 bg-white border-b border-gray-200/80 w-[calc(100%-16rem)] fixed z-10 top-0 font-sans">
      {/* Search Bar */}
      <div className="flex items-center w-80">
        <div className="relative w-full">
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 text-[18px]">
            search
          </span>
          <input
            className="w-full pl-9 pr-3.5 py-2 bg-[#f7f9fb] border border-gray-200/90 rounded-lg text-[13px] text-gray-900 placeholder:text-gray-400 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#192231]/20 focus:border-[#192231] transition-all"
            placeholder="Search papers, equations, citations..."
            type="text"
          />
        </div>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          title="Notifications"
          className="text-gray-500 hover:text-[#111827] hover:bg-gray-100 p-2 rounded-lg transition-colors cursor-pointer"
        >
          <span className="material-symbols-outlined text-[20px]">notifications</span>
        </button>

        <button
          type="button"
          title="Settings"
          className="text-gray-500 hover:text-[#111827] hover:bg-gray-100 p-2 rounded-lg transition-colors cursor-pointer"
        >
          <span className="material-symbols-outlined text-[20px]">settings</span>
        </button>

        <div className="h-4 w-[1px] bg-gray-200 mx-1" />

        {/* User Badge */}
        <Link
          href="/dashboard"
          className="flex items-center gap-2.5 pl-1.5 pr-2.5 py-1 rounded-lg hover:bg-gray-50 transition-colors group cursor-pointer"
        >
          <div className="h-8 w-8 rounded-full bg-[#192231] text-white flex items-center justify-center text-[12px] font-semibold tracking-wide">
            PR
          </div>
          <div className="text-left hidden lg:block">
            <span className="text-[13px] font-semibold text-[#111827] block leading-tight group-hover:text-blue-900">
              Researcher
            </span>
            <span className="text-[11px] text-gray-500 block leading-tight">
              Academic Lab
            </span>
          </div>
        </Link>
      </div>
    </header>
  );
}
