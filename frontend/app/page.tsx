import Navbar from "@/components/layout/Navbar";
import Footer from "@/components/layout/Footer";
import {
  LandingHero,
  InteractiveLogoStory,
  PlatformCapabilities,
  ResearchWorkflow,
  FinalCTA,
} from "@/components/landing";

export default function RootPage() {
  return (
    <div className="min-h-screen bg-[#FFFFFF] text-[#171717] flex flex-col font-sans antialiased selection:bg-[#FFF1EB] selection:text-[#F05A28] overflow-x-clip">
      {/* Top Navigation */}
      <Navbar />

      {/* Main Content Sections */}
      <main className="flex-grow">
        {/* SECTION 1: HERO WITH LOGO CENTERPIECE */}
        <LandingHero />

        {/* SECTION 2: INTERACTIVE SCROLL-DRIVEN PARALLAX LOGO STORY */}
        <InteractiveLogoStory />

        {/* SECTION 3: PLATFORM CAPABILITIES */}
        <PlatformCapabilities />

        {/* SECTION 4: RESEARCH TRANSFORMATION WORKFLOW */}
        <ResearchWorkflow />

        {/* SECTION 5: FINAL CTA */}
        <FinalCTA />
      </main>

      {/* Footer */}
      <Footer />
    </div>
  );
}
