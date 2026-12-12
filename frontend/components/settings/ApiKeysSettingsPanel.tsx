"use client";

import { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Eye,
  EyeOff,
  KeyRound,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  ApiError,
  apiKeyApi,
  type LLMProviderType,
  type ProviderOption,
  type UserApiKeyItem,
  type UserApiKeysSummary,
  type UserApiKeyTestResponse,
} from "@/lib/api";
import { useApiKeySettings } from "@/lib/api/hooks";

const DEFAULT_PROVIDERS: ProviderOption[] = [
  {
    provider: "gemini",
    display_name: "Google Gemini",
    default_model: "gemini-2.5-flash",
    default_fast_model: "gemini-2.5-flash",
    recommended_models: ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
  },
  {
    provider: "openai",
    display_name: "OpenAI",
    default_model: "gpt-4o-mini",
    default_fast_model: "gpt-4o-mini",
    recommended_models: ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1"],
  },
  {
    provider: "anthropic",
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

const CUSTOM_MODEL_OPTION = "__custom__";

function extractErrorMessage(err: unknown, fallback: string): string {
  if (err instanceof ApiError) {
    if (typeof err.detail === "string" && err.detail.trim()) return err.detail;
    if (err.message) return err.message;
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

interface ProviderConfigFormProps {
  activeMode: "byok" | "system";
  activeProviderOption: ProviderOption;
  currentSaved?: UserApiKeyItem;
  saving: boolean;
  testing: boolean;
  switchingMode: boolean;
  deleting: boolean;
  statusMessage: { type: "success" | "error"; text: string } | null;
  testResult: UserApiKeyTestResponse | null;
  onSave: (payload: {
    apiKey: string;
    modelName: string;
    fastModelName: string;
    setActive: boolean;
  }) => Promise<boolean>;
  onTest: (payload: { apiKey: string; modelName: string }) => Promise<void>;
  onActivate: () => Promise<void>;
  onDelete: () => Promise<void>;
}

function ProviderConfigForm({
  activeMode,
  activeProviderOption,
  currentSaved,
  saving,
  testing,
  switchingMode,
  deleting,
  statusMessage,
  testResult,
  onSave,
  onTest,
  onActivate,
  onDelete,
}: ProviderConfigFormProps) {
  const savedModel = currentSaved?.model_name || "";
  const isPreset = !savedModel || activeProviderOption.recommended_models.includes(savedModel);

  const [apiKeyInput, setApiKeyInput] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [modelOverride, setModelOverride] = useState<string>(
    savedModel || activeProviderOption.default_model
  );
  const [useCustomModel, setUseCustomModel] = useState(!isPreset);
  const [fastModelOverride, setFastModelOverride] = useState<string>(
    currentSaved?.fast_model_name || ""
  );
  const [showAdvanced, setShowAdvanced] = useState(Boolean(currentSaved?.fast_model_name));
  const [setActiveOnSave, setSetActiveOnSave] = useState(
    currentSaved ? currentSaved.is_active || activeMode !== "byok" : true
  );
  const [confirmDelete, setConfirmDelete] = useState(false);

  const resolvedModelValue = (modelOverride || activeProviderOption.default_model).trim();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const ok = await onSave({
      apiKey: apiKeyInput.trim(),
      modelName: resolvedModelValue,
      fastModelName: fastModelOverride.trim(),
      setActive: setActiveOnSave,
    });
    if (ok) {
      setApiKeyInput("");
      setShowKey(false);
      setConfirmDelete(false);
    }
  };

  const handleDeleteClick = async () => {
    await onDelete();
    setApiKeyInput("");
    setShowKey(false);
    setConfirmDelete(false);
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-white border border-[#E8E6DF] rounded-[28px] p-7 md:p-9 space-y-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#E8E6DF]">
        <div className="flex items-center gap-2.5">
          <KeyRound className="w-5 h-5 text-[#161B26]" />
          <h2 className="font-editorial text-2xl font-semibold text-[#161B26]">
            {activeProviderOption.display_name} Configuration
          </h2>
        </div>

        {currentSaved && !currentSaved.is_active && (
          <button
            type="button"
            data-testid="activate-provider-btn"
            disabled={switchingMode}
            onClick={onActivate}
            className="btn-prism-ghost min-h-[38px] px-4 py-1.5 text-[13px] cursor-pointer disabled:opacity-60"
          >
            Set Active
          </button>
        )}
      </div>

      <div>
        <label
          htmlFor="byok-api-key-input"
          className="block text-[14px] font-semibold text-[#161B26] mb-2"
        >
          API Key
          {currentSaved && (
            <span className="ml-2 font-mono text-[12px] font-normal text-[#4A5468]">
              (Saved: {currentSaved.key_hint})
            </span>
          )}
        </label>
        <div className="relative">
          <input
            id="byok-api-key-input"
            data-testid="api-key-input"
            type={showKey ? "text" : "password"}
            value={apiKeyInput}
            onChange={(e) => setApiKeyInput(e.target.value)}
            autoComplete="off"
            spellCheck={false}
            placeholder={
              currentSaved
                ? "Leave blank to keep your saved key, or paste a new key to rotate"
                : `Enter your ${activeProviderOption.display_name} API key`
            }
            className="w-full min-h-[46px] pl-4 pr-12 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] font-mono text-[#161B26]"
          />
          <button
            type="button"
            aria-label={showKey ? "Hide API key" : "Show API key"}
            onClick={() => setShowKey((prev) => !prev)}
            className="absolute right-3 top-1/2 -translate-y-1/2 p-1.5 text-[#4A5468] hover:text-[#161B26] cursor-pointer"
          >
            {showKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div>
          <label
            htmlFor="byok-model-select"
            className="block text-[14px] font-semibold text-[#161B26] mb-2"
          >
            Primary Synthesis Model
          </label>
          <select
            id="byok-model-select"
            data-testid="model-preset-select"
            value={
              useCustomModel
                ? CUSTOM_MODEL_OPTION
                : activeProviderOption.recommended_models.includes(resolvedModelValue)
                  ? resolvedModelValue
                  : activeProviderOption.default_model
            }
            onChange={(e) => {
              if (e.target.value === CUSTOM_MODEL_OPTION) {
                setUseCustomModel(true);
                setModelOverride("");
              } else {
                setUseCustomModel(false);
                setModelOverride(e.target.value);
              }
            }}
            className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] text-[#161B26]"
          >
            {activeProviderOption.recommended_models.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
            <option value={CUSTOM_MODEL_OPTION}>Custom model ID...</option>
          </select>
        </div>

        {useCustomModel && (
          <div>
            <label
              htmlFor="byok-custom-model-input"
              className="block text-[14px] font-semibold text-[#161B26] mb-2"
            >
              Custom Model ID
            </label>
            <input
              id="byok-custom-model-input"
              data-testid="custom-model-input"
              type="text"
              value={modelOverride}
              onChange={(e) => setModelOverride(e.target.value)}
              placeholder={activeProviderOption.default_model}
              className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] font-mono text-[#161B26]"
            />
          </div>
        )}
      </div>

      <div>
        <button
          type="button"
          onClick={() => setShowAdvanced((prev) => !prev)}
          className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-[#4A5468] hover:text-[#161B26] cursor-pointer"
        >
          {showAdvanced ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          Advanced: Fast-Tier Model Override (Math &amp; Related Works)
        </button>

        {showAdvanced && (
          <div className="mt-3">
            <label
              htmlFor="byok-fast-model-input"
              className="block text-[13px] font-semibold text-[#161B26] mb-1.5"
            >
              Fast-Tier Model (optional)
            </label>
            <input
              id="byok-fast-model-input"
              data-testid="fast-model-input"
              type="text"
              value={fastModelOverride}
              onChange={(e) => setFastModelOverride(e.target.value)}
              placeholder={`Defaults to primary model (${activeProviderOption.default_fast_model})`}
              className="w-full min-h-[44px] px-4 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] font-mono text-[#161B26]"
            />
          </div>
        )}
      </div>

      <label className="inline-flex items-center gap-2.5 text-[14px] text-[#161B26] cursor-pointer">
        <input
          type="checkbox"
          checked={setActiveOnSave}
          onChange={(e) => setSetActiveOnSave(e.target.checked)}
          className="w-4 h-4 rounded border-[#E8E6DF] accent-[#161B26]"
        />
        <span>Use this provider for all my paper analysis &amp; regeneration inference</span>
      </label>

      {testResult && (
        <div
          data-testid="api-key-test-result"
          className={`p-4 rounded-2xl border flex items-start gap-2.5 text-[13px] ${
            testResult.valid
              ? "bg-[#EDFBF3] border-[#B6EBD0] text-[#0A5C36]"
              : "bg-[#FFF1F3] border-[#F8C4CE] text-[#9E163D]"
          }`}
        >
          {testResult.valid ? (
            <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0" />
          ) : (
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
          )}
          <div>
            <div className="font-semibold">
              {testResult.valid ? "Connection verified" : "Verification failed"} ({testResult.latency_ms} ms)
            </div>
            <div>{testResult.message}</div>
          </div>
        </div>
      )}

      {statusMessage && (
        <div
          data-testid="api-key-status-message"
          className={`p-4 rounded-2xl border text-[13px] font-medium ${
            statusMessage.type === "success"
              ? "bg-[#EDFBF3] border-[#B6EBD0] text-[#0A5C36]"
              : "bg-[#FFF1F3] border-[#F8C4CE] text-[#9E163D]"
          }`}
        >
          {statusMessage.text}
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            data-testid="save-api-key-btn"
            disabled={saving}
            className="btn-prism min-h-[44px] px-6 py-2 text-[14px] cursor-pointer disabled:opacity-60"
          >
            {saving ? "Saving..." : "Save Key"}
          </button>
          <button
            type="button"
            data-testid="test-api-key-btn"
            disabled={testing}
            onClick={() => onTest({ apiKey: apiKeyInput.trim(), modelName: resolvedModelValue })}
            className="btn-prism-ghost min-h-[44px] px-5 py-2 text-[14px] cursor-pointer disabled:opacity-60"
          >
            {testing ? "Testing..." : "Test Connection"}
          </button>
        </div>

        {currentSaved && (
          <div className="flex items-center gap-2">
            {!confirmDelete ? (
              <button
                type="button"
                data-testid="delete-api-key-btn"
                onClick={() => setConfirmDelete(true)}
                className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-[#BF1E4B] hover:underline cursor-pointer"
              >
                <Trash2 className="w-4 h-4" />
                Remove Key
              </button>
            ) : (
              <>
                <button
                  type="button"
                  data-testid="confirm-delete-api-key-btn"
                  disabled={deleting}
                  onClick={handleDeleteClick}
                  className="px-4 py-2 rounded-full bg-[#BF1E4B] text-white text-[12px] font-semibold cursor-pointer disabled:opacity-60"
                >
                  {deleting ? "Removing..." : "Confirm Remove"}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmDelete(false)}
                  className="px-3 py-2 text-[12px] font-semibold text-[#4A5468] hover:text-[#161B26] cursor-pointer"
                >
                  Cancel
                </button>
              </>
            )}
          </div>
        )}
      </div>

      <div className="pt-4 border-t border-[#E8E6DF] flex items-start gap-2.5 text-[12px] text-[#4A5468]">
        <ShieldCheck className="w-4 h-4 mt-0.5 text-[#1EB36E] shrink-0" />
        <p className="leading-relaxed">
          Your API keys are encrypted at rest before storage and are never returned in plaintext.
          When a personal key is active, all paper analysis and regeneration jobs run directly against
          your provider account without falling back to host credits or mock responses.
        </p>
      </div>
    </form>
  );
}

export default function ApiKeysSettingsPanel() {
  const { data: summary, error: loadError, isLoading, mutate } = useApiKeySettings(true);

  const [selectedProviderOverride, setSelectedProviderOverride] = useState<LLMProviderType | null>(
    null
  );
  const selectedProvider: LLMProviderType =
    selectedProviderOverride ??
    (summary?.active_mode === "byok" && summary.active_provider ? summary.active_provider : "gemini");

  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [switchingMode, setSwitchingMode] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const [statusMessage, setStatusMessage] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);
  const [testResult, setTestResult] = useState<UserApiKeyTestResponse | null>(null);

  const providers = summary?.supported_providers?.length
    ? summary.supported_providers
    : DEFAULT_PROVIDERS;
  const activeProviderOption =
    providers.find((p) => p.provider === selectedProvider) || providers[0];
  const savedKeysByProvider = new Map<LLMProviderType, UserApiKeyItem>(
    (summary?.keys || []).map((item) => [item.provider, item])
  );
  const currentSaved = savedKeysByProvider.get(selectedProvider);

  const selectProvider = (provider: LLMProviderType) => {
    setSelectedProviderOverride(provider);
    setStatusMessage(null);
    setTestResult(null);
  };

  const refreshSummary = async (): Promise<UserApiKeysSummary | undefined> => {
    const next = await apiKeyApi.getSettings();
    await mutate(next, { revalidate: false });
    return next;
  };

  const handleSave = async ({
    apiKey,
    modelName,
    fastModelName,
    setActive,
  }: {
    apiKey: string;
    modelName: string;
    fastModelName: string;
    setActive: boolean;
  }): Promise<boolean> => {
    setSaving(true);
    setStatusMessage(null);
    try {
      await apiKeyApi.saveKey({
        provider: selectedProvider,
        api_key: apiKey || null,
        model_name: modelName || null,
        fast_model_name: fastModelName || null,
        set_active: setActive,
      });
      await refreshSummary();
      setStatusMessage({
        type: "success",
        text: `${activeProviderOption.display_name} key settings saved.`,
      });
      return true;
    } catch (err) {
      setStatusMessage({
        type: "error",
        text: extractErrorMessage(err, "Failed to save API key settings."),
      });
      return false;
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async ({
    apiKey,
    modelName,
  }: {
    apiKey: string;
    modelName: string;
  }) => {
    setTesting(true);
    setStatusMessage(null);
    setTestResult(null);
    try {
      const res = await apiKeyApi.testKey({
        provider: selectedProvider,
        api_key: apiKey || null,
        model_name: modelName || null,
      });
      setTestResult(res);
      if (!apiKey) {
        await refreshSummary();
      }
    } catch (err) {
      setStatusMessage({
        type: "error",
        text: extractErrorMessage(err, "Could not test API key."),
      });
    } finally {
      setTesting(false);
    }
  };

  const handleActivateProvider = async (provider: LLMProviderType) => {
    setSwitchingMode(true);
    setStatusMessage(null);
    try {
      await apiKeyApi.activateProvider(provider);
      await refreshSummary();
      const opt = providers.find((p) => p.provider === provider);
      setStatusMessage({
        type: "success",
        text: `Switched active inference to ${opt?.display_name || provider}.`,
      });
    } catch (err) {
      setStatusMessage({
        type: "error",
        text: extractErrorMessage(err, "Failed to activate provider."),
      });
    } finally {
      setSwitchingMode(false);
    }
  };

  const handleUseSystemDefault = async () => {
    setSwitchingMode(true);
    setStatusMessage(null);
    try {
      const updated = await apiKeyApi.useSystemDefault();
      await mutate(updated, { revalidate: false });
      setStatusMessage({
        type: "success",
        text: "Reverted inference to Prism system default.",
      });
    } catch (err) {
      setStatusMessage({
        type: "error",
        text: extractErrorMessage(err, "Failed to switch to system default."),
      });
    } finally {
      setSwitchingMode(false);
    }
  };

  const handleDelete = async () => {
    setDeleting(true);
    setStatusMessage(null);
    try {
      await apiKeyApi.deleteKey(selectedProvider);
      setTestResult(null);
      await refreshSummary();
      setStatusMessage({
        type: "success",
        text: `Removed saved ${activeProviderOption.display_name} API key.`,
      });
    } catch (err) {
      setStatusMessage({
        type: "error",
        text: extractErrorMessage(err, "Failed to delete API key."),
      });
    } finally {
      setDeleting(false);
    }
  };

  const activeProviderMeta = providers.find((p) => p.provider === summary?.active_provider);

  return (
    <div className="space-y-6" data-testid="api-keys-settings-panel">
      {/* Active Inference Mode Banner */}
      <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-6 md:p-7 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="inline-flex items-center gap-1.5 text-[12px] font-semibold uppercase tracking-wider text-[#4A5468]">
              <Sparkles className="w-3.5 h-3.5 text-[#D89617]" />
              Active Inference Mode
            </span>
            {summary?.active_mode === "byok" ? (
              <span
                data-testid="active-mode-badge"
                className="px-3 py-0.5 rounded-full bg-[#EDFBF3] border border-[#B6EBD0] text-[12px] font-semibold text-[#0A5C36]"
              >
                Personal API Key Active
              </span>
            ) : (
              <span
                data-testid="active-mode-badge"
                className="px-3 py-0.5 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[12px] font-semibold text-[#4A5468]"
              >
                System Default
              </span>
            )}
          </div>
          {isLoading ? (
            <p className="text-[14px] text-[#4A5468]">Loading inference configuration...</p>
          ) : summary?.active_mode === "byok" && summary.active_provider ? (
            <p className="text-[15px] font-semibold text-[#161B26]">
              {activeProviderMeta?.display_name || summary.active_provider} &middot;{" "}
              <code className="font-mono text-[13px] bg-[#FAF9F6] px-2 py-0.5 rounded-md border border-[#E8E6DF]">
                {summary.active_model || activeProviderMeta?.default_model}
              </code>
            </p>
          ) : (
            <p className="text-[15px] font-semibold text-[#161B26]">
              {summary?.system_default_provider || "mock"} &middot;{" "}
              <code className="font-mono text-[13px] bg-[#FAF9F6] px-2 py-0.5 rounded-md border border-[#E8E6DF]">
                {summary?.system_default_model || "default"}
              </code>
            </p>
          )}
        </div>

        {summary?.active_mode === "byok" && (
          <button
            type="button"
            data-testid="use-system-default-btn"
            disabled={switchingMode}
            onClick={handleUseSystemDefault}
            className="btn-prism-ghost min-h-[42px] px-5 py-2 text-[13px] cursor-pointer disabled:opacity-60"
          >
            Use System Default
          </button>
        )}
      </div>

      {loadError && (
        <div className="p-4 rounded-2xl bg-[#FFF1F3] border border-[#F8C4CE] text-[13px] text-[#9E163D]">
          Could not load saved API key settings. Please refresh and try again.
        </div>
      )}

      {/* Provider Selector Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {providers.map((opt) => {
          const saved = savedKeysByProvider.get(opt.provider);
          const isSelected = selectedProvider === opt.provider;
          return (
            <button
              key={opt.provider}
              type="button"
              data-testid={`provider-card-${opt.provider}`}
              onClick={() => selectProvider(opt.provider)}
              className={`text-left p-5 rounded-[22px] border transition-colors cursor-pointer ${
                isSelected
                  ? "bg-white border-[#161B26] shadow-sm"
                  : "bg-[#FAF9F6] border-[#E8E6DF] hover:bg-white"
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-[15px] font-semibold text-[#161B26]">
                  {opt.display_name}
                </span>
                {saved?.is_active ? (
                  <span className="px-2.5 py-0.5 rounded-full bg-[#EDFBF3] border border-[#B6EBD0] text-[11px] font-semibold text-[#0A5C36]">
                    Active
                  </span>
                ) : saved ? (
                  <span className="px-2.5 py-0.5 rounded-full bg-white border border-[#E8E6DF] text-[11px] font-semibold text-[#4A5468]">
                    Configured
                  </span>
                ) : (
                  <span className="text-[11px] font-medium text-[#7A8499]">Not set</span>
                )}
              </div>

              <div className="text-[12px] text-[#4A5468] space-y-1">
                {saved ? (
                  <>
                    <div className="font-mono text-[#161B26]">{saved.key_hint}</div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate">{saved.model_name || opt.default_model}</span>
                      <span
                        className={`font-semibold ${
                          saved.validation_status === "valid"
                            ? "text-[#0A5C36]"
                            : saved.validation_status === "invalid"
                              ? "text-[#BF1E4B]"
                              : "text-[#7A8499]"
                        }`}
                      >
                        {saved.validation_status === "valid"
                          ? "Verified"
                          : saved.validation_status === "invalid"
                            ? "Invalid"
                            : "Unverified"}
                      </span>
                    </div>
                  </>
                ) : (
                  <span>Default: {opt.default_model}</span>
                )}
              </div>
            </button>
          );
        })}
      </div>

      {/* Configuration Form */}
      <ProviderConfigForm
        key={`${selectedProvider}:${Boolean(summary)}`}
        activeMode={summary?.active_mode || "system"}
        activeProviderOption={activeProviderOption}
        currentSaved={currentSaved}
        saving={saving}
        testing={testing}
        switchingMode={switchingMode}
        deleting={deleting}
        statusMessage={statusMessage}
        testResult={testResult}
        onSave={handleSave}
        onTest={handleTest}
        onActivate={() => handleActivateProvider(selectedProvider)}
        onDelete={handleDelete}
      />
    </div>
  );
}
