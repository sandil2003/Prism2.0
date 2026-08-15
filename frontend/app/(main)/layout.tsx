import Sidebar from "@/components/layout/Sidebar";
import TopNav from "@/components/layout/TopNav";

export default function MainLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex h-screen bg-surface">
      <Sidebar />
      <TopNav />
      <main className="w-full md:ml-64 pt-16 min-h-screen overflow-y-auto">
        {children}
      </main>
    </div>
  );
}
