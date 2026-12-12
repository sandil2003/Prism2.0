"use client";

import { useEffect, useState } from "react";
import {
  noteApi,
  type BackgroundProfile,
  type NoteTemplate,
  type OnboardingPayload,
  type TemplateField,
} from "@/lib/api";
import ApiKeysSettingsPanel from "@/components/settings/ApiKeysSettingsPanel";
import { useAuth } from "@/lib/context/AuthContext";

function ProfileEditorForm({
  profile,
  onSave,
}: {
  profile: BackgroundProfile | null;
  onSave: (payload: Partial<OnboardingPayload>) => Promise<BackgroundProfile>;
}) {
  const [academicLevel, setAcademicLevel] = useState(
    profile?.academic_level || "Undergraduate"
  );
  const [domainFamiliarity, setDomainFamiliarity] = useState(
    profile?.domain_familiarity || "Beginner"
  );
  const [mathComfort, setMathComfort] = useState(
    profile?.math_comfort_level || "Conceptual"
  );
  const [style, setStyle] = useState(profile?.preferred_explanation_style || "Intuitive");
  const [affiliation, setAffiliation] = useState(profile?.affiliation || "");
  const [primaryField, setPrimaryField] = useState(profile?.primary_field || "");
  const [profileSaved, setProfileSaved] = useState(false);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    await onSave({
      academic_level: academicLevel,
      domain_familiarity: domainFamiliarity,
      math_comfort_level: mathComfort,
      preferred_explanation_style: style,
      affiliation: affiliation || null,
      primary_field: primaryField || null,
    });
    setProfileSaved(true);
    setTimeout(() => setProfileSaved(false), 2500);
  };

  return (
    <form
      onSubmit={handleSaveProfile}
      className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-5 sm:p-7 md:p-9 space-y-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#E8E6DF]">
        <span className="text-[14px] font-medium text-[#4A5468]">
          Profile Calibration:{" "}
          <code className="font-mono text-[13px] text-[#161B26] bg-[#FAF9F6] px-2.5 py-1 rounded-lg border border-[#E8E6DF]">
            {profile?.profile_hash || "Active"}
          </code>
        </span>
        {profileSaved && (
          <span data-testid="settings-profile-saved" className="text-[13px] font-semibold text-[#0A5C36] bg-[#EDFBF3] border border-[#B6EBD0] px-4 py-1.5 rounded-full">
            Profile updated!
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
        <div>
          <label className="block text-[14px] font-semibold text-[#161B26] mb-2">
            Academic Level
          </label>
          <select
            data-testid="settings-academic-level"
            value={academicLevel}
            onChange={(e) => setAcademicLevel(e.target.value)}
            className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26]"
          >
            <option value="Undergraduate">Undergraduate</option>
            <option value="Master's">Master&apos;s</option>
            <option value="PhD">PhD</option>
            <option value="Researcher/Industry">Researcher / Industry</option>
            <option value="Self-Learner">Self-Learner</option>
          </select>
        </div>

        <div>
          <label className="block text-[14px] font-semibold text-[#161B26] mb-2">
            Domain Familiarity
          </label>
          <select
            value={domainFamiliarity}
            onChange={(e) => setDomainFamiliarity(e.target.value)}
            className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26]"
          >
            <option value="Beginner">Beginner</option>
            <option value="Intermediate">Intermediate</option>
            <option value="Expert">Expert</option>
          </select>
        </div>

        <div>
          <label className="block text-[14px] font-semibold text-[#161B26] mb-2">
            Math Comfort
          </label>
          <select
            value={mathComfort}
            onChange={(e) => setMathComfort(e.target.value)}
            className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26]"
          >
            <option value="Conceptual">Conceptual / Minimal Math</option>
            <option value="Applied">Applied Calculus &amp; Linear Algebra</option>
            <option value="Formal">Formal Proofs &amp; Derivations</option>
          </select>
        </div>

        <div>
          <label className="block text-[14px] font-semibold text-[#161B26] mb-2">
            Explanation Style
          </label>
          <select
            value={style}
            onChange={(e) => setStyle(e.target.value)}
            className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26]"
          >
            <option value="Intuitive">Intuitive &amp; Analogy-Driven</option>
            <option value="Balanced">Balanced Academic</option>
            <option value="Concise">Concise &amp; Technical</option>
          </select>
        </div>

        <div>
          <label className="block text-[14px] font-semibold text-[#161B26] mb-2">
            Affiliation
          </label>
          <input
            type="text"
            value={affiliation}
            onChange={(e) => setAffiliation(e.target.value)}
            placeholder="University or Lab"
            className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26]"
          />
        </div>

        <div>
          <label className="block text-[14px] font-semibold text-[#161B26] mb-2">
            Primary Field
          </label>
          <input
            type="text"
            value={primaryField}
            onChange={(e) => setPrimaryField(e.target.value)}
            placeholder="Computer Vision / NLP"
            className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26]"
          />
        </div>
      </div>

      <div className="pt-2">
        <button data-testid="settings-save-profile-btn" type="submit" className="btn-prism min-h-[46px] px-7 py-2.5 text-[14px] cursor-pointer">
          Save Background Profile
        </button>
      </div>
    </form>
  );
}

