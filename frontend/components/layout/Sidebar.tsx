"use client";

import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";

export default function Sidebar() {
  const pathname = usePathname();

  const navItems = [
    { label: "Library", href: "/dashboard", icon: "library_books" },
    { label: "Summary", href: "#summary", icon: "auto_awesome" },
    { label: "Intuition", href: "#intuition", icon: "calculate" },
    { label: "Citation Map", href: "#citations", icon: "account_tree" },
    { label: "Future Work", href: "#future", icon: "explore" },
  ];

  return (
    <nav className="hidden md:flex flex-col h-screen fixed left-0 top-0 py-6 px-4 bg-white border-r border-gray-200/80 w-64 z-20 font-sans">
      {/* Brand Header */}
      <div className="mb-8 px-2 flex items-center gap-2.5">
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="h-7 w-7 relative flex items-center justify-center">
            <Image
              src="/logo.svg"
              alt="Prism Logo"
              width={26}
              height={26}
              className="object-contain"
              priority
            />
          </div>
          <div>
            <span className="text-lg font-bold tracking-tight text-[#111827] group-hover:text-blue-900 transition-colors block leading-tight">
              Prism
            </span>
            <span className="text-[11px] text-gray-500 font-medium block">
              Research Assistant
            </span>
          </div>
        </Link>
      </div>

      {/* Nav Links */}
      <div className="flex-grow flex flex-col gap-1">
        {navItems.map((item) => {
          const isActive = pathname === item.href || (item.href === "/dashboard" && pathname.startsWith("/dashboard"));
          return (
            <Link
              key={item.label}
              href={item.href}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-[13px] font-medium transition-colors ${
                isActive
                  ? "bg-gray-100 text-[#0e1626] font-semibold"
                  : "text-gray-600 hover:text-[#111827] hover:bg-gray-50"
              }`}
            >
              <span className="material-symbols-outlined text-[20px] text-gray-700">
                {item.icon}
              </span>
              <span>{item.label}</span>
            </Link>
          );
        })}
      </div>

      {/* Bottom CTA */}
      <div className="mt-auto pt-4 border-t border-gray-200/80">
        <button
          type="button"
          className="w-full bg-[#192231] hover:bg-[#253247] text-white text-[13px] font-medium py-2.5 px-4 rounded-lg transition-all shadow-sm flex items-center justify-center gap-2 cursor-pointer"
        >
          <span className="material-symbols-outlined text-[18px]">upload_file</span>
          <span>Upload Paper</span>
        </button>
      </div>
    </nav>
  );
}
