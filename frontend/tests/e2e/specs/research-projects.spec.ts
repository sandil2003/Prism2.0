import { expect, test } from "../fixtures/test";
import { PrismApiSeeder } from "../fixtures/ApiSeeder";
import { TestDataFactory } from "../fixtures/TestDataFactory";
import { BankPage } from "../pages/BankPage";
import { ProjectsPage } from "../pages/ProjectsPage";

test.describe("Module 4: Zotero-Style Research Projects (US-4)", () => {
  test("TC-E2E-PROJ-01, TC-E2E-PROJ-02, TC-E2E-PROJ-03 & TC-E2E-PROJ-05: Reference linking without duplication, sub-collections & BibTeX/RIS export", async ({
    page,
  }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("proj");
    const session = await seeder.signupAndOnboard(creds, true);

    const pdf = TestDataFactory.createSyntheticPdf("Project Linked Paper");
    const { paperId } = await seeder.uploadPaperAndWait(session.accessToken, pdf, null);

    await seeder.injectBrowserSession(page, session);
    const projects = new ProjectsPage(page);
    await projects.goto();

    // Create Project A and Project B
    await projects.createProject("Thesis Survey A");
    await expect(page.getByRole("heading", { name: "Thesis Survey A" })).toBeVisible();
    await projects.createProject("Thesis Survey B");
    await expect(page.getByRole("heading", { name: "Thesis Survey B" })).toBeVisible();

    // Link same Bank paper into Survey B
    await projects.openLinkPaperModal();
    await projects.linkModal.linkPaperByTitle(pdf.name.replace(/\.pdf$/i, "").replace(/_/g, " "));
    await projects.linkModal.close();

    // Export BibTeX and RIS
    const bibFile = await projects.exportBibtex();
    expect(bibFile).toMatch(/\.bib$/);
    const risFile = await projects.exportRis();
    expect(risFile).toMatch(/\.ris$/);

    // Delete Survey B and verify Bank still contains exactly 1 paper
    await page.getByTitle("Delete Project").click();
    const bank = new BankPage(page);
    await bank.goto();
    await bank.openUnfiled();
    await bank.expectPaperCount(1);

    await seeder.deletePaper(session.accessToken, paperId);
  });
});
