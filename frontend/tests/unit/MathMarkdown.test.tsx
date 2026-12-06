import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import MathMarkdown from "@/components/ui/MathMarkdown";

describe("MathMarkdown", () => {
  it("renders inline and block KaTeX formulas without .katex-error", () => {
    const { container } = render(
      <MathMarkdown content={"Inline $E=mc^2$ and block:\n\n$$\\text{Attention}(Q, K, V)$$\n\n- Point **one**"} />
    );

    expect(screen.getByText("one")).toBeInTheDocument();
    const katexNodes = container.querySelectorAll(".katex");
    expect(katexNodes.length).toBeGreaterThanOrEqual(2);
    expect(container.querySelectorAll(".katex-error").length).toBe(0);
  });

  it("renders null cleanly for empty content", () => {
    const { container } = render(<MathMarkdown content="" />);
    expect(container.firstChild).toBeNull();
  });
});
