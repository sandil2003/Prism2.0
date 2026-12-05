"use client";

import { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import Footer from "@/components/layout/Footer";
import { useAuth } from "@/lib/context/AuthContext";

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setIsLoading(true);
    try {
      const res = await login({ email, password });
      router.push(res.user.onboarding_completed ? "/dashboard" : "/onboarding");
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Invalid email or password.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-dot-grid text-[#171717] flex flex-col font-sans antialiased">
      <header className="h-16 px-6 md:px-12 border-b border-[#E5E7EB] flex justify-between items-center bg-white">
        <Link href="/" className="flex items-center gap-2.5">
          <Image src="/logo.svg" alt="Prism Logo" width={24} height={24} priority />
          <span className="text-lg font-bold tracking-tight text-[#171717]">Prism</span>
        </Link>

        <div className="flex items-center gap-3 text-sm">
          <span className="text-[#646873] hidden sm:inline">New to Prism?</span>
          <Link
            href="/signup"
            className="px-4 py-1.5 rounded-full bg-[#FFF1EB] text-[#F05A28] font-semibold hover:bg-[#ffe3d6] transition-colors"
          >
            Create Account
          </Link>
        </div>
      </header>

      <main className="flex-grow flex items-center justify-center px-4 py-12">
        <div className="w-full max-w-[440px] bg-white border border-[#E5E7EB] rounded-2xl shadow-sm p-8 md:p-10">
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-[#FFF1EB] border border-[#F05A28]/20 mb-4">
              <Image src="/logo.svg" alt="Prism" width={26} height={26} />
            </div>
            <h1 className="text-2xl font-bold text-[#171717] mb-1.5">Welcome back</h1>
            <p className="text-sm text-[#646873]">
              Sign in to access your Paper Bank, Projects, and tailored comprehension docs.
            </p>
          </div>

          {errorMessage && (
            <div className="mb-5 p-3.5 rounded-xl bg-[#FFF1EB] border border-[#F05A28]/30 text-[#171717] text-xs flex items-start gap-2">
              <span className="material-symbols-outlined text-[18px] text-[#F05A28] shrink-0">error</span>
              <span>{errorMessage}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-[#171717] mb-1.5">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="researcher@university.edu"
                className="w-full px-3.5 py-2.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] placeholder:text-[#9CA3AF] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/25 focus:border-[#F05A28] transition-all"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="block text-xs font-semibold text-[#171717]">Password</label>
                <span className="text-[11px] text-[#9CA3AF]">Argon2id protected</span>
              </div>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="w-full px-3.5 py-2.5 pr-10 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] placeholder:text-[#9CA3AF] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/25 focus:border-[#F05A28] transition-all"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#9CA3AF] hover:text-[#171717]"
                >
                  <span className="material-symbols-outlined text-[18px]">
                    {showPassword ? "visibility_off" : "visibility"}
                  </span>
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full btn-primary py-3 text-sm flex items-center justify-center gap-2 cursor-pointer mt-2"
            >
              {isLoading ? (
                <span>Signing in...</span>
              ) : (
                <>
                  <span>Sign In</span>
                  <span className="material-symbols-outlined text-[18px]">arrow_outward</span>
                </>
              )}
            </button>
          </form>

          <p className="text-center text-xs text-[#646873] mt-6">
            Don&apos;t have an account?{" "}
            <Link href="/signup" className="font-semibold text-[#F05A28] hover:underline">
              Sign up free
            </Link>
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
