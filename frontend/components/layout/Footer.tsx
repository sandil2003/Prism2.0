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
  { label: "Log In", href: "/login" },
  { label: "Get Started", href: "/signup" },
];

export default function Footer({ className = "", links = defaultLinks }: FooterProps) {
  return (
    <footer
      className={`bg-white border-t border-[#E5E7EB] py-6 px-6 md:px-12 flex flex-col md:flex-row justify-between items-center gap-4 text-xs text-[#646873] mt-auto font-sans ${className}`}
    >
      <div className="flex items-center gap-2">
        <div className="h-4 w-4 relative flex items-center justify-center">
          <Image
            src="/logo.svg"
            alt="Prism Logo"
            width={16}
            height={16}
            className="object-contain"
          />
        </div>
        <span className="text-[#646873]">© 2026 Prism Research.</span>
      </div>

      <div className="flex flex-wrap justify-center items-center gap-6 font-medium text-[#646873]">
        {links.map((link) => (
          <Link
            key={link.label}
            href={link.href}
            className="hover:text-[#171717] transition-colors"
          >
            {link.label}
          </Link>
        ))}
      </div>
    </footer>
  );
}
