"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/context/AuthContext";
import InteractiveResearchLogo from "@/components/landing/InteractiveResearchLogo";
import PrismIcon from "@/components/ui/PrismIcon";
import TurnstileWidget, { type TurnstileWidgetHandle } from "@/components/auth/TurnstileWidget";

export default function SignUpPage() {
  const router = useRouter();
  const { signup } = useAuth();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [affiliation, setAffiliation] = useState("");
  const [primaryField, setPrimaryField] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [turnstileToken, setTurnstileToken] = useState("");
  const turnstileRef = useRef<TurnstileWidgetHandle | null>(null);
  const turnstileEnabled = Boolean((process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "").trim());

  const hasMinLen = password.length >= 10;
  const hasLetterAndDigit = /[A-Za-z]/.test(password) && /\d/.test(password);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    if (!hasMinLen || !hasLetterAndDigit) {
      setErrorMessage("Password must be at least 10 characters and include both letters and numbers.");
      return;
    }

    if (turnstileEnabled && !turnstileToken) {
      setErrorMessage("Please complete the human verification check.");
      return;
    }

    setIsLoading(true);
    try {
      await signup({
        name,
        email,
        password,
        affiliation: affiliation || undefined,
        primary_field: primaryField || undefined,
        turnstile_token: turnstileToken || undefined,
      });
      router.push("/onboarding");
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to create account.");
      turnstileRef.current?.reset();
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#FAF9F6] text-[#161B26] grid grid-cols-1 lg:grid-cols-12 font-sans antialiased">
      {/* Left Gallery Panel */}
      <aside className="hidden lg:flex lg:col-span-5 relative overflow-hidden bg-[#161B26] text-white flex-col justify-between p-12 xl:p-14">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -right-12 w-80 h-80 rounded-full blur-3xl opacity-35"
          style={{ background: "radial-gradient(circle, #F6BE32 0%, transparent 70%)" }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute top-1/2 -left-16 w-80 h-80 rounded-full blur-3xl opacity-30"
          style={{ background: "radial-gradient(circle, #E03B68 0%, transparent 70%)" }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 right-8 w-80 h-80 rounded-full blur-3xl opacity-30"
          style={{ background: "radial-gradient(circle, #3DD68C 0%, transparent 70%)" }}
        />

        <Link href="/" className="relative z-10 inline-flex items-center gap-3 self-start">
          <Image src="/logo.svg" alt="Prism Logo" width={30} height={30} priority />
          <span className="font-editorial text-2xl font-semibold tracking-tight text-white">
            Prism
          </span>
        </Link>

        <div className="relative z-10 my-auto py-10">
          <div className="w-[150px] mb-10">
            <InteractiveResearchLogo isHeroMode={true} activeAccentHex="#F6BE32" />
          </div>

          <h2 className="font-editorial text-3xl xl:text-4xl font-semibold text-white leading-[1.18] mb-5">
            Research comprehension tuned to{" "}
            <span className="italic font-normal text-[#3DD68C]">your perspective.</span>
          </h2>
          <p className="text-[15px] text-white/75 leading-[1.7] max-w-md">
            Start with four quick questions so every Summary matches your mathematical comfort and domain background.
          </p>
        </div>

        <div className="relative z-10 pt-6 border-t border-white/15 flex items-center justify-between text-[13px] text-white/65">
          <span>4-Facet Personalized Studio</span>
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[#E03B68]" />
            <span className="w-2 h-2 rounded-full bg-[#F6BE32]" />
            <span className="w-2 h-2 rounded-full bg-[#2CC47D]" />
            <span className="w-2 h-2 rounded-full bg-[#38B6D8]" />
          </div>
        </div>
      </aside>

      {/* Right Open Studio */}
      <div className="lg:col-span-7 flex flex-col min-h-screen">
        <div className="h-[3px] w-full prism-hairline lg:hidden" />

        <header className="px-4 sm:px-12 py-5 sm:py-6 flex justify-between items-center gap-3">
          <Link href="/" className="flex items-center gap-2.5 lg:invisible">
            <Image src="/logo.svg" alt="Prism Logo" width={26} height={26} priority />
            <span className="font-editorial text-xl font-semibold text-[#161B26]">Prism</span>
          </Link>

          <div className="flex items-center gap-3 text-[14px]">
            <span className="text-[#4A5468] hidden sm:inline">Already have an account?</span>
            <Link
              href="/login"
              className="min-h-[40px] px-5 py-2 rounded-full bg-[#ECF8FC] border border-[#B6E2EF] text-[#14667D] font-semibold hover:bg-[#DCF1F8] transition-colors inline-flex items-center"
            >
              Sign In
            </Link>
          </div>
        </header>

        <main className="flex-1 flex items-center justify-center px-4 sm:px-12 py-6 sm:py-8">
          <div className="w-full max-w-[500px]">
            <div className="mb-8">
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#FEF9E7] border border-[#F6DF98] text-[13px] font-semibold text-[#925305] mb-4">
                <span className="w-2 h-2 rounded-full bg-[#D89617]" />
                <span>Personalized Research Workspace</span>
              </div>
              <h1 className="font-editorial text-3xl sm:text-4xl font-semibold text-[#161B26] mb-2.5">
                Create your account
              </h1>
              <p className="text-[15px] text-[#4A5468] leading-relaxed">
                Next, we&apos;ll ask four quick questions to tailor paper explanations to your background.
              </p>
            </div>

            {errorMessage && (
              <div
                data-testid="signup-error"
                role="alert"
                className="mb-6 p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[#931338] text-[14px] flex items-start gap-2.5"
              >
                <PrismIcon name="error" size={20} className="text-[#BF1E4B] shrink-0" />
                <span>{errorMessage}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label
                  htmlFor="signup-name"
                  className="block text-[14px] font-semibold text-[#161B26] mb-1.5"
                >
                  Full Name
                </label>
                <input
                  id="signup-name"
                  data-testid="signup-name"
                  type="text"
                  autoComplete="name"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Alex Rivera"
                  className="w-full min-h-[48px] px-4 py-2.5 bg-white border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] placeholder:text-[#6E788C] focus:outline-none focus:ring-2 focus:ring-[#D89617]/25 focus:border-[#D89617] transition-all"
                />
              </div>

              <div>
                <label
                  htmlFor="signup-email"
                  className="block text-[14px] font-semibold text-[#161B26] mb-1.5"
                >
                  Email Address
                </label>
                <input
                  id="signup-email"
                  data-testid="signup-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="alex@university.edu"
                  className="w-full min-h-[48px] px-4 py-2.5 bg-white border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] placeholder:text-[#6E788C] focus:outline-none focus:ring-2 focus:ring-[#D89617]/25 focus:border-[#D89617] transition-all"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label
                    htmlFor="signup-affiliation"
                    className="block text-[14px] font-semibold text-[#161B26] mb-1.5"
                  >
                    Affiliation <span className="text-[#6E788C] font-normal">(Optional)</span>
                  </label>
                  <input
                    id="signup-affiliation"
                    type="text"
                    autoComplete="organization"
                    value={affiliation}
                    onChange={(e) => setAffiliation(e.target.value)}
                    placeholder="MIT / AI Lab"
                    className="w-full min-h-[48px] px-4 py-2.5 bg-white border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] placeholder:text-[#6E788C] focus:outline-none focus:ring-2 focus:ring-[#D89617]/25 focus:border-[#D89617] transition-all"
                  />
                </div>
                <div>
                  <label
                    htmlFor="signup-primary-field"
                    className="block text-[14px] font-semibold text-[#161B26] mb-1.5"
                  >
                    Primary Field <span className="text-[#6E788C] font-normal">(Optional)</span>
                  </label>
                  <input
                    id="signup-primary-field"
                    type="text"
                    value={primaryField}
                    onChange={(e) => setPrimaryField(e.target.value)}
                    placeholder="Computer Vision / NLP"
                    className="w-full min-h-[48px] px-4 py-2.5 bg-white border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] placeholder:text-[#6E788C] focus:outline-none focus:ring-2 focus:ring-[#D89617]/25 focus:border-[#D89617] transition-all"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="signup-password"
                  className="block text-[14px] font-semibold text-[#161B26] mb-1.5"
                >
                  Password
                </label>
                <div className="relative">
                  <input
                    id="signup-password"
                    data-testid="signup-password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Min 10 characters with letters & numbers"
                    className="w-full min-h-[48px] px-4 py-2.5 pr-12 bg-white border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] placeholder:text-[#6E788C] focus:outline-none focus:ring-2 focus:ring-[#D89617]/25 focus:border-[#D89617] transition-all"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[#6E788C] hover:text-[#161B26] p-1 cursor-pointer"
                  >
                    <PrismIcon name={showPassword ? "visibility_off" : "visibility"} size={20} />
                  </button>
                </div>
                <div className="flex flex-wrap items-center gap-5 mt-2.5 text-[13px]">
                  <span className={hasMinLen ? "text-[#0F7E4A] font-semibold" : "text-[#6E788C]"}>
                    {hasMinLen ? "✓" : "•"} 10+ characters
                  </span>
                  <span
                    className={
                      hasLetterAndDigit ? "text-[#0F7E4A] font-semibold" : "text-[#6E788C]"
                    }
                  >
                    {hasLetterAndDigit ? "✓" : "•"} Letters &amp; numbers
                  </span>
                </div>
              </div>

              <TurnstileWidget
                ref={turnstileRef}
                action="signup"
                onTokenChange={setTurnstileToken}
              />

              <button
                data-testid="signup-submit"
                type="submit"
                disabled={isLoading || (turnstileEnabled && !turnstileToken)}
                className="w-full btn-prism min-h-[50px] py-3.5 text-[15px] flex items-center justify-center gap-2.5 cursor-pointer mt-3"
              >
                {isLoading ? (
                  <span>Creating Account...</span>
                ) : (
                  <>
                    <span>Continue to Calibration</span>
                    <PrismIcon name="arrow_outward" size={18} />
                  </>
                )}
              </button>
            </form>
          </div>
        </main>
      </div>
    </div>
  );
}
