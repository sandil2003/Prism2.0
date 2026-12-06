import { expect, test } from "../fixtures/test";
import { PrismApiSeeder } from "../fixtures/ApiSeeder";
import { TestDataFactory } from "../fixtures/TestDataFactory";
import { LoginPage, OnboardingPage } from "../pages/AuthPages";
import { BankPage } from "../pages/BankPage";
import { ProjectsPage } from "../pages/ProjectsPage";
import { ReaderPage } from "../pages/ReaderPage";

test.describe("Cross-Cutting: Accessibility (WCAG 2.1 AA) & Responsive Layout", () => {
  test("TC-E2E-A11Y-01: Core pages pass axe-core WCAG 2.1 AA without critical/serious violations", async ({
    page,
  }) => {
    const findings: Array<{ page: string; id: string; impact: string; nodes: number }> = [];

    const login = new LoginPage(page);
    await login.goto();
    findings.push(...(await login.collectAccessibilityViolations("/login")));

    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("a11y");
    const session = await seeder.signupAndOnboard(creds, false);
    await seeder.injectBrowserSession(page, session);

    const onboarding = new OnboardingPage(page);
    await onboarding.goto();
    findings.push(...(await onboarding.collectAccessibilityViolations("/onboarding")));
    await onboarding.skipWithDefaults();

    const bank = new BankPage(page);
    await bank.goto();
    findings.push(...(await bank.collectAccessibilityViolations("/bank")));

    const projects = new ProjectsPage(page);
    await projects.goto();
    findings.push(...(await projects.collectAccessibilityViolations("/projects")));

    const { paperId } = await seeder.uploadPaperAndWait(
      session.accessToken,
      TestDataFactory.createSyntheticPdf("Accessibility Reader Paper")
    );
    const reader = new ReaderPage(page, paperId);
    await reader.goto();
    await reader.assertStrictlyFourToFiveSections();
    findings.push(...(await reader.collectAccessibilityViolations("/papers/[id]/summary")));

    await seeder.deletePaper(session.accessToken, paperId);
    expect(findings, `WCAG 2.1 AA Critical/Serious Findings:\n${JSON.stringify(findings, null, 2)}`).toEqual([]);
  });

  test("TC-E2E-RESP-01: Zero horizontal overflow across 1440px, 1024px, and 768px viewports", async ({
    page,
  }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("resp");
    const session = await seeder.signupAndOnboard(creds, true);
    const { paperId } = await seeder.uploadPaperAndWait(
      session.accessToken,
      TestDataFactory.createSyntheticPdf("Responsive Reader Paper")
    );
    await seeder.injectBrowserSession(page, session);

    const viewports = [
      { width: 1440, height: 900, label: "desktop-1440" },
      { width: 1024, height: 768, label: "desktop-1024" },
      { width: 768, height: 1024, label: "tablet-768" },
    ];

    const bank = new BankPage(page);
    const reader = new ReaderPage(page, paperId);

    for (const vp of viewports) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await bank.goto();
      await bank.assertNoHorizontalOverflow(`/bank @ ${vp.label}`);
      await reader.goto();
      await reader.assertNoHorizontalOverflow(`/summary @ ${vp.label}`);
    }

    await seeder.deletePaper(session.accessToken, paperId);
  });
});
