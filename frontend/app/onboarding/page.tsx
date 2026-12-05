"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/context/AuthContext";

const STEPS = [
  {
    key: "academic_level" as const,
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
    title: "How familiar are you with the papers you plan to read?",
    subtitle: "Helps decide how much background context each 4–5 section summary should include.",
    options: [
      { value: "Beginner", label: "New to the Field", desc: "Unpack foundational concepts and acronyms before diving into novelty." },
      { value: "Intermediate", label: "Intermediate", desc: "Brief refreshers on key terms with focus on the paper's core contribution." },
      { value: "Expert", label: "Domain Expert", desc: "Skip textbook basics and focus directly on novel deltas and evidence." },
    ],
  },
  {
    key: "math_comfort_level" as const,
    title: "How should Prism explain equations and mathematical intuition?",
    subtitle: "Controls the depth of Section 3 (Mathematical & Technical Intuition).",
    options: [
      { value: "Conceptual", label: "Conceptual / Minimal Math", desc: "Explain what equations accomplish in plain English and visual intuition." },
      { value: "Applied", label: "Applied Calculus & Linear Algebra", desc: "Walk through symbols, parameter effects, and practical dimensions." },
      { value: "Formal", label: "Formal Proofs & Derivations", desc: "Preserve rigorous notation, loss formulations, and theoretical guarantees." },
    ],
  },
  {
    key: "preferred_explanation_style" as const,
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

  const currentStep = STEPS[stepIndex];
  const progressPct = ((stepIndex + 1) / STEPS.length) * 100;

  const handleFinish = async () => {
    setSaving(true);
    try {
      await completeOnboarding(form);
      router.push("/dashboard");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-dot-grid flex flex-col items-center justify-center px-4 py-10 font-sans">
      <div className="w-full max-w-2xl bg-white border border-[#E5E7EB] rounded-2xl shadow-sm p-8 md:p-10">
        {/* Progress Header */}
        <div className="flex items-center justify-between mb-4">
          <span className="text-xs font-mono font-semibold text-[#F05A28]">
            Step {stepIndex + 1} of {STEPS.length} · AI Calibration
          </span>
          <button
            type="button"
            onClick={handleFinish}
            disabled={saving}
            className="text-xs text-[#646873] hover:text-[#171717] font-medium cursor-pointer"
          >
            Skip with defaults
          </button>
        </div>

        <div className="w-full h-2 bg-[#F7F8FA] rounded-full overflow-hidden mb-8 border border-[#E5E7EB]">
          <div
            className="h-full bg-[#F05A28] transition-all duration-300 rounded-full"
            style={{ width: `${progressPct}%` }}
          />
        </div>

        <h1 className="text-2xl md:text-[26px] font-bold text-[#171717] mb-2">{currentStep.title}</h1>
        <p className="text-sm text-[#646873] mb-6">{currentStep.subtitle}</p>

        <div className="space-y-3 mb-8">
          {currentStep.options.map((opt) => {
            const selected = form[currentStep.key] === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                onClick={() => setForm((prev) => ({ ...prev, [currentStep.key]: opt.value }))}
                className={`w-full text-left p-4 rounded-xl border transition-all cursor-pointer flex items-start justify-between gap-3 ${
                  selected
                    ? "border-[#F05A28] bg-[#FFF1EB]/70"
                    : "border-[#E5E7EB] bg-white hover:bg-[#F7F8FA]"
                }`}
              >
                <div>
                  <p className="text-sm font-semibold text-[#171717]">{opt.label}</p>
                  <p className="text-xs text-[#646873] mt-0.5">{opt.desc}</p>
                </div>
                <span
                  className={`material-symbols-outlined text-[20px] shrink-0 ${
                    selected ? "text-[#F05A28]" : "text-[#E5E7EB]"
                  }`}
                >
                  {selected ? "check_circle" : "radio_button_unchecked"}
                </span>
              </button>
            );
          })}
        </div>

        <div className="flex items-center justify-between pt-4 border-t border-[#E5E7EB]">
          <button
            type="button"
            disabled={stepIndex === 0}
            onClick={() => setStepIndex((i) => Math.max(0, i - 1))}
            className="px-4 py-2 rounded-full border border-[#E5E7EB] text-sm font-medium text-[#646873] hover:text-[#171717] disabled:opacity-40 cursor-pointer"
          >
            Back
          </button>

          {stepIndex < STEPS.length - 1 ? (
            <button
              type="button"
              onClick={() => setStepIndex((i) => i + 1)}
              className="btn-primary px-6 py-2.5 text-sm flex items-center gap-1.5 cursor-pointer"
            >
              <span>Continue</span>
              <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
            </button>
          ) : (
            <button
              type="button"
              disabled={saving}
              onClick={handleFinish}
              className="btn-primary px-6 py-2.5 text-sm flex items-center gap-1.5 cursor-pointer"
            >
              <span>{saving ? "Saving Profile..." : "Finish Setup"}</span>
              <span className="material-symbols-outlined text-[18px]">arrow_outward</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
