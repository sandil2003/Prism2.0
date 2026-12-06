import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export abstract class BasePage {
  protected readonly page: Page;

  protected constructor(page: Page) {
    this.page = page;
  }

  public abstract goto(): Promise<void>;

  public async collectAccessibilityViolations(contextName: string): Promise<Array<{ page: string; id: string; impact: string; nodes: number }>> {
    const results = await new AxeBuilder({ page: this.page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();

    return results.violations
      .filter((v) => v.impact === "critical" || v.impact === "serious")
      .map((v) => ({
        page: contextName,
        id: v.id,
        impact: String(v.impact),
        nodes: v.nodes.length,
      }));
  }

  public async auditAccessibility(contextName: string): Promise<void> {
    const seriousOrCritical = await this.collectAccessibilityViolations(contextName);
    expect(
      seriousOrCritical,
      `${contextName} WCAG 2.1 AA violations:\n${JSON.stringify(seriousOrCritical, null, 2)}`
    ).toEqual([]);
  }

  public async assertNoHorizontalOverflow(viewportLabel: string): Promise<void> {
    const hasOverflow = await this.page.evaluate(() => {
      return document.documentElement.scrollWidth > window.innerWidth + 1;
    });
    expect(hasOverflow, `Horizontal overflow detected on ${viewportLabel}`).toBe(false);
  }
}
