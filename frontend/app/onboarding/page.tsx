"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/context/AuthContext";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import PrismIcon from "@/components/ui/PrismIcon";

const STEPS = [
  {
    key: "academic_level" as const,
    facetLabel: "First Facet · Background",
    title: "What best describes your current academic level?",
    subtitle: "Prism calibrates jargon expansion and context depth to match where you are.",
    options: [
      { value: "Undergraduate", label: "Undergraduate Student", desc: "Intuitive explanations, analogies, and clear definitions of technical terms." },
      { value: "Master's", label: "Master's / Graduate", desc: "Balanced methodology clarity, experimental baselines, and thesis takeaways." },
      { value: "PhD", label: "PhD Candidate", desc: "Full technical precision, architectural deltas, and subtle assumptions." },
      { value: "Researcher/Industry", label: "Industry / Academic Researcher", desc: "High-signal executive breakdown, metrics, and reproducibility focus." },
      { value: "Self-Learner", label: "Self-Learner / Practitioner", desc: "Practical intuition bridging concepts to real-world engineering." },
    ],
  },
  {
    key: "domain_familiarity" as const,
    facetLabel: "Second Facet · Context",
    title: "How familiar are you with the papers you plan to read?",
    subtitle: "Helps decide how much background context each Summary should include.",
    options: [
      { value: "Beginner", label: "New to the Field", desc: "Unpack foundational concepts and acronyms before diving into novelty." },
      { value: "Intermediate", label: "Intermediate", desc: "Brief refreshers on key terms with focus on the paper's core contribution." },
      { value: "Expert", label: "Domain Expert", desc: "Skip textbook basics and focus directly on novel deltas and evidence." },
    ],
  },
  {
    key: "math_comfort_level" as const,
    facetLabel: "Third Facet · Equations",
    title: "How should Prism explain equations and mathematical intuition?",
    subtitle: "Controls the depth of Mathematical & Technical Intuition across your papers.",
    options: [
      { value: "Conceptual", label: "Conceptual / Minimal Math", desc: "Explain what equations accomplish in plain English and visual intuition." },
      { value: "Applied", label: "Applied Calculus & Linear Algebra", desc: "Walk through symbols, parameter effects, and practical dimensions." },
      { value: "Formal", label: "Formal Proofs & Derivations", desc: "Preserve rigorous notation, loss formulations, and theoretical guarantees." },
    ],
  },
  {
    key: "preferred_explanation_style" as const,
    facetLabel: "Fourth Facet · Voice",
    title: "Which reading style helps you learn fastest?",
    subtitle: "You can switch profiles and regenerate any paper anytime from Settings.",
    options: [
      { value: "Intuitive", label: "Intuitive & Analogy-Driven", desc: "Story-like explanations with concrete mental models and examples." },
      { value: "Balanced", label: "Balanced Academic", desc: "Structured, clear prose blending intuition with scientific rigor." },
      { value: "Concise", label: "Concise & Technical", desc: "Crisp bullet points, metrics, and direct technical summaries." },
    ],
  },
];

