import { expect, test } from "../fixtures/test";
import { PrismApiSeeder } from "../fixtures/ApiSeeder";
import { TestDataFactory } from "../fixtures/TestDataFactory";
import { ReaderPage } from "../pages/ReaderPage";

test.describe("Module 5: Structured Paper Notes & Optimistic Concurrency (US-6)", () => {
  test("TC-E2E-NOTE-01, TC-E2E-NOTE-03 & TC-E2E-NOTE-04: 7-section template, KaTeX preview, auto-save, and two-tab 409 conflict", async ({
    browser,
    page,
  }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("notes");
    const session = await seeder.signupAndOnboard(creds, true);
    const pdf = TestDataFactory.createSyntheticPdf("Notes Concurrency Paper");
    const { paperId } = await seeder.uploadPaperAndWait(session.accessToken, pdf, null);

    // Tab 1: Create default 7-section note, write Markdown+KaTeX, verify auto-save & preview
    await seeder.injectBrowserSession(page, session);
    const tab1 = new ReaderPage(page, paperId);
    await tab1.goto();
    await tab1.openNotesDrawer();

    await expect(page.getByTestId("note-template-select")).toContainText("Standard Academic Summary");
    await tab1.notesDrawer.createDefaultNote();
    await tab1.notesDrawer.editFirstField("Tab 1 equation $E = mc^2$");
    await tab1.notesDrawer.waitForSaved();

    await tab1.notesDrawer.toggleKatexPreview();
    expect(await page.getByTestId("notes-drawer").locator(".katex").count()).toBeGreaterThanOrEqual(1);
    await tab1.notesDrawer.toggleKatexPreview();

    // Tab 2 (second context page sharing same user session) loads stale revision
    const page2 = await page.context().newPage();
    await page2.goto(`/papers/${paperId}/summary`);
    const tab2 = new ReaderPage(page2, paperId);
    await tab2.openNotesDrawer();

    // Tab 1 saves a new revision first
    await tab1.notesDrawer.editFirstField("Tab 1 newer edit v3");
    await tab1.notesDrawer.waitForSaved();

    // Tab 2 edits using its stale revision -> triggers 409 Conflict badge
    await tab2.notesDrawer.editFirstField("Tab 2 stale conflicting edit");
    await tab2.notesDrawer.expectConflict();

    await page2.close();
    await seeder.deletePaper(session.accessToken, paperId);
  });
});
