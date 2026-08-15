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
  { label: "Product", href: "#product" },
  { label: "Research", href: "#research" },
  { label: "Pricing", href: "#pricing" },
  { label: "Privacy Policy", href: "#privacy" },
  { label: "Terms of Service", href: "#terms" },
  { label: "Contact Support", href: "#contact" },
];

export default function Footer({ className = "", links = defaultLinks }: FooterProps) {
  return (
    <footer
      className={`bg-white border-t border-gray-200 py-6 px-6 md:px-12 flex flex-col md:flex-row justify-between items-center gap-4 text-xs text-gray-500 mt-auto ${className}`}
    >
      <div className="flex items-center gap-2">
        <div className="h-4 w-4 relative flex items-center justify-center opacity-75 grayscale hover:grayscale-0 transition-all">
          <Image
            src="/prism-logo.jpg"
            alt="Prism Logo"
            width={16}
            height={16}
            className="object-contain"
          />
        </div>
        <span className="font-medium text-gray-700">Prism</span>
        <span className="ml-1 text-gray-500">© 2026 Prism Research AI. All rights reserved.</span>
      </div>

      <div className="flex flex-wrap justify-center items-center gap-6 font-medium text-gray-600">
        {links.map((link) => (
          <Link
            key={link.label}
            href={link.href}
            className="hover:text-gray-900 transition-colors"
          >
            {link.label}
          </Link>
        ))}
      </div>
    </footer>
  );
}