export default function OnboardingPage() {
  const router = useRouter();
  const { isAuthenticated, isAuthLoading, completeOnboarding } = useAuth();
  const [stepIndex, setStepIndex] = useState(0);
  const [saving, setSaving] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [form, setForm] = useState({
    academic_level: "Undergraduate",
    domain_familiarity: "Beginner",
    math_comfort_level: "Conceptual",
    preferred_explanation_style: "Intuitive",
  });

  useEffect(() => {
    if (!isAuthLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isAuthLoading, isAuthenticated, router]);

  if (isAuthLoading || !isAuthenticated) {
    return (
      <div className="min-h-screen prism-caustic-bg flex items-center justify-center px-6">
        <div className="flex flex-col items-center gap-4 text-[15px] text-[#4A5468]">
          <div className="flex items-center gap-2.5">
            <span className="w-3 h-3 rounded-full bg-[#E03B68] animate-pulse" />
            <span className="w-3 h-3 rounded-full bg-[#F6BE32] animate-pulse [animation-delay:150ms]" />
            <span className="w-3 h-3 rounded-full bg-[#2CC47D] animate-pulse [animation-delay:300ms]" />
            <span className="w-3 h-3 rounded-full bg-[#38B6D8] animate-pulse [animation-delay:450ms]" />
          </div>
          <span className="font-medium">Preparing calibration...</span>
        </div>
      </div>
    );
  }

  const currentStep = STEPS[stepIndex];
  const activeFacet = prismSpectrum.getFacetByIndex(stepIndex);

  const handleFinish = async () => {
    setErrorMessage(null);
    setSaving(true);
    try {
      await completeOnboarding(form);
      router.push("/dashboard");
    } catch (err: unknown) {
      setErrorMessage(
        err instanceof Error ? err.message : "Could not save onboarding profile. Please try again."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen prism-caustic-bg flex flex-col items-center justify-center px-4 sm:px-6 py-8 sm:py-12 font-sans">
      <div className="w-full max-w-3xl glass-surface rounded-[24px] sm:rounded-[32px] p-5 sm:p-12">
        {/* Spectral 4-Facet Progress Header */}
        <div className="flex flex-wrap items-center justify-between gap-4 mb-5">
          <div
            className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-[13px] font-semibold border"
            style={{
              backgroundColor: activeFacet.softWash,
              borderColor: activeFacet.borderTint,
              color: activeFacet.textOnSoft,
            }}
          >
            <span
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: activeFacet.bright }}
            />
            <span>{currentStep.facetLabel}</span>
          </div>

          <button
            data-testid="onboarding-skip"
            type="button"
            onClick={handleFinish}
            disabled={saving}
            className="text-[14px] text-[#4A5468] hover:text-[#161B26] font-medium cursor-pointer py-1 px-2"
          >
            Skip with defaults
          </button>
        </div>

        {/* 4-Facet Spectral Ribbon */}
        <div className="grid grid-cols-4 gap-2.5 mb-9">
          {STEPS.map((s, idx) => {
            const facet = prismSpectrum.getFacetByIndex(idx);
            const filled = idx <= stepIndex;
            return (
              <div
                key={s.key}
                className="h-2 rounded-full transition-all duration-300"
                style={{
                  background: filled ? facet.gradient : "#E8E6DF",
                  opacity: filled ? 1 : 0.65,
                }}
              />
            );
          })}
        </div>

        {errorMessage && (
          <div
            data-testid="onboarding-error"
            role="alert"
            className="mb-6 p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[#931338] text-[14px] flex items-start gap-2.5"
          >
            <PrismIcon name="error" size={20} className="text-[#BF1E4B] shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        <h1 className="font-editorial text-3xl md:text-4xl font-semibold text-[#161B26] leading-[1.15] mb-3">
          {currentStep.title}
        </h1>
        <p className="text-[16px] text-[#4A5468] leading-relaxed mb-8">{currentStep.subtitle}</p>

        <div className="space-y-3.5 mb-10">
          {currentStep.options.map((opt) => {
            const selected = form[currentStep.key] === opt.value;
            return (
              <button
                key={opt.value}
                data-testid={`onboarding-option-${opt.value}`}
                type="button"
                onClick={() => setForm((prev) => ({ ...prev, [currentStep.key]: opt.value }))}
                className="w-full text-left p-5 rounded-2xl transition-all cursor-pointer flex items-start justify-between gap-4"
                style={{
                  backgroundColor: selected ? activeFacet.softWash : "#FFFFFF",
                  border: selected
                    ? `1.5px solid ${activeFacet.base}`
                    : "1px solid #E8E6DF",
                }}
              >
                <div>
                  <p className="text-[16px] font-semibold text-[#161B26] mb-1">{opt.label}</p>
                  <p className="text-[14px] text-[#4A5468] leading-relaxed">{opt.desc}</p>
                </div>
                <PrismIcon name={selected ? "check_circle" : "radio_button_unchecked"} size={24} className="shrink-0 mt-0.5" style={{ color: selected ? activeFacet.base : "#CFCBC0" }} />
              </button>
            );
          })}
        </div>

        <div className="flex items-center justify-between pt-6 border-t border-[#E8E6DF]">
          <button
            type="button"
            disabled={stepIndex === 0}
            onClick={() => setStepIndex((i) => Math.max(0, i - 1))}
            className="btn-prism-ghost min-h-[46px] px-6 py-2.5 text-[14px] disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
          >
            Back
          </button>

          {stepIndex < STEPS.length - 1 ? (
            <button
              data-testid="onboarding-next"
              type="button"
              onClick={() => setStepIndex((i) => i + 1)}
              className="btn-prism min-h-[46px] px-7 py-2.5 text-[15px] flex items-center gap-2 cursor-pointer"
            >
              <span>Continue</span>
              <PrismIcon name="arrow_forward" size={18} />
            </button>
          ) : (
            <button
              data-testid="onboarding-finish"
              type="button"
              disabled={saving}
              onClick={handleFinish}
              className="btn-prism min-h-[46px] px-7 py-2.5 text-[15px] flex items-center gap-2 cursor-pointer"
            >
              <span>{saving ? "Saving Profile..." : "Enter Prism Studio"}</span>
              <PrismIcon name="arrow_outward" size={18} />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
