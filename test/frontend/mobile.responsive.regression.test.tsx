import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Navbar from "@/components/layout/Navbar";
import Sidebar from "@/components/layout/Sidebar";
import MobileBottomNav from "@/components/layout/MobileBottomNav";

const mockPush = vi.fn();
const mockLogout = vi.fn().mockResolvedValue(undefined);
const mockSelectPaper = vi.fn();

let mockPathname = "/dashboard";
let mockIsAuthenticated = true;
let mockSelectedPaper: { id: string; title: string; publication_year?: number } | null = null;
let mockPapers: Array<{ id: string; title: string; authors?: string[]; venue?: string }> = [];

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush }),
  usePathname: () => mockPathname,
}));

vi.mock("next/image", () => ({
  default: (props: Record<string, unknown>) => (
    // eslint-disable-next-line @next/next/no-img-element
    <img alt={String(props.alt || "")} src={String(props.src || "")} />
  ),
}));

vi.mock("@/lib/context/AuthContext", () => ({
  useAuth: () => ({
    isAuthenticated: mockIsAuthenticated,
    isAuthLoading: false,
    user: { id: "u1", email: "researcher@prism.test", name: "Ada Lovelace" },
    logout: mockLogout,
  }),
}));

vi.mock("@/lib/context/PaperContext", () => ({
  usePaperContext: () => ({
    papers: mockPapers,
    selectedPaper: mockSelectedPaper,
    selectedPaperId: mockSelectedPaper?.id ?? null,
    selectPaper: mockSelectPaper,
  }),
  useOptionalPaperContext: () => ({
    papers: mockPapers,
    selectedPaper: mockSelectedPaper,
    selectedPaperId: mockSelectedPaper?.id ?? null,
    selectPaper: mockSelectPaper,
  }),
}));

vi.mock("@/lib/context/JobProgressContext", () => ({
  useJobProgress: () => ({ activeJob: null }),
  useJobProgressActions: () => ({ clearActiveJob: vi.fn() }),
}));

describe("Mobile Responsive Navigation Regression", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockPathname = "/dashboard";
    mockIsAuthenticated = true;
    mockSelectedPaper = null;
    mockPapers = [
      {
        id: "paper-1",
        title: "Attention Is All You Need",
        authors: ["Ashish Vaswani"],
        venue: "NeurIPS",
      },
    ];
  });

  it("Navbar (workspace mode) triggers mobile nav toggle, opens mobile search overlay, and closes user menu on Escape", () => {
    const onToggleMobileNav = vi.fn();
    render(
      <Navbar
        onToggleMobileNav={onToggleMobileNav}
        isMobileNavOpen={false}
      />
    );

    fireEvent.click(screen.getByTestId("navbar-mobile-menu-button"));
    expect(onToggleMobileNav).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByTestId("mobile-search-toggle"));
    expect(screen.getByTestId("mobile-search-overlay")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Search papers mobile"), {
      target: { value: "Attention" },
    });
    expect(screen.getByText("Attention Is All You Need")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("mobile-search-close"));
    expect(screen.queryByTestId("mobile-search-overlay")).not.toBeInTheDocument();

    fireEvent.click(screen.getByTestId("navbar-user-menu"));
    expect(screen.getByTestId("logout-button")).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByTestId("logout-button")).not.toBeInTheDocument();
  });

  it("Navbar (landing mode) toggles mobile anchor menu and closes on link click", () => {
    mockPathname = "/";
    mockIsAuthenticated = false;
    render(<Navbar />);

    const menuBtn = screen.getByTestId("landing-mobile-menu-btn");
    expect(screen.queryByTestId("landing-mobile-menu")).not.toBeInTheDocument();

    fireEvent.click(menuBtn);
    const mobileMenu = screen.getByTestId("landing-mobile-menu");
    expect(mobileMenu).toBeInTheDocument();
    const mobileCapLink = within(mobileMenu).getByRole("link", { name: "Capabilities" });
    expect(mobileCapLink).toHaveAttribute("href", "#capabilities");

    fireEvent.click(mobileCapLink);
    expect(screen.queryByTestId("landing-mobile-menu")).not.toBeInTheDocument();
  });

  it("Sidebar mobile drawer opens when isMobileOpen=true and closes via close button, backdrop, nav click, and Escape", () => {
    const onCloseMobile = vi.fn();
    const { rerender } = render(
      <Sidebar isMobileOpen={false} onCloseMobile={onCloseMobile} />
    );

    expect(screen.queryByTestId("mobile-sidebar-drawer")).not.toBeInTheDocument();

    rerender(<Sidebar isMobileOpen={true} onCloseMobile={onCloseMobile} />);
    const drawer = screen.getByTestId("mobile-sidebar-drawer");
    expect(drawer).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("mobile-sidebar-close"));
    expect(onCloseMobile).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByTestId("mobile-sidebar-backdrop"));
    expect(onCloseMobile).toHaveBeenCalledTimes(2);

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onCloseMobile).toHaveBeenCalledTimes(3);

    const bankLinks = screen.getAllByRole("link", { name: "Paper Bank" });
    fireEvent.click(bankLinks[bankLinks.length - 1]);
    expect(onCloseMobile).toHaveBeenCalledTimes(4);
  });

  it("MobileBottomNav renders 4 primary tabs and routes Summary to the active paper when selected", () => {
    const { rerender } = render(<MobileBottomNav />);

    const nav = screen.getByTestId("mobile-bottom-nav");
    expect(nav).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Overview" })).toHaveAttribute("href", "/dashboard");
    expect(screen.getByRole("link", { name: "Bank" })).toHaveAttribute("href", "/bank");
    expect(screen.getByRole("link", { name: "Projects" })).toHaveAttribute("href", "/projects");
    expect(screen.getByRole("link", { name: "Summary" })).toHaveAttribute("href", "/summary");

    mockSelectedPaper = { id: "paper-42", title: "Scaling Laws", publication_year: 2020 };
    rerender(<MobileBottomNav />);
    expect(screen.getByRole("link", { name: "Summary" })).toHaveAttribute(
      "href",
      "/papers/paper-42/summary"
    );
  });
});
