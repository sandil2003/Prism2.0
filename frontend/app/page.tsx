import Link from "next/link";
import Image from "next/image";

export default function RootPage() {
  return (
    <div className="min-h-screen bg-white text-[#111827] flex flex-col font-sans antialiased selection:bg-gray-200">
      {/* Top Navigation */}
      <header className="h-16 px-6 md:px-12 border-b border-gray-200/80 flex justify-between items-center bg-white sticky top-0 z-30">
        {/* Brand */}
        <Link href="/" className="flex items-center gap-2.5">
          <div className="h-6 w-6 relative flex items-center justify-center">
            <Image
              src="/prism-logo.jpg"
              alt="Prism Logo"
              width={24}
              height={24}
              className="object-contain"
              priority
            />
          </div>
          <span className="text-lg font-bold tracking-tight text-[#111827]">Prism</span>
        </Link>

        {/* Center Nav Links */}
        <nav className="hidden md:flex items-center gap-8 text-[13px] text-gray-600 font-medium">
          <Link href="#product" className="text-[#111827] font-semibold border-b-2 border-[#111827] pb-1 -mb-1">
            Product
          </Link>
          <Link href="#research" className="hover:text-[#111827] transition-colors">
            Research
          </Link>
          <Link href="#pricing" className="hover:text-[#111827] transition-colors">
            Pricing
          </Link>
        </nav>

        {/* Right Actions */}
        <div className="flex items-center gap-5">
          <Link
            href="/dashboard"
            className="text-[13px] font-medium text-gray-700 hover:text-[#111827] transition-colors"
          >
            Log In
          </Link>
          <Link
            href="/dashboard"
            className="bg-[#192231] hover:bg-[#253247] text-white text-[13px] font-medium px-4 py-2 rounded-md transition-colors shadow-sm"
          >
            Start Your Research
          </Link>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-grow">
        {/* Hero Section */}
        <section className="max-w-4xl mx-auto px-6 pt-20 pb-16 md:pt-28 md:pb-24 text-center">
          <h1 className="text-5xl md:text-[68px] font-serif font-bold text-[#0e1626] tracking-tight leading-[1.12] mb-6">
            Turn Research into<br />Intuition.
          </h1>
          <p className="text-lg md:text-[21px] font-serif text-[#4b5563] max-w-2xl mx-auto leading-relaxed mb-10">
            Prism&apos;s multi-agent AI synthesizes complex technical papers into structured knowledge, helping you discover mathematical logic, citation lineages, and future research opportunities.
          </p>

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center justify-center gap-3.5">
            <Link
              href="/dashboard"
              className="bg-[#192231] hover:bg-[#253247] text-white text-[14px] font-medium px-6 py-2.5 rounded-md transition-all shadow-sm"
            >
              Start Your Research
            </Link>
            <Link
              href="/dashboard"
              className="bg-white hover:bg-gray-50 text-[#374151] border border-gray-300 text-[14px] font-medium px-6 py-2.5 rounded-md transition-all shadow-sm"
            >
              View Demo
            </Link>
          </div>
        </section>

        {/* Features Section (3 Cards) */}
        <section className="bg-[#f4f5f7] border-y border-gray-200/80 py-14 md:py-16">
          <div className="max-w-5xl mx-auto px-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Card 1: Smart Synthesis */}
              <div className="bg-white p-7 rounded-lg border border-gray-200/90 shadow-sm text-left flex flex-col justify-start">
                <div className="w-8 h-8 flex items-center justify-center mb-4 text-[#111827]">
                  <span className="material-symbols-outlined text-[26px]">bolt</span>
                </div>
                <h3 className="text-xl font-serif font-bold text-[#111827] mb-2.5">
                  Smart Synthesis
                </h3>
                <p className="text-[14px] text-[#4b5563] leading-relaxed">
                  Instant summaries of core contributions, distilling the essence of complex research.
                </p>
              </div>

              {/* Card 2: Mathematical Intuition */}
              <div className="bg-white p-7 rounded-lg border border-gray-200/90 shadow-sm text-left flex flex-col justify-start">
                <div className="w-8 h-8 flex items-center justify-center mb-4 text-[#111827]">
                  <span className="material-symbols-outlined text-[26px]">calculate</span>
                </div>
                <h3 className="text-xl font-serif font-bold text-[#111827] mb-2.5">
                  Mathematical Intuition
                </h3>
                <p className="text-[14px] text-[#4b5563] leading-relaxed">
                  Granular breakdowns of complex logic and equations, making rigorous math accessible.
                </p>
              </div>

              {/* Card 3: Citation Lineage */}
              <div className="bg-white p-7 rounded-lg border border-gray-200/90 shadow-sm text-left flex flex-col justify-start">
                <div className="w-8 h-8 flex items-center justify-center mb-4 text-[#111827]">
                  <span className="material-symbols-outlined text-[26px]">account_tree</span>
                </div>
                <h3 className="text-xl font-serif font-bold text-[#111827] mb-2.5">
                  Citation Lineage
                </h3>
                <p className="text-[14px] text-[#4b5563] leading-relaxed">
                  Discover prior work and future opportunities with interactive, visual citation maps.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Curated Explorations */}
        <section className="max-w-5xl mx-auto px-6 py-20 text-center">
          <h2 className="text-3xl md:text-[38px] font-serif font-bold text-[#0e1626] mb-2">
            Curated Explorations
          </h2>
          <p className="text-[16px] font-serif text-[#6b7280] mb-12">
            A glimpse into structured knowledge.
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 text-left">
            {/* Exploration Card 1: Attention Is All You Need */}
            <Link href="/papers/1" className="group block">
              <div className="rounded-lg overflow-hidden border border-gray-200/90 shadow-sm mb-4 bg-gray-50 aspect-[16/10] relative transition-transform duration-200 group-hover:shadow-md">
                <Image
                  src="/attention-preview.jpg"
                  alt="Attention Is All You Need UI Preview"
                  fill
                  className="object-cover object-center group-hover:scale-[1.01] transition-transform duration-300"
                />
              </div>
              <h3 className="text-xl font-serif font-bold text-[#0e1626] mb-1.5 group-hover:text-blue-900 transition-colors">
                Attention Is All You Need
              </h3>
              <p className="text-[14px] font-serif text-[#4b5563] leading-relaxed">
                Exploring the foundational concepts of transformer architectures and self-attention mechanisms in natural language processing.
              </p>
            </Link>

            {/* Exploration Card 2: Generative Adversarial Nets */}
            <Link href="/papers/2" className="group block">
              <div className="rounded-lg overflow-hidden border border-gray-200/90 shadow-sm mb-4 bg-gray-50 aspect-[16/10] relative transition-transform duration-200 group-hover:shadow-md">
                <Image
                  src="/gan-preview.jpg"
                  alt="Generative Adversarial Nets UI Preview"
                  fill
                  className="object-cover object-center group-hover:scale-[1.01] transition-transform duration-300"
                />
              </div>
              <h3 className="text-xl font-serif font-bold text-[#0e1626] mb-1.5 group-hover:text-blue-900 transition-colors">
                Generative Adversarial Nets
              </h3>
              <p className="text-[14px] font-serif text-[#4b5563] leading-relaxed">
                A deep dive into the adversarial process, analyzing the interplay between generative models and discriminative classifiers.
              </p>
            </Link>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 py-6 px-6 md:px-12 flex flex-col md:flex-row justify-between items-center gap-4 text-xs text-gray-500 mt-auto">
        <div className="flex items-center gap-2">
          <div className="h-4 w-4 relative flex items-center justify-center opacity-75 grayscale hover:grayscale-0 transition-all">
            <Image
              src="/prism-logo.jpg"
              alt="Prism Logo"
              width={16}
              height={16}
              className="object-contain"
            />
          </div>
          <span className="font-medium text-gray-700">Prism</span>
          <span className="ml-1 text-gray-500">© 2026 Prism Research AI. All rights reserved.</span>
        </div>

        <div className="flex flex-wrap justify-center items-center gap-6 font-medium text-gray-600">
          <Link href="#product" className="hover:text-gray-900 transition-colors">
            Product
          </Link>
          <Link href="#research" className="hover:text-gray-900 transition-colors">
            Research
          </Link>
          <Link href="#pricing" className="hover:text-gray-900 transition-colors">
            Pricing
          </Link>
          <Link href="#privacy" className="hover:text-gray-900 transition-colors">
            Privacy Policy
          </Link>
          <Link href="#terms" className="hover:text-gray-900 transition-colors">
            Terms of Service
          </Link>
          <Link href="#contact" className="hover:text-gray-900 transition-colors">
            Contact
          </Link>
        </div>
      </footer>
    </div>
  );
}
