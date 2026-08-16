"use client";

import { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import Footer from "@/components/layout/Footer";
import { loginUser, registerUser } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [isSignUp, setIsSignUp] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setIsLoading(true);

    try {
      if (isSignUp) {
        await registerUser({
          name,
          email,
          password,
        });
      } else {
        await loginUser({
          email,
          password,
        });
      }
      router.push("/dashboard");
    } catch (err: unknown) {
      if (err instanceof Error) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("Authentication failed. Please try again.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f7f9fb] text-[#111827] flex flex-col font-sans antialiased selection:bg-gray-200">
      {/* Top Header */}
      <header className="h-16 px-6 md:px-12 border-b border-gray-200/80 flex justify-between items-center bg-white">
        {/* Brand Link */}
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="h-6 w-6 relative flex items-center justify-center">
            <Image
              src="/logo.svg"
              alt="Prism Logo"
              width={24}
              height={24}
              className="object-contain"
              priority
            />
          </div>
          <span className="text-lg font-bold tracking-tight text-[#111827] group-hover:text-blue-900 transition-colors">
            Prism
          </span>
        </Link>

        {/* Header Right */}
        <div className="flex items-center gap-4 text-[13px]">
          <span className="text-gray-500 hidden sm:inline">Don&apos;t have an account?</span>
          <Link
            href="/signup"
            className="font-semibold text-[#192231] hover:underline"
          >
            Create Account
          </Link>
        </div>
      </header>

      {/* Main Container */}
      <main className="flex-grow flex items-center justify-center px-4 py-12 md:py-16">
        <div className="w-full max-w-[440px] bg-white border border-gray-200/90 rounded-2xl shadow-sm p-8 md:p-10">
          {/* Logo & Headline */}
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-gray-50 border border-gray-200/80 mb-4 shadow-2xs">
              <Image
                src="/logo.svg"
                alt="Prism"
                width={28}
                height={28}
                className="object-contain"
              />
            </div>
            <h1 className="text-2xl md:text-[28px] font-serif font-bold text-[#0e1626] tracking-tight mb-2">
              {isSignUp ? "Create your Prism account" : "Welcome back to Prism"}
            </h1>
            <p className="text-[14px] font-serif text-[#6b7280] leading-relaxed">
              {isSignUp
                ? "Join the multi-agent workspace to synthesize research into intuition."
                : "Enter your credentials to access your research intuition workspace."}
            </p>
          </div>

          {/* Social / Academic Single Sign-On */}
          <div className="space-y-2.5 mb-6">
            <button
              type="button"
              onClick={() => router.push("/dashboard")}
              className="w-full flex items-center justify-center gap-3 px-4 py-2.5 border border-gray-200/90 rounded-lg text-[13px] font-medium text-gray-700 bg-white hover:bg-gray-50 transition-colors shadow-2xs"
            >
              <svg className="w-4 h-4" viewBox="0 0 24 24">
                <path
                  fill="#4285F4"
                  d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
                />
                <path
                  fill="#34A853"
                  d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
                />
                <path
                  fill="#FBBC05"
                  d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
                />
                <path
                  fill="#EA4335"
                  d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
                />
              </svg>
              Continue with Google
            </button>

            <button
              type="button"
              onClick={() => router.push("/dashboard")}
              className="w-full flex items-center justify-center gap-3 px-4 py-2.5 border border-gray-200/90 rounded-lg text-[13px] font-medium text-gray-700 bg-white hover:bg-gray-50 transition-colors shadow-2xs"
            >
              <svg className="w-4 h-4 fill-current text-gray-800" viewBox="0 0 24 24">
                <path
                  fillRule="evenodd"
                  clipRule="evenodd"
                  d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"
                />
              </svg>
              Continue with GitHub
            </button>

            <button
              type="button"
              onClick={() => router.push("/dashboard")}
              className="w-full flex items-center justify-center gap-3 px-4 py-2.5 border border-gray-200/90 rounded-lg text-[13px] font-medium text-gray-700 bg-white hover:bg-gray-50 transition-colors shadow-2xs"
            >
              <span className="w-4 h-4 rounded-full bg-[#a6ce39] text-white flex items-center justify-center font-bold text-[9px] leading-none">
                iD
              </span>
              Sign in with ORCID / Academic SSO
            </button>
          </div>

          {/* Divider */}
          <div className="relative flex items-center justify-center mb-6">
            <div className="border-t border-gray-200/80 w-full" />
          </div>

          {/* Error Message Alert */}
          {errorMessage && (
            <div className="mb-5 p-3.5 bg-red-50 border border-red-200 text-red-700 text-[13px] rounded-lg flex items-start gap-2.5">
              <span className="material-symbols-outlined text-[18px] shrink-0 text-red-500 mt-0.5">
                error
              </span>
              <span>{errorMessage}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-4">
            {isSignUp && (
              <div>
                <label className="block text-[13px] font-medium text-gray-700 mb-1.5">
                  Full Name
                </label>
                <input
                  type="text"
                  required={isSignUp}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Dr. Alan Turing"
                  className="w-full px-3.5 py-2.5 bg-white border border-gray-300 rounded-lg text-[14px] text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#192231]/20 focus:border-[#192231] transition-all"
                />
              </div>
            )}

            <div>
              <label className="block text-[13px] font-medium text-gray-700 mb-1.5">
                Email Address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="researcher@institution.edu"
                className="w-full px-3.5 py-2.5 bg-white border border-gray-300 rounded-lg text-[14px] text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#192231]/20 focus:border-[#192231] transition-all"
              />
            </div>

            <div>
              <div className="flex justify-between items-center mb-1.5">
                <label className="block text-[13px] font-medium text-gray-700">
                  Password
                </label>
                {!isSignUp && (
                  <Link
                    href="#forgot"
                    className="text-[12px] text-gray-500 hover:text-[#111827] transition-colors"
                  >
                    Forgot password?
                  </Link>
                )}
              </div>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full px-3.5 py-2.5 pr-10 bg-white border border-gray-300 rounded-lg text-[14px] text-gray-900 placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#192231]/20 focus:border-[#192231] transition-all"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 transition-colors p-1"
                >
                  <span className="material-symbols-outlined text-[18px]">
                    {showPassword ? "visibility_off" : "visibility"}
                  </span>
                </button>
              </div>
            </div>

            {!isSignUp && (
              <div className="flex items-center gap-2 pt-1">
                <input
                  id="remember-me"
                  type="checkbox"
                  defaultChecked
                  className="h-4 w-4 rounded border-gray-300 text-[#192231] focus:ring-[#192231]"
                />
                <label htmlFor="remember-me" className="text-[13px] text-gray-600 cursor-pointer">
                  Remember this device for 30 days
                </label>
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="w-full bg-[#192231] hover:bg-[#253247] text-white text-[14px] font-medium py-2.5 px-4 rounded-lg transition-all shadow-sm flex items-center justify-center gap-2 mt-2 cursor-pointer disabled:opacity-75"
            >
              {isLoading ? (
                <>
                  <span className="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Authenticating...</span>
                </>
              ) : isSignUp ? (
                "Create Account"
              ) : (
                "Sign In to Research Workspace"
              )}
            </button>
          </form>

          {/* Legal agreement subtext */}
          <p className="text-[11px] text-gray-400 text-center mt-6 leading-relaxed">
            By continuing, you agree to Prism&apos;s{" "}
            <Link href="#terms" className="underline hover:text-gray-600">
              Terms of Service
            </Link>{" "}
            and{" "}
            <Link href="#privacy" className="underline hover:text-gray-600">
              Privacy Policy
            </Link>
            .
          </p>
        </div>
      </main>

      {/* Footer */}
      <Footer
        links={[
          { label: "Privacy Policy", href: "#privacy" },
          { label: "Terms of Service", href: "#terms" },
          { label: "Contact Support", href: "#help" },
        ]}
      />
    </div>
  );
}
