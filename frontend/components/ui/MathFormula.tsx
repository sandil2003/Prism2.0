"use client";

import { useMemo } from "react";
import katex from "katex";

interface MathFormulaProps {
  math: string;
  block?: boolean;
  className?: string;
}

/**
 * Synchronous KaTeX formula renderer using renderToString + useMemo so equations
 * appear on first paint without blank-flash layout shift.
 */
export default function MathFormula({ math, block = false, className = "" }: MathFormulaProps) {
  const renderedHtml = useMemo(() => {
    try {
      return katex.renderToString(math, {
        displayMode: block,
        throwOnError: false,
        strict: "ignore",
      });
    } catch {
      return null;
    }
  }, [math, block]);

  if (renderedHtml === null) {
    return <span className={className}>{math}</span>;
  }

  return (
    <span
      className={className}
      dangerouslySetInnerHTML={{ __html: renderedHtml }}
    />
  );
}