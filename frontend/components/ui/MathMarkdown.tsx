"use client";

import React from "react";
import MathFormula from "./MathFormula";

interface MathMarkdownProps {
  content: string;
  className?: string;
}

/**
 * Lightweight, dependency-free Markdown + KaTeX ($...$ / $$...$$) renderer
 * for comprehension narratives and structured academic paper notes.
 */
export default function MathMarkdown({ content, className = "" }: MathMarkdownProps) {
  if (!content) return null;

  const renderInline = (text: string, keyPrefix: string): React.ReactNode[] => {
    const tokens = text.split(/(\$\$[^$]+\$\$|\$[^$\n]+\$|\*\*[^*]+\*\*|`[^`]+`)/g);
    return tokens.map((tok, i) => {
      const k = `${keyPrefix}-${i}`;
      if (tok.startsWith("$$") && tok.endsWith("$$")) {
        return <MathFormula key={k} math={tok.slice(2, -2)} block className="my-2 block" />;
      }
      if (tok.startsWith("$") && tok.endsWith("$")) {
        return <MathFormula key={k} math={tok.slice(1, -1)} />;
      }
      if (tok.startsWith("**") && tok.endsWith("**")) {
        return <strong key={k} className="font-semibold text-[#171717]">{tok.slice(2, -2)}</strong>;
      }
      if (tok.startsWith("`") && tok.endsWith("`")) {
        return (
          <code key={k} className="px-1.5 py-0.5 rounded bg-[#F7F8FA] border border-[#E5E7EB] font-mono text-[12px]">
            {tok.slice(1, -1)}
          </code>
        );
      }
      return <React.Fragment key={k}>{tok}</React.Fragment>;
    });
  };

  const blocks = content.split(/\n{2,}/);

  return (
    <div className={`space-y-3 text-sm text-[#646873] leading-relaxed ${className}`}>
      {blocks.map((block, bIdx) => {
        const trimmed = block.trim();
        if (!trimmed) return null;

        if (trimmed.startsWith("$$") && trimmed.endsWith("$$")) {
          return (
            <div key={bIdx} className="py-2 overflow-x-auto">
              <MathFormula math={trimmed.slice(2, -2)} block />
            </div>
          );
        }

        const lines = trimmed.split("\n");
        if (lines.every((l) => l.trim().startsWith("- ") || l.trim().startsWith("* "))) {
          return (
            <ul key={bIdx} className="list-disc pl-5 space-y-1">
              {lines.map((l, lIdx) => (
                <li key={lIdx}>{renderInline(l.trim().slice(2), `${bIdx}-${lIdx}`)}</li>
              ))}
            </ul>
          );
        }

        if (trimmed.startsWith("## ")) {
          return (
            <h4 key={bIdx} className="text-sm font-bold text-[#171717] pt-1">
              {renderInline(trimmed.slice(3), `${bIdx}-h2`)}
            </h4>
          );
        }
        if (trimmed.startsWith("# ")) {
          return (
            <h3 key={bIdx} className="text-base font-bold text-[#171717]">
              {renderInline(trimmed.slice(2), `${bIdx}-h1`)}
            </h3>
          );
        }

        return <p key={bIdx}>{renderInline(trimmed, `${bIdx}-p`)}</p>;
      })}
    </div>
  );
}
