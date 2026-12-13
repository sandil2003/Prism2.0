"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/context/AuthContext";
import InteractiveResearchLogo from "@/components/landing/InteractiveResearchLogo";
import PrismIcon from "@/components/ui/PrismIcon";
import TurnstileWidget, { type TurnstileWidgetHandle } from "@/components/auth/TurnstileWidget";

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [turnstileToken, setTurnstileToken] = useState("");
  const turnstileRef = useRef<TurnstileWidgetHandle | null>(null);
  const turnstileEnabled = Boolean((process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "").trim());

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    if (turnstileEnabled && !turnstileToken) {
      setErrorMessage("Please complete the human verification check.");
      return;
    }

    setIsLoading(true);
    try {
      const res = await login({
        email,
        password,
        turnstile_token: turnstileToken || undefined,
      });
      const nextParam =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search).get("next")
          : null;
      const safeNext =
        nextParam && nextParam.startsWith("/") && !nextParam.startsWith("//")
          ? nextParam
          : "/dashboard";
      router.push(res.user.onboarding_completed ? safeNext : "/onboarding");
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Invalid email or password.");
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
          className="pointer-events-none absolute -top-24 -left-16 w-80 h-80 rounded-full blur-3xl opacity-35"
          style={{ background: "radial-gradient(circle, #E03B68 0%, transparent 70%)" }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute top-1/3 right-0 w-72 h-72 rounded-full blur-3xl opacity-25"
          style={{ background: "radial-gradient(circle, #F6BE32 0%, transparent 70%)" }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 left-12 w-80 h-80 rounded-full blur-3xl opacity-30"
          style={{ background: "radial-gradient(circle, #38B6D8 0%, transparent 70%)" }}
        />

        <Link href="/" className="relative z-10 inline-flex items-center gap-3 self-start">
          <Image src="/logo.svg" alt="Prism Logo" width={30} height={30} priority />
          <span className="font-editorial text-2xl font-semibold tracking-tight text-white">
            Prism
          </span>
        </Link>

        <div className="relative z-10 my-auto py-10">
          <div className="w-[150px] mb-10">
            <InteractiveResearchLogo isHeroMode={true} activeAccentHex="#38B6D8" />
          </div>

          <h2 className="font-editorial text-3xl xl:text-4xl font-semibold text-white leading-[1.18] mb-5">
            Every paper holds a{" "}
            <span className="italic font-normal text-[#F6BE32]">clearer spectrum</span> waiting to be seen.
          </h2>
          <p className="text-[15px] text-white/75 leading-[1.7] max-w-md">
            Return to your Paper Bank, personalized comprehension guides, mathematical intuition, and connected citations.
          </p>
        </div>

        <div className="relative z-10 pt-6 border-t border-white/15 flex items-center justify-between text-[13px] text-white/65">
          <span>Prism Research Workspace</span>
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
            <span className="text-[#4A5468] hidden sm:inline">New to Prism?</span>
            <Link
              href="/signup"
              className="min-h-[40px] px-5 py-2 rounded-full bg-[#FDF1F5] border border-[#F3C4D3] text-[#931338] font-semibold hover:bg-[#FCE4EC] transition-colors inline-flex items-center"
            >
              Create Account
            </Link>
          </div>
        </header>

        <main className="flex-1 flex items-center justify-center px-4 sm:px-12 py-8 sm:py-10">
          <div className="w-full max-w-[460px]">
            <div className="mb-9">
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#ECF8FC] border border-[#B6E2EF] text-[13px] font-semibold text-[#14667D] mb-4">
                <span className="w-2 h-2 rounded-full bg-[#248FAD]" />
                <span>Welcome Back</span>
              </div>
              <h1 className="font-editorial text-3xl sm:text-4xl font-semibold text-[#161B26] mb-2.5">
                Sign in to your studio
              </h1>
              <p className="text-[15px] text-[#4A5468] leading-relaxed">
                Access your curated Paper Bank, reading notes, and personalized paper guides.
              </p>
            </div>

            {errorMessage && (
              <div
                data-testid="login-error"
                role="alert"
                className="mb-6 p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[#931338] text-[14px] flex items-start gap-2.5"
              >
                <PrismIcon name="error" size={20} className="text-[#BF1E4B] shrink-0" />
                <span>{errorMessage}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label
                  htmlFor="login-email"
                  className="block text-[14px] font-semibold text-[#161B26] mb-2"
                >
                  Email Address
                </label>
                <input
                  id="login-email"
                  data-testid="login-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="researcher@university.edu"
                  className="w-full min-h-[48px] px-4 py-3 bg-white border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] placeholder:text-[#6E788C] focus:outline-none focus:ring-2 focus:ring-[#248FAD]/25 focus:border-[#248FAD] transition-all"
                />
              </div>

              <div>
                <label
                  htmlFor="login-password"
                  className="block text-[14px] font-semibold text-[#161B26] mb-2"
                >
                  Password
                </label>
                <div className="relative">
                  <input
                    id="login-password"
                    data-testid="login-password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="w-full min-h-[48px] px-4 py-3 pr-12 bg-white border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] placeholder:text-[#6E788C] focus:outline-none focus:ring-2 focus:ring-[#248FAD]/25 focus:border-[#248FAD] transition-all"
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
              </div>

              <TurnstileWidget
                ref={turnstileRef}
                action="login"
                onTokenChange={setTurnstileToken}
              />

              <button
                data-testid="login-submit"
                type="submit"
                disabled={isLoading || (turnstileEnabled && !turnstileToken)}
                className="w-full btn-prism min-h-[50px] py-3.5 text-[15px] flex items-center justify-center gap-2.5 cursor-pointer mt-2"
              >
                {isLoading ? (
                  <span>Signing in...</span>
                ) : (
                  <>
                    <span>Sign In</span>
                    <PrismIcon name="arrow_outward" size={18} />
                  </>
                )}
              </button>
            </form>

            <p className="text-[14px] text-[#4A5468] mt-8">
              Don&apos;t have an account yet?{" "}
              <Link href="/signup" className="font-semibold text-[#BF1E4B] hover:underline">
                Create one free
              </Link>
            </p>
          </div>
        </main>
      </div>
    </div>
  );
}
