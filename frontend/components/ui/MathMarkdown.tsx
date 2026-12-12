"use client";

import React from "react";
import MathFormula from "./MathFormula";

interface MathMarkdownProps {
  content: string;
  className?: string;
}

const INLINE_TOKEN_RE =
  /(\$\$[^$]+\$\$|\$[^$\n]+\$|\*\*[^*\n]+\*\*|`[^`\n]+`|\*(?!\s)[^*\n]+?(?<!\s)\*|(?:^|(?<=[\s(\[{"']))_(?!\s)[^_\n]+?(?<!\s)_(?=$|[\s.,;:!?)\]}"']))/g;

/**
 * Lightweight Markdown + KaTeX ($...$ / $$...$$) renderer
 * tuned for comfortable editorial reading and structured academic notes.
 */
export default function MathMarkdown({ content, className = "" }: MathMarkdownProps) {
  if (!content) return null;

  const renderInline = (text: string, keyPrefix: string): React.ReactNode[] => {
    const tokens = text.split(INLINE_TOKEN_RE);
    return tokens.map((tok, i) => {
      const k = `${keyPrefix}-${i}`;
      if (tok.startsWith("$$") && tok.endsWith("$$")) {
        return <MathFormula key={k} math={tok.slice(2, -2)} block className="my-3 block" />;
      }
      if (tok.startsWith("$") && tok.endsWith("$")) {
        return <MathFormula key={k} math={tok.slice(1, -1)} />;
      }
      if (tok.startsWith("**") && tok.endsWith("**")) {
        return (
          <strong key={k} className="font-semibold text-[#161B26]">
            {tok.slice(2, -2)}
          </strong>
        );
      }
      if (tok.startsWith("`") && tok.endsWith("`")) {
        return (
          <code
            key={k}
            className="px-2 py-0.5 rounded-lg bg-[#FAF9F6] border border-[#E8E6DF] font-mono text-[13px] text-[#161B26]"
          >
            {tok.slice(1, -1)}
          </code>
        );
      }
      if (
        ((tok.startsWith("*") && tok.endsWith("*")) || (tok.startsWith("_") && tok.endsWith("_"))) &&
        tok.length > 2
      ) {
        return (
          <em key={k} className="italic">
            {tok.slice(1, -1)}
          </em>
        );
      }
      return <React.Fragment key={k}>{tok}</React.Fragment>;
    });
  };

  const blocks = content.split(/\n{2,}/);

  return (
    <div className={`space-y-4 text-[15.5px] text-[#353D4F] leading-[1.75] ${className}`}>
      {blocks.map((block, bIdx) => {
        const trimmed = block.trim();
        if (!trimmed) return null;

        if (trimmed.startsWith("$$") && trimmed.endsWith("$$")) {
          return (
            <div key={bIdx} className="py-3 overflow-x-auto">
              <MathFormula math={trimmed.slice(2, -2)} block />
            </div>
          );
        }

        if (trimmed.startsWith("### ")) {
          return (
            <h5 key={bIdx} className="font-editorial text-base font-semibold text-[#161B26] pt-1.5">
              {renderInline(trimmed.slice(4), `${bIdx}-h3`)}
            </h5>
          );
        }
        if (trimmed.startsWith("## ")) {
          return (
            <h4 key={bIdx} className="font-editorial text-lg font-semibold text-[#161B26] pt-2">
              {renderInline(trimmed.slice(3), `${bIdx}-h2`)}
            </h4>
          );
        }
        if (trimmed.startsWith("# ")) {
          return (
            <h3 key={bIdx} className="font-editorial text-xl font-semibold text-[#161B26] pt-2">
              {renderInline(trimmed.slice(2), `${bIdx}-h1`)}
            </h3>
          );
        }

        const lines = trimmed.split("\n");
        const isBullet = (line: string) => line.trim().startsWith("- ") || line.trim().startsWith("* ");
        const isOrdered = (line: string) => /^\d+\.\s+/.test(line.trim());

        if (lines.every(isBullet)) {
          return (
            <ul key={bIdx} className="list-disc pl-6 space-y-2">
              {lines.map((l, lIdx) => (
                <li key={lIdx}>{renderInline(l.trim().slice(2), `${bIdx}-${lIdx}`)}</li>
              ))}
            </ul>
          );
        }

        if (lines.every(isOrdered)) {
          return (
            <ol key={bIdx} className="list-decimal pl-6 space-y-2">
              {lines.map((l, lIdx) => (
                <li key={lIdx}>
                  {renderInline(l.trim().replace(/^\d+\.\s+/, ""), `${bIdx}-${lIdx}`)}
                </li>
              ))}
            </ol>
          );
        }

        const runs: Array<{ kind: "ul" | "ol" | "p"; items: string[] }> = [];
        for (const line of lines) {
          const kind: "ul" | "ol" | "p" = isBullet(line) ? "ul" : isOrdered(line) ? "ol" : "p";
          const last = runs[runs.length - 1];
          if (last && last.kind === kind) {
            last.items.push(line);
          } else {
            runs.push({ kind, items: [line] });
          }
        }

        if (runs.length === 1 && runs[0].kind === "p") {
          return <p key={bIdx}>{renderInline(trimmed, `${bIdx}-p`)}</p>;
        }

        return (
          <div key={bIdx} className="space-y-3">
            {runs.map((run, rIdx) => {
              if (run.kind === "ul") {
                return (
                  <ul key={`${bIdx}-${rIdx}`} className="list-disc pl-6 space-y-2">
                    {run.items.map((l, lIdx) => (
                      <li key={lIdx}>
                        {renderInline(l.trim().slice(2), `${bIdx}-${rIdx}-${lIdx}`)}
                      </li>
                    ))}
                  </ul>
                );
              }
              if (run.kind === "ol") {
                return (
                  <ol key={`${bIdx}-${rIdx}`} className="list-decimal pl-6 space-y-2">
                    {run.items.map((l, lIdx) => (
                      <li key={lIdx}>
                        {renderInline(l.trim().replace(/^\d+\.\s+/, ""), `${bIdx}-${rIdx}-${lIdx}`)}
                      </li>
                    ))}
                  </ol>
                );
              }
              return (
                <p key={`${bIdx}-${rIdx}`}>
                  {renderInline(run.items.join("\n"), `${bIdx}-${rIdx}-p`)}
                </p>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}
