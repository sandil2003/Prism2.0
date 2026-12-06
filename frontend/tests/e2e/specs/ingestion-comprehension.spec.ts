import { expect, test } from "../fixtures/test";
import { PrismApiSeeder } from "../fixtures/ApiSeeder";
import { TestDataFactory } from "../fixtures/TestDataFactory";
import { ReaderPage } from "../pages/ReaderPage";

test.describe("Module 2: Paper Ingestion & Flagship 4-5 Section Comprehension (US-1)", () => {
  test("TC-E2E-ING-01, TC-E2E-ING-03, TC-E2E-COMP-01 & TC-E2E-COMP-04: Upload, Deduplication, 4-5 Sections, and Exports", async ({
    page,
  }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("comp");
    const session = await seeder.signupAndOnboard(creds, true);
    const { yearId } = await seeder.createTopicAndYear(session.accessToken, "Systems", "2026");

    await seeder.injectBrowserSession(page, session);
    await page.goto("/bank");

    const reader = new ReaderPage(page);
    const pdf = TestDataFactory.createSyntheticPdf("Distributed Consensus Analysis");

    // 1. Upload via UI modal into Systems / 2026
    await reader.uploadModal.openFromSidebar();
    await reader.uploadModal.uploadPdf(pdf, yearId);

    // 2. Navigates to /summary -> redirects to /papers/[id]/summary and renders 4-5 sections
    await expect(page).toHaveURL(/\/summary/, { timeout: 25_000 });
    await reader.assertStrictlyFourToFiveSections();

    // Verify 0 KaTeX errors
    expect(await page.locator(".katex-error").count()).toBe(0);

    // 3. Export .md & .pdf
    const mdFilename = await reader.exportMarkdown();
    expect(mdFilename).toMatch(/\.md$/);

    const pdfFilename = await reader.exportPdf();
    expect(pdfFilename).toMatch(/\.pdf$/);

    // 4. Secondary tabs render cleanly (Math Intuition, Citation Map, Future Work)
    const paperUrl = page.url();
    const paperIdMatch = paperUrl.match(/\/papers\/([^/]+)/);
    const paperId = paperIdMatch?.[1];
    if (paperId) {
      await page.goto(`/papers/${paperId}/intuition`);
      await expect(page.locator("main")).toBeVisible();
      await page.goto(`/papers/${paperId}/citations`);
      await expect(page.locator("main")).toBeVisible();
      await page.goto(`/papers/${paperId}/future`);
      await expect(page.locator("main")).toBeVisible();
    }

    // 5. Duplicate upload triggers 409 conflict banner
    await reader.uploadModal.openFromSidebar();
    await reader.uploadModal.uploadPdf(pdf, yearId);
    await reader.uploadModal.expectDuplicateConflict();

    if (paperId) {
      await seeder.deletePaper(session.accessToken, paperId);
    }
  });
});
