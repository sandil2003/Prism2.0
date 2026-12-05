"use client";

import { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import Footer from "@/components/layout/Footer";
import { useAuth } from "@/lib/context/AuthContext";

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

  const hasMinLen = password.length >= 10;
  const hasLetterAndDigit = /[A-Za-z]/.test(password) && /\d/.test(password);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    if (!hasMinLen || !hasLetterAndDigit) {
      setErrorMessage("Password must be at least 10 characters and include both letters and numbers.");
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
      });
      router.push("/onboarding");
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to create account.");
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
          <span className="text-[#646873] hidden sm:inline">Already have an account?</span>
          <Link
            href="/login"
            className="px-4 py-1.5 rounded-full bg-[#FFF1EB] text-[#F05A28] font-semibold hover:bg-[#ffe3d6] transition-colors"
          >
            Sign In
          </Link>
        </div>
      </header>

      <main className="flex-grow flex items-center justify-center px-4 py-10">
        <div className="w-full max-w-[480px] bg-white border border-[#E5E7EB] rounded-2xl shadow-sm p-8 md:p-10">
          <div className="text-center mb-7">
            <span className="inline-block px-3 py-1 rounded-full bg-[#FFF1EB] text-[#F05A28] text-xs font-semibold mb-3">
              Personalized Research Workspace
            </span>
            <h1 className="text-2xl font-bold text-[#171717] mb-1.5">Create your account</h1>
            <p className="text-sm text-[#646873]">
              Next, we&apos;ll ask 4 quick questions to tailor paper explanations to your background.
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
              <label className="block text-xs font-semibold text-[#171717] mb-1.5">Full Name</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Alex Rivera"
                className="w-full px-3.5 py-2.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/25 focus:border-[#F05A28]"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#171717] mb-1.5">Email Address</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="alex@university.edu"
                className="w-full px-3.5 py-2.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/25 focus:border-[#F05A28]"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-[#171717] mb-1.5">
                  Affiliation <span className="text-[#9CA3AF] font-normal">(Optional)</span>
                </label>
                <input
                  type="text"
                  value={affiliation}
                  onChange={(e) => setAffiliation(e.target.value)}
                  placeholder="MIT / AI Lab"
                  className="w-full px-3.5 py-2.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/25 focus:border-[#F05A28]"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-[#171717] mb-1.5">
                  Primary Field <span className="text-[#9CA3AF] font-normal">(Optional)</span>
                </label>
                <input
                  type="text"
                  value={primaryField}
                  onChange={(e) => setPrimaryField(e.target.value)}
                  placeholder="Computer Vision / NLP"
                  className="w-full px-3.5 py-2.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/25 focus:border-[#F05A28]"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#171717] mb-1.5">Password</label>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Min 10 characters with letters & numbers"
                  className="w-full px-3.5 py-2.5 pr-10 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/25 focus:border-[#F05A28]"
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
              <div className="flex items-center gap-4 mt-2 text-[11px]">
                <span className={hasMinLen ? "text-emerald-600 font-medium" : "text-[#9CA3AF]"}>
                  • 10+ characters
                </span>
                <span className={hasLetterAndDigit ? "text-emerald-600 font-medium" : "text-[#9CA3AF]"}>
                  • Letters & numbers
                </span>
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full btn-primary py-3 text-sm flex items-center justify-center gap-2 cursor-pointer mt-2"
            >
              {isLoading ? (
                <span>Creating Account...</span>
              ) : (
                <>
                  <span>Get Started</span>
                  <span className="material-symbols-outlined text-[18px]">arrow_outward</span>
                </>
              )}
            </button>
          </form>
        </div>
      </main>
      <Footer />
    </div>
  );
}
