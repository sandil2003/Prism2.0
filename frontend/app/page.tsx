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
    <div className="min-h-screen bg-[#FAF9F6] text-[#161B26] flex flex-col font-sans antialiased selection:bg-[#FDF1F5] selection:text-[#BF1E4B] overflow-x-clip">
      <Navbar />

      <main className="flex-grow">
        <LandingHero />
        <InteractiveLogoStory />
        <PlatformCapabilities />
        <ResearchWorkflow />
        <FinalCTA />
      </main>

      <Footer />
    </div>
  );
}