export default function SettingsPage() {
  const { profile, updateBackground } = useAuth();
  const [tab, setTab] = useState<"profile" | "api-keys" | "templates">("profile");

  const [templates, setTemplates] = useState<NoteTemplate[]>([]);
  const [tplName, setTplName] = useState("");
  const [tplFields, setTplFields] = useState<TemplateField[]>([
    {
      field_id: "core_idea",
      label: "Core Idea",
      helper_prompt: "Main thesis in 2 sentences",
      field_type: "markdown",
      required: true,
    },
  ]);

  const loadTemplates = () => {
    noteApi.listTemplates().then(setTemplates).catch(() => null);
  };

  useEffect(() => {
    noteApi.listTemplates().then(setTemplates).catch(() => null);
  }, []);

  const handleCreateTemplate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tplName.trim() || tplFields.length === 0) return;
    await noteApi.createTemplate({ name: tplName.trim(), fields_schema: tplFields });
    setTplName("");
    setTplFields([
      {
        field_id: "core_idea",
        label: "Core Idea",
        helper_prompt: "",
        field_type: "markdown",
        required: true,
      },
    ]);
    loadTemplates();
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-10 py-6 md:py-12 font-sans space-y-6 md:space-y-7">
      <div>
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[13px] font-semibold text-[#161B26] mb-3">
          <span className="w-2 h-2 rounded-full prism-hairline" />
          <span>Studio Calibration</span>
        </div>
        <h1 className="font-editorial text-2xl sm:text-3xl md:text-[38px] font-semibold text-[#161B26] mb-2">
          Profile, AI Keys &amp; Note Templates
        </h1>
        <p className="text-[15px] text-[#4A5468] leading-relaxed">
          Calibrate how Prism writes your paper Summary, configure your own LLM API keys, and manage custom structured note templates.
        </p>
      </div>

      <div className="flex overflow-x-auto no-scrollbar sm:inline-flex gap-1.5 p-1.5 bg-white border border-[#E8E6DF] rounded-2xl sm:rounded-full max-w-full">
        <button
          type="button"
          onClick={() => setTab("profile")}
          className={`min-h-[40px] px-4 sm:px-5 py-2 rounded-full text-[13px] font-semibold whitespace-nowrap shrink-0 cursor-pointer transition-colors ${
            tab === "profile" ? "bg-[#161B26] text-white" : "text-[#4A5468] hover:text-[#161B26]"
          }`}
        >
          Background Profile
        </button>
        <button
          type="button"
          data-testid="settings-tab-api-keys"
          onClick={() => setTab("api-keys")}
          className={`min-h-[40px] px-4 sm:px-5 py-2 rounded-full text-[13px] font-semibold whitespace-nowrap shrink-0 cursor-pointer transition-colors ${
            tab === "api-keys" ? "bg-[#161B26] text-white" : "text-[#4A5468] hover:text-[#161B26]"
          }`}
        >
          AI &amp; API Keys
        </button>
        <button
          type="button"
          onClick={() => setTab("templates")}
          className={`min-h-[40px] px-4 sm:px-5 py-2 rounded-full text-[13px] font-semibold whitespace-nowrap shrink-0 cursor-pointer transition-colors ${
            tab === "templates"
              ? "bg-[#161B26] text-white"
              : "text-[#4A5468] hover:text-[#161B26]"
          }`}
        >
          Structured Note Templates
        </button>
      </div>

      {tab === "profile" ? (
        <ProfileEditorForm
          key={profile?.profile_hash || "init"}
          profile={profile}
          onSave={updateBackground}
        />
      ) : tab === "api-keys" ? (
        <ApiKeysSettingsPanel />
      ) : (
        <div className="space-y-6">
          <form
            onSubmit={handleCreateTemplate}
            className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-5 sm:p-7 md:p-8 space-y-5"
          >
            <h2 className="font-editorial text-2xl font-semibold text-[#161B26]">
              Create Custom Note Template
            </h2>
            <input
              type="text"
              required
              value={tplName}
              onChange={(e) => setTplName(e.target.value)}
              placeholder="Template Name (e.g., Systems Engineering Review)"
              className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26]"
            />

            <div className="space-y-3">
              {tplFields.map((f, idx) => (
                <div
                  key={idx}
                  className="grid grid-cols-1 sm:grid-cols-3 gap-3 p-4 bg-[#FAF9F6] rounded-2xl border border-[#E8E6DF]"
                >
                  <input
                    type="text"
                    value={f.label}
                    onChange={(e) => {
                      const next = [...tplFields];
                      const lbl = e.target.value;
                      next[idx] = {
                        ...f,
                        label: lbl,
                        field_id:
                          lbl.toLowerCase().replace(/[^a-z0-9]+/g, "_") || `field_${idx}`,
                      };
                      setTplFields(next);
                    }}
                    placeholder="Section Label"
                    className="min-h-[42px] px-3.5 py-2 bg-white border border-[#E8E6DF] rounded-xl text-[14px]"
                  />
                  <input
                    type="text"
                    value={f.helper_prompt}
                    onChange={(e) => {
                      const next = [...tplFields];
                      next[idx] = { ...f, helper_prompt: e.target.value };
                      setTplFields(next);
                    }}
                    placeholder="Helper prompt..."
                    className="min-h-[42px] px-3.5 py-2 bg-white border border-[#E8E6DF] rounded-xl text-[14px]"
                  />
                  <select
                    value={f.field_type}
                    onChange={(e) => {
                      const next = [...tplFields];
                      next[idx] = {
                        ...f,
                        field_type: e.target.value as TemplateField["field_type"],
                      };
                      setTplFields(next);
                    }}
                    className="min-h-[42px] px-3.5 py-2 bg-white border border-[#E8E6DF] rounded-xl text-[14px]"
                  >
                    <option value="markdown">Markdown + KaTeX</option>
                    <option value="bullet_list">Bullet List</option>
                    <option value="rating">Rating</option>
                  </select>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
              <button
                type="button"
                onClick={() =>
                  setTplFields((prev) => [
                    ...prev,
                    {
                      field_id: `field_${prev.length + 1}`,
                      label: "New Section",
                      helper_prompt: "",
                      field_type: "markdown",
                      required: false,
                    },
                  ])
                }
                className="btn-prism-ghost min-h-[42px] px-5 py-2 text-[13px] cursor-pointer"
              >
                + Add Field
              </button>
              <button
                type="submit"
                className="btn-prism min-h-[44px] px-6 py-2 text-[14px] cursor-pointer"
              >
                Save Custom Template
              </button>
            </div>
          </form>

          <div className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-5 sm:p-7 md:p-8">
            <h2 className="font-editorial text-2xl font-semibold text-[#161B26] mb-4">
              Available Templates ({templates.length})
            </h2>
            <div className="divide-y divide-[#E8E6DF]">
              {templates.map((t) => (
                <div key={t.id} className="py-4 flex items-center justify-between gap-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="text-[15px] font-semibold text-[#161B26]">{t.name}</span>
                      {t.is_system_preset && (
                        <span className="px-3 py-0.5 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[12px] font-semibold text-[#4A5468]">
                          Preset
                        </span>
                      )}
                      {t.is_default && (
                        <span className="px-3 py-0.5 rounded-full bg-[#FEF9E7] border border-[#F6DF98] text-[#925305] text-[12px] font-semibold">
                          Default
                        </span>
                      )}
                    </div>
                    <p className="text-[14px] text-[#4A5468] mt-1">
                      {t.fields_schema.map((f) => f.label).join(" • ")}
                    </p>
                  </div>
                  {!t.is_system_preset && (
                    <button
                      type="button"
                      onClick={async () => {
                        await noteApi.deleteTemplate(t.id);
                        loadTemplates();
                      }}
                      className="text-[13px] text-[#BF1E4B] font-semibold hover:underline cursor-pointer"
                    >
                      Delete
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
