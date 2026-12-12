import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { SWRConfig } from "swr";
import ApiKeysSettingsPanel from "@/components/settings/ApiKeysSettingsPanel";
import type { UserApiKeysSummary } from "@/lib/api/types";

const mockGetSettings = vi.fn();
const mockSaveKey = vi.fn();
const mockActivateProvider = vi.fn();
const mockUseSystemDefault = vi.fn();
const mockDeleteKey = vi.fn();
const mockTestKey = vi.fn();

vi.mock("@/lib/api/services", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api/services")>();
  return {
    ...actual,
    apiKeyApi: {
      getSettings: (...args: unknown[]) => mockGetSettings(...args),
      saveKey: (...args: unknown[]) => mockSaveKey(...args),
      activateProvider: (...args: unknown[]) => mockActivateProvider(...args),
      useSystemDefault: (...args: unknown[]) => mockUseSystemDefault(...args),
      deleteKey: (...args: unknown[]) => mockDeleteKey(...args),
      testKey: (...args: unknown[]) => mockTestKey(...args),
    },
  };
});

const SUPPORTED_PROVIDERS = [
  {
    provider: "gemini" as const,
    display_name: "Google Gemini",
    default_model: "gemini-2.5-flash",
    default_fast_model: "gemini-2.5-flash",
    recommended_models: ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
  },
  {
    provider: "openai" as const,
    display_name: "OpenAI",
    default_model: "gpt-4o-mini",
    default_fast_model: "gpt-4o-mini",
    recommended_models: ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1"],
  },
  {
    provider: "anthropic" as const,
    display_name: "Anthropic",
    default_model: "claude-sonnet-4-20250514",
    default_fast_model: "claude-3-5-haiku-latest",
    recommended_models: [
      "claude-sonnet-4-20250514",
      "claude-3-7-sonnet-latest",
      "claude-3-5-haiku-latest",
    ],
  },
];

function makeSummary(overrides: Partial<UserApiKeysSummary> = {}): UserApiKeysSummary {
  return {
    active_mode: "system",
    active_provider: null,
    active_model: null,
    system_default_provider: "mock",
    system_default_model: "gpt-4o-mini",
    keys: [],
    supported_providers: SUPPORTED_PROVIDERS,
    ...overrides,
  };
}

function renderPanel() {
  return render(
    <SWRConfig value={{ provider: () => new Map(), dedupingInterval: 0 }}>
      <ApiKeysSettingsPanel />
    </SWRConfig>
  );
}

