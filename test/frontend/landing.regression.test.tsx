import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Navbar from "@/components/layout/Navbar";
import LandingHero from "@/components/landing/LandingHero";
import PlatformCapabilities from "@/components/landing/PlatformCapabilities";
import ResearchWorkflow from "@/components/landing/ResearchWorkflow";

let mockIsAuthenticated = false;

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: vi.fn() }),
}));

vi.mock("next/image", () => ({
  default: ({
    priority: _priority,
    alt = "",
    ...props
  }: {
    src: string;
    alt?: string;
    width?: number;
    height?: number;
    className?: string;
    priority?: boolean;
  }) => {
    void _priority;
    return <img {...props} alt={alt} />;
  },
}));

vi.mock("@/lib/context/AuthContext", () => ({
  useAuth: () => ({
    user: mockIsAuthenticated ? { name: "Alex Researcher", email: "alex@example.com" } : null,
    isAuthenticated: mockIsAuthenticated,
    logout: vi.fn(),
  }),
}));

vi.mock("@/lib/context/PaperContext", () => ({
  useOptionalPaperContext: () => null,
}));

describe("Landing UI Fixes Regression (#3-#8)", () => {
  beforeEach(() => {
    mockIsAuthenticated = false;
  });

  it("Issue #3: renders refined height-matched navbar buttons without btn-prism", () => {
    const { rerender } = render(<Navbar />);

    const signInLink = screen.getByRole("link", { name: "Sign In" });
    const getStartedLink = screen.getByRole("link", { name: "Get Started" });

    expect(signInLink).toHaveAttribute("href", "/login");
    expect(getStartedLink).toHaveAttribute("href", "/signup");
    expect(signInLink).toHaveClass("h-9");
    expect(getStartedLink).toHaveClass("h-9");
    expect(signInLink).not.toHaveClass("btn-prism");
    expect(getStartedLink).not.toHaveClass("btn-prism");

    mockIsAuthenticated = true;
    rerender(<Navbar />);

    const dashboardBtn = screen.getByTestId("landing-dashboard-button");
    expect(dashboardBtn).toHaveAttribute("href", "/dashboard");
    expect(dashboardBtn).toHaveClass("h-9");
    expect(dashboardBtn).not.toHaveClass("btn-prism");
  });

  it("Issue #4: removes showcase rainbow aura, glass-surface wrapper, and full-section prism-caustic-bg", () => {
    const { container } = render(<LandingHero />);

    const section = container.querySelector("section");
    expect(section).not.toBeNull();
    expect(section).not.toHaveClass("prism-caustic-bg");

    const showcase = container.querySelector("#showcase");
    expect(showcase).not.toBeNull();
    expect(showcase?.querySelector("video")).not.toBeNull();
    expect(screen.getByRole("button", { name: "Pause showcase video" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Unmute showcase video" })).toBeInTheDocument();

    expect(container.querySelector(".glass-surface")).toBeNull();
    expect(showcase?.innerHTML).not.toContain("linear-gradient(120deg");
  });

  it("Issues #5 & #6: removes 'Inside the Workspace' eyebrow and renders native KaTeX math", () => {
    const { container } = render(<PlatformCapabilities />);

    expect(screen.queryByText("Inside the Workspace")).not.toBeInTheDocument();
    expect(container.querySelector(".prism-hairline")).toBeNull();

    expect(container.textContent).not.toContain("√d_k");
    expect(container.querySelectorAll(".katex").length).toBeGreaterThanOrEqual(2);
    expect(container.querySelectorAll(".katex-error").length).toBe(0);
  });

  it("Issues #7 & #8: removes 'Refracted Flow' eyebrow and spotlight panel in ResearchWorkflow", () => {
    const { container } = render(<ResearchWorkflow />);

    expect(screen.queryByText("Refracted Flow")).not.toBeInTheDocument();
    expect(container.querySelectorAll(".prism-hairline").length).toBe(1);
    expect(container.querySelector("h2")?.parentElement?.querySelector(".prism-hairline")).toBeNull();

    expect(screen.queryByText(/Emerald Ribbon/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Profile \+ Doc/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Gather/i }));
    expect(screen.queryByText(/Ruby ·/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/PDF \/ arXiv → Bank Paper/i)).not.toBeInTheDocument();
  });
});
