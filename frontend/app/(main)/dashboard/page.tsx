import Link from "next/link";

export default function Dashboard() {
  return (
    <div className="max-w-container-max mx-auto px-gutter py-xl">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-xl mb-xxl">
        <div>
          <h1 className="text-display text-primary mb-sm">Insights Hub</h1>
          <p className="text-body-lg text-secondary mb-xl">
            Your active research ecosystem. Synthesizing cognitive threads into structured knowledge.
          </p>

          <div className="grid grid-cols-2 gap-md mb-md">
            <div className="p-md bg-surface-container-lowest border border-outline-variant rounded-xl flex flex-col justify-center">
              <p className="text-label-sm text-secondary uppercase tracking-widest mb-xs">Papers Analyzed</p>
              <div className="flex items-baseline gap-sm">
                <span className="text-headline-lg text-primary">1,204</span>
                <span className="text-sm text-secondary flex items-center"><span className="material-symbols-outlined text-sm">arrow_upward</span> 12%</span>
              </div>
            </div>
            <div className="p-md bg-surface-container-lowest border border-outline-variant rounded-xl flex flex-col justify-center">
              <p className="text-label-sm text-secondary uppercase tracking-widest mb-xs">Insights Gen</p>
              <div className="flex items-baseline gap-sm">
                <span className="text-headline-lg text-primary">8,432</span>
              </div>
            </div>
          </div>

          <div className="p-md bg-surface-container-lowest border border-outline-variant rounded-xl flex justify-between items-center relative overflow-hidden">
             <div>
                <p className="text-label-sm text-secondary uppercase tracking-widest mb-xs">Research Hours Saved</p>
                <div className="flex items-baseline gap-sm">
                  <span className="text-headline-lg text-primary">340.5</span>
                  <span className="text-body-md text-secondary">hrs</span>
                </div>
             </div>
             <span className="material-symbols-outlined text-8xl text-surface-variant absolute -right-4 opacity-50">schedule</span>
          </div>
        </div>

        <div className="bg-surface-container-lowest border border-outline-variant rounded-xl p-md flex items-center justify-center relative min-h-[300px]">
          <div className="absolute top-md right-md flex items-center gap-xs text-xs text-secondary bg-surface px-2 py-1 rounded-full border border-outline-variant">
            <span className="w-2 h-2 rounded-full bg-primary-container"></span> Processing
          </div>
          <div className="w-64 h-64 border border-outline-variant rounded-xl flex items-center justify-center p-md">
            <div className="w-48 h-48 border border-outline-variant rounded-xl flex items-center justify-center">
               <div className="w-32 h-32 bg-surface rounded-xl shadow-sm border border-outline-variant flex flex-col items-center justify-center p-sm text-center">
                 <div className="text-primary text-xl font-bold font-display">PRISM</div>
                 <div className="text-[8px] text-secondary">MULTIAGENT AI SYSTEM</div>
               </div>
            </div>
          </div>
        </div>
      </div>

      <div className="pt-xl border-t border-outline-variant">
        <div className="flex justify-between items-baseline mb-lg">
          <div>
            <h2 className="text-headline-md text-primary mb-xs">Recent Explorations</h2>
            <p className="text-body-md text-secondary">Curated insights from your active workspace.</p>
          </div>
          <Link href="#" className="text-label-md text-primary flex items-center gap-xs hover:underline">
            View Archive <span className="material-symbols-outlined text-sm">arrow_forward</span>
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-lg">
          {[
            { id: '1', title: 'Cognitive Load in Abstract Spatial Navigation', category: 'NEUROSCIENCE', time: '2h ago', img: 'abstract', tag: 'fMRI' },
            { id: '2', title: 'Emergent Architectures in Multi-Agent Topologies', category: 'SYSTEMS THEORY', time: '5h ago', img: 'nodes', tag: 'LLMs' },
            { id: '3', title: 'Semantic Drift in High-Dimensional Vector Spaces', category: 'LINGUISTICS', time: '1d ago', img: 'waves', tag: 'Vectors' },
          ].map((paper) => (
             <Link href={`/papers/${paper.id}`} key={paper.id} className="block group">
              <div className="bg-surface-container-lowest border border-outline-variant rounded-xl overflow-hidden hover:border-primary-container transition-colors h-full flex flex-col">
                <div className="h-48 bg-surface-variant relative flex items-center justify-center text-secondary">
                   <div className="absolute top-md left-md bg-surface px-sm py-1 rounded text-[10px] font-bold tracking-widest uppercase border border-outline-variant">{paper.category}</div>
                   {paper.img === 'abstract' && <span className="material-symbols-outlined text-6xl opacity-20">category</span>}
                   {paper.img === 'nodes' && <span className="material-symbols-outlined text-6xl opacity-20">hub</span>}
                   {paper.img === 'waves' && <span className="material-symbols-outlined text-6xl opacity-20">waves</span>}
                </div>
                <div className="p-md flex-grow flex flex-col">
                  <h3 className="text-headline-lg-mobile text-primary mb-sm group-hover:text-primary-container transition-colors line-clamp-2">{paper.title}</h3>
                  <p className="text-body-md text-on-surface-variant mb-lg line-clamp-3 flex-grow">
                    An analysis of prefrontal cortex activation patterns when subjects navigate non-euclidean virtual...
                  </p>
                  <div className="flex justify-between items-center mt-auto">
                    <div className="flex gap-xs">
                       <span className="px-2 py-1 bg-surface-container rounded text-xs text-secondary border border-outline-variant">{paper.tag}</span>
                    </div>
                    <span className="text-xs text-secondary font-code">{paper.time}</span>
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