describe("ApiKeysSettingsPanel Regression", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders system default banner, saves a new key, and clears plaintext input", async () => {
    const updatedSummary = makeSummary({
      active_mode: "byok",
      active_provider: "openai",
      active_model: "gpt-4o",
      keys: [
        {
          id: "k-openai",
          provider: "openai",
          key_hint: "sk-p••••9999",
          model_name: "gpt-4o",
          fast_model_name: null,
          is_active: true,
          validation_status: "unverified",
          last_validated_at: null,
          created_at: "2026-12-12T00:00:00Z",
          updated_at: "2026-12-12T00:00:00Z",
        },
      ],
    });

    mockGetSettings.mockResolvedValueOnce(makeSummary()).mockResolvedValueOnce(updatedSummary);
    mockSaveKey.mockResolvedValueOnce(updatedSummary.keys[0]);

    renderPanel();

    await waitFor(() => {
      expect(screen.getByTestId("active-mode-badge")).toHaveTextContent("System Default");
    });

    fireEvent.click(screen.getByTestId("provider-card-openai"));
    const keyInput = screen.getByTestId("api-key-input") as HTMLInputElement;
    fireEvent.change(keyInput, { target: { value: "sk-proj-secret-test-9999" } });
    fireEvent.click(screen.getByTestId("model-preset-select"));
    fireEvent.click(screen.getByRole("option", { name: "gpt-4o" }));
    fireEvent.click(screen.getByTestId("save-api-key-btn"));

    await waitFor(() => {
      expect(mockSaveKey).toHaveBeenCalledWith({
        provider: "openai",
        api_key: "sk-proj-secret-test-9999",
        model_name: "gpt-4o",
        fast_model_name: null,
        set_active: true,
      });
    });

    await waitFor(() => {
      expect(screen.getByTestId("active-mode-badge")).toHaveTextContent("Personal API Key Active");
    });
    expect(keyInput.value).toBe("");
    expect(screen.getByText("sk-p••••9999")).toBeInTheDocument();
  });

  it("tests an API key and renders verified and invalid feedback", async () => {
    mockGetSettings.mockResolvedValue(makeSummary());
    mockTestKey
      .mockResolvedValueOnce({
        provider: "gemini",
        model: "gemini-2.5-flash",
        valid: true,
        message: "Connected to Google Gemini (gemini-2.5-flash).",
        latency_ms: 42.5,
      })
      .mockResolvedValueOnce({
        provider: "gemini",
        model: "gemini-2.5-flash",
        valid: false,
        message: "API key authentication failed.",
        latency_ms: 19.2,
      });

    renderPanel();
    await waitFor(() => expect(mockGetSettings).toHaveBeenCalled());

    fireEvent.change(screen.getByTestId("api-key-input"), {
      target: { value: "AIzaSyTestConnection1234" },
    });
    fireEvent.click(screen.getByTestId("test-api-key-btn"));

    await waitFor(() => {
      expect(screen.getByTestId("api-key-test-result")).toHaveTextContent("Connection verified (42.5 ms)");
    });

    fireEvent.click(screen.getByTestId("test-api-key-btn"));
    await waitFor(() => {
      expect(screen.getByTestId("api-key-test-result")).toHaveTextContent("Verification failed (19.2 ms)");
    });
  });

  it("activates a secondary provider, switches back to system default, and deletes a key", async () => {
    const byokBoth = makeSummary({
      active_mode: "byok",
      active_provider: "gemini",
      active_model: "gemini-2.5-flash",
      keys: [
        {
          id: "k-gem",
          provider: "gemini",
          key_hint: "AIza••••1111",
          model_name: "gemini-2.5-flash",
          fast_model_name: null,
          is_active: true,
          validation_status: "valid",
          last_validated_at: "2026-12-12T00:00:00Z",
          created_at: "2026-12-12T00:00:00Z",
          updated_at: "2026-12-12T00:00:00Z",
        },
        {
          id: "k-ant",
          provider: "anthropic",
          key_hint: "sk-a••••2222",
          model_name: "claude-sonnet-4-20250514",
          fast_model_name: null,
          is_active: false,
          validation_status: "unverified",
          last_validated_at: null,
          created_at: "2026-12-12T00:00:00Z",
          updated_at: "2026-12-12T00:00:00Z",
        },
      ],
    });

    const anthropicActive = makeSummary({
      active_mode: "byok",
      active_provider: "anthropic",
      active_model: "claude-sonnet-4-20250514",
      keys: [
        { ...byokBoth.keys[0], is_active: false },
        { ...byokBoth.keys[1], is_active: true },
      ],
    });

    const systemReverted = makeSummary({
      active_mode: "system",
      keys: [
        { ...byokBoth.keys[0], is_active: false },
        { ...byokBoth.keys[1], is_active: false },
      ],
    });

    const afterDelete = makeSummary({
      active_mode: "system",
      keys: [{ ...byokBoth.keys[0], is_active: false }],
    });

    mockGetSettings
      .mockResolvedValueOnce(byokBoth)
      .mockResolvedValueOnce(anthropicActive)
      .mockResolvedValueOnce(afterDelete);
    mockActivateProvider.mockResolvedValueOnce(anthropicActive.keys[1]);
    mockUseSystemDefault.mockResolvedValueOnce(systemReverted);
    mockDeleteKey.mockResolvedValueOnce(undefined);

    renderPanel();

    await waitFor(() => {
      expect(screen.getByTestId("active-mode-badge")).toHaveTextContent("Personal API Key Active");
    });

    // Activate Anthropic
    fireEvent.click(screen.getByTestId("provider-card-anthropic"));
    fireEvent.click(screen.getByTestId("activate-provider-btn"));
    await waitFor(() => {
      expect(mockActivateProvider).toHaveBeenCalledWith("anthropic");
    });

    // Switch back to System Default
    fireEvent.click(screen.getByTestId("use-system-default-btn"));
    await waitFor(() => {
      expect(mockUseSystemDefault).toHaveBeenCalled();
      expect(screen.getByTestId("active-mode-badge")).toHaveTextContent("System Default");
    });

    // Delete Anthropic key via confirmation step
    fireEvent.click(screen.getByTestId("delete-api-key-btn"));
    fireEvent.click(screen.getByTestId("confirm-delete-api-key-btn"));
    await waitFor(() => {
      expect(mockDeleteKey).toHaveBeenCalledWith("anthropic");
    });
  });
});
