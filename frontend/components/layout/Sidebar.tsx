import Link from 'next/link';

export default function Sidebar() {
  return (
    <nav className="hidden md:flex flex-col h-screen fixed left-0 top-0 py-lg px-md bg-surface-container-lowest border-r border-outline-variant w-64 z-20">
      <div className="mb-xl flex items-center gap-sm">
        <img
          alt="Prism Logo"
          className="h-8 w-8 object-contain"
          src="/prism-logo.jpg"
        />
        <div>
          <h1 className="text-headline-md font-semibold text-primary">Prism&nbsp;</h1>
          <p className="text-label-sm text-secondary">Research Assistant</p>
        </div>
      </div>
      
      <div className="flex-grow flex flex-col gap-sm">
        <Link href="/dashboard" className="flex items-center gap-md px-md py-sm rounded-lg text-secondary hover:bg-surface-container transition-colors duration-200">
          <span className="material-symbols-outlined">library_books</span>
          <span className="text-label-md">Library</span>
        </Link>
        <Link href="#" className="flex items-center gap-md px-md py-sm rounded-lg text-secondary hover:bg-surface-container transition-colors duration-200">
          <span className="material-symbols-outlined">auto_awesome</span>
          <span className="text-label-md">Summary</span>
        </Link>
        <Link href="#" className="flex items-center gap-md px-md py-sm rounded-lg text-primary font-bold border-r-2 border-primary bg-surface-container-low transition-colors duration-200">
          <span className="material-symbols-outlined" style={{ fontVariationSettings: "'FILL' 1" }}>calculate</span>
          <span className="text-label-md">Intuition</span>
        </Link>
        <Link href="#" className="flex items-center gap-md px-md py-sm rounded-lg text-secondary hover:bg-surface-container transition-colors duration-200">
          <span className="material-symbols-outlined">account_tree</span>
          <span className="text-label-md">Citation Map</span>
        </Link>
        <Link href="#" className="flex items-center gap-md px-md py-sm rounded-lg text-secondary hover:bg-surface-container transition-colors duration-200">
          <span className="material-symbols-outlined">explore</span>
          <span className="text-label-md">Future Work</span>
        </Link>
      </div>

      <div className="mt-auto pt-lg border-t border-outline-variant">
        <button className="w-full bg-primary-container text-on-primary-container py-sm px-md rounded-lg text-label-md hover:opacity-90 transition-opacity">
          Upload Paper
        </button>
      </div>
    </nav>
  );
}
