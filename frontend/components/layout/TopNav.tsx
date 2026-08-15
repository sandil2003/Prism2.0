export default function TopNav() {
  return (
    <header className="hidden md:flex justify-between items-center h-16 px-gutter ml-64 bg-surface-container-lowest border-b border-outline-variant w-[calc(100%-16rem)] fixed z-10 top-0">
      <div className="flex items-center gap-md w-1/3">
        <div className="relative w-full max-w-md">
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-secondary">search</span>
          <input 
            className="w-full pl-10 pr-4 py-2 bg-surface border border-outline-variant rounded-full text-body-md focus:outline-none focus:border-primary transition-colors" 
            placeholder="Search knowledge base..." 
            type="text" 
          />
        </div>
      </div>
      
      <div className="flex items-center gap-md">
        <button className="text-secondary hover:text-primary transition-colors p-2 rounded-full hover:bg-surface-container">
          <span className="material-symbols-outlined">notifications</span>
        </button>
        <button className="text-secondary hover:text-primary transition-colors p-2 rounded-full hover:bg-surface-container">
          <span className="material-symbols-outlined">settings</span>
        </button>
        <div className="h-8 w-8 rounded-full bg-secondary-container border border-outline-variant overflow-hidden cursor-pointer">
          <img 
            alt="Researcher Avatar" 
            className="w-full h-full object-cover" 
            src="https://lh3.googleusercontent.com/aida-public/AB6AXuC5SEKDtgxvmqS3Rr3Gv0GEF95WJ1Sip0ns1KywCAewjlEN2HbLXwCZP_InZccY2-bfS--tV9tBYVrQaFmbCjEyNvw7YCccOWOZ1d5pzMTvccG-8WDEQlxk3-07QfXI-EzGR0c1nMz3_Xw2Q5Qxqein_ns6ujgm8sSTGMOC-qkY_R0AT6KWAG2wjo4wzZpYdswwfB1d18wON3Ss8qFw8L-qjnT3MrTFZNvTnqNwDXOWfI7bXekLoqLm" 
          />
        </div>
      </div>
    </header>
  );
}
