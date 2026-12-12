import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { SWRConfig } from "swr";
import Navbar from "@/components/layout/Navbar";
import UsageSidePanel from "@/components/usage/UsageSidePanel";
import type { UsageSummary, UsageWindow } from "@/lib/api/types";

const mockPush = vi.fn();
const mockGetSummary = vi.fn();
let mockSelectedPaper: { id: string; title: string } | null = null;

vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard",
  useRouter: () => ({ push: mockPush }),
}));

vi.mock("next/image", () => ({
  default: (props: Record<string, unknown>) => <img alt={String(props.alt || "")} />,
}));

vi.mock("@/lib/context/AuthContext", () => ({
  useAuth: () => ({
    user: { id: "u1", name: "Ada Lovelace", email: "ada@prism.test" },
    isAuthenticated: true,
    logout: vi.fn(),
  }),
}));

vi.mock("@/lib/context/PaperContext", () => ({
  useOptionalPaperContext: () => ({
    papers: [],
    selectedPaper: mockSelectedPaper,
    selectPaper: vi.fn(),
  }),
}));

vi.mock("@/lib/context/JobProgressContext", () => ({
  useOptionalJobProgress: () => ({
    activeJob: null,
  }),
}));

vi.mock("@/lib/api/services", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api/services")>();
  return {
    ...actual,
    usageApi: {
      getSummary: (window: UsageWindow, paperId?: string | null) => mockGetSummary(window, paperId),
    },
  };
});

function buildSummary(overrides: Partial<UsageSummary> = {}): UsageSummary {
  const timeline = Array.from({ length: 15 }, (_, idx) => ({
    minute_utc: `2026-12-12T08:${String(idx).padStart(2, "0")}:00Z`,
    requests: idx === 14 ? 3 : idx === 10 ? 1 : 0,
    tokens: idx === 14 ? 4200 : idx === 10 ? 1100 : 0,
  }));

  return {
    window: "24h",
    paper_id: null,
    current_rpm: 3,
    peak_rpm: 4,
    average_rpm: 0.27,
    total_requests: 4,
    failed_requests: 0,
    input_tokens: 3100,
    output_tokens: 2200,
    total_tokens: 5300,
    avg_latency_seconds: 1.45,
    daily_analyses_used: 2,
    daily_analyses_limit: 25,
    rpm_timeline: timeline,
    breakdown_by_agent: [
      {
        agent_name: "ComprehensionAgent",
        model_name: "gemini-2.5-pro",
        request_count: 2,
        input_tokens: 2400,
        output_tokens: 1800,
        total_tokens: 4200,
        avg_latency_seconds: 1.8,
      },
    ],
    recent_runs: [
      {
        id: "run-1",
        paper_id: "p1",
        paper_title: "Attention Is All You Need",
        agent_name: "ComprehensionAgent",
        model_name: "gemini-2.5-pro",
        thinking_mode: "medium",
        input_tokens: 1400,
        output_tokens: 900,
        total_tokens: 2300,
        latency_seconds: 1.9,
        status: "COMPLETED",
        retry_count: 0,
        created_at: "2026-12-12T08:14:00Z",
      },
      {
        id: "run-2",
        paper_id: null,
        paper_title: null,
        agent_name: "MathVisualAgent",
        model_name: "gemini-2.5-flash",
        thinking_mode: "off",
        input_tokens: 500,
        output_tokens: 300,
        total_tokens: 800,
        latency_seconds: 0.7,
        status: "COMPLETED",
        retry_count: 0,
        created_at: "2026-12-12T08:10:00Z",
      },
    ],
    generated_at: "2026-12-12T08:14:30Z",
    ...overrides,
  };
}

function renderPanel(isOpen: boolean, onClose = vi.fn()) {
  return render(
    <SWRConfig value={{ provider: () => new Map(), dedupingInterval: 0 }}>
      <UsageSidePanel isOpen={isOpen} onClose={onClose} />
    </SWRConfig>
  );
}

describe("Navbar Usage Button & UsageSidePanel Regression", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockSelectedPaper = { id: "p1", title: "Attention Is All You Need" };
    mockGetSummary.mockResolvedValue(buildSummary());
  });

  it("renders Usage toggle button in Navbar with aria-expanded and click callback", () => {
    const onToggle = vi.fn();
    render(<Navbar onToggleUsagePanel={onToggle} isUsagePanelOpen={false} />);

    const btn = screen.getByTestId("navbar-usage-button");
    expect(btn).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(btn);
    expect(onToggle).toHaveBeenCalledTimes(1);
  });

  it("renders live RPM, token totals, daily quota, 15-minute chart, breakdown, and deleted-paper fallback", async () => {
    renderPanel(true);

    await waitFor(() => expect(screen.getByTestId("usage-current-rpm")).toHaveTextContent("3"));
    expect(screen.getByTestId("usage-total-tokens")).toHaveTextContent("5.3K");
    expect(screen.getByTestId("usage-input-tokens")).toHaveTextContent("In 3.1K");
    expect(screen.getByTestId("usage-output-tokens")).toHaveTextContent("Out 2.2K");
    expect(screen.getByTestId("usage-total-requests")).toHaveTextContent("4");
    expect(screen.getByTestId("usage-daily-quota")).toHaveTextContent("2/25");
    expect(screen.getAllByTestId("usage-rpm-bar")).toHaveLength(15);
    expect(screen.getByText("Attention Is All You Need")).toBeInTheDocument();
    expect(screen.getByText("Deleted Paper")).toBeInTheDocument();
  });

  it("switches time windows and active-paper scope with matching API calls", async () => {
    renderPanel(true);

    await waitFor(() => expect(mockGetSummary).toHaveBeenCalledWith("24h", null));

    fireEvent.click(screen.getByTestId("usage-window-15m"));
    await waitFor(() => expect(mockGetSummary).toHaveBeenCalledWith("15m", null));

    fireEvent.click(screen.getByTestId("usage-scope-paper"));
    await waitFor(() => expect(mockGetSummary).toHaveBeenCalledWith("15m", "p1"));
  });

  it("closes on Escape key and close button click", async () => {
    const onClose = vi.fn();
    renderPanel(true, onClose);

    await waitFor(() => expect(screen.getByTestId("usage-side-panel")).toBeInTheDocument());

    fireEvent.click(screen.getByTestId("usage-close-btn"));
    expect(onClose).toHaveBeenCalledTimes(1);

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(2);
  });

  it("renders empty state when total_requests is 0 and error retry banner on failure", async () => {
    mockGetSummary.mockResolvedValueOnce(
      buildSummary({
        current_rpm: 0,
        peak_rpm: 0,
        average_rpm: 0,
        total_requests: 0,
        input_tokens: 0,
        output_tokens: 0,
        total_tokens: 0,
        breakdown_by_agent: [],
        recent_runs: [],
      })
    );

    renderPanel(true);
    await waitFor(() => expect(screen.getByTestId("usage-empty-state")).toBeInTheDocument());

    mockGetSummary.mockRejectedValueOnce(new Error("Network failure"));
    fireEvent.click(screen.getByTestId("usage-refresh-btn"));
    await waitFor(() => expect(screen.getByTestId("usage-error-state")).toBeInTheDocument());
  });
});
