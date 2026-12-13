import Link from "next/link";
import Image from "next/image";

interface FooterLink {
  label: string;
  href: string;
}

interface FooterProps {
  className?: string;
  links?: FooterLink[];
}

const defaultLinks: FooterLink[] = [
  { label: "Showcase", href: "#showcase" },
  { label: "Story", href: "#story" },
  { label: "Capabilities", href: "#capabilities" },
  { label: "Workflow", href: "#workflow" },
  { label: "Sign In", href: "/login" },
  { label: "Get Started", href: "/signup" },
];

export default function Footer({ className = "", links = defaultLinks }: FooterProps) {
  return (
    <footer className={`bg-[#FAF9F6] mt-auto font-sans ${className}`}>
      <div className="h-[2px] w-full prism-hairline opacity-75" />
      <div className="max-w-7xl mx-auto py-8 sm:py-10 px-4 sm:px-10 lg:px-14 flex flex-col md:flex-row justify-between items-center gap-5 sm:gap-6">
        <div className="flex flex-wrap items-center justify-center gap-2.5 sm:gap-3">
          <Image
            src="/logo.svg"
            alt="Prism Logo"
            width={22}
            height={22}
            className="object-contain"
          />
          <span className="font-editorial text-lg font-semibold text-[#161B26]">Prism</span>
          <span className="text-[14px] text-[#6E788C] ml-1 sm:ml-2">
            © 2026 Prism Research
          </span>
        </div>

        <div className="flex flex-wrap justify-center items-center gap-x-5 gap-y-2 sm:gap-7 text-[14px] font-medium text-[#4A5468]">
          {links.map((link) => (
            <Link
              key={link.label}
              href={link.href}
              className="hover:text-[#161B26] transition-colors py-1"
            >
              {link.label}
            </Link>
          ))}
        </div>
      </div>
    </footer>
  );
}
