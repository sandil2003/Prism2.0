import { expect, test } from "../fixtures/test";
import { PrismApiSeeder } from "../fixtures/ApiSeeder";
import { TestDataFactory } from "../fixtures/TestDataFactory";
import { BankPage } from "../pages/BankPage";

test.describe("Module 3: Personal Paper Bank & Zero System Involvement (US-2, US-5)", () => {
  test("TC-E2E-BANK-01: Zero System Involvement invariant on fresh account", async ({ page }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("bankzero");
    const session = await seeder.signupAndOnboard(creds, true);

    const pdf = TestDataFactory.createSyntheticPdf("2026 Computer Vision Survey");
    const { paperId } = await seeder.uploadPaperAndWait(session.accessToken, pdf, null);

    await seeder.injectBrowserSession(page, session);
    const bank = new BankPage(page);
    await bank.goto();

    await bank.openUnfiled();
    await bank.expectPaperCount(1);
    await expect(page.getByText(/No year subfolders yet|Computer Vision/)).toHaveCount(0);

    await seeder.deletePaper(session.accessToken, paperId);
  });

  test("TC-E2E-BANK-02, TC-E2E-BANK-03 & TC-E2E-BANK-06: Topic->Year isolation, validation & search", async ({
    page,
  }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("banktree");
    const session = await seeder.signupAndOnboard(creds, true);

    await seeder.injectBrowserSession(page, session);
    const bank = new BankPage(page);
    await bank.goto();

    // Create Topic -> Year 2026 & 2025
    await bank.createTopic("Computer Vision");
    await expect(page.getByText("Years in Computer Vision")).toBeVisible();
    await bank.createYear("2026");
    await expect(page.getByRole("button", { name: /^2026/ })).toBeVisible();
    await bank.createYear("2025");
    await expect(page.getByRole("button", { name: /^2025/ })).toBeVisible();

    // Duplicate topic & invalid year validation errors
    await bank.createTopic("computer vision");
    await bank.expectError(/already exists/i);
    await bank.createYear("abc");
    await bank.expectError(/4-digit year/i);

    // Seed Paper A in 2026 and Paper B in 2025 via API
    const apiBase = process.env.E2E_API_URL || "http://127.0.0.1:8010/api/v1";
    const treeResp = await fetch(`${apiBase}/bank/folders`, {
      headers: { Authorization: `Bearer ${session.accessToken}` },
    });
    const tree = (await treeResp.json()) as {
      topics: Array<{ years: Array<{ id: string; name: string }> }>;
    };
    const year2026 = tree.topics[0].years.find((y) => y.name === "2026")!;
    const year2025 = tree.topics[0].years.find((y) => y.name === "2025")!;

    const pA = await seeder.uploadPaperAndWait(
      session.accessToken,
      TestDataFactory.createSyntheticPdf("Alpha Vision Paper"),
      year2026.id
    );
    const pB = await seeder.uploadPaperAndWait(
      session.accessToken,
      TestDataFactory.createSyntheticPdf("Beta Legacy Paper"),
      year2025.id
    );

    await page.reload();
    await bank.selectTopic("Computer Vision");
    await bank.selectYear("2026");
    await bank.expectPaperCount(1);
    await bank.searchPapers("nonexistent-xyz");
    await bank.expectPaperCount(0);
    await bank.searchPapers("");
    await bank.expectPaperCount(1);

    await seeder.deletePaper(session.accessToken, pA.paperId);
    await seeder.deletePaper(session.accessToken, pB.paperId);
  });

  test("TC-E2E-BANK-05: Safe folder deletion (Cancel and Move to Unfiled)", async ({ page }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("bankdel");
    const session = await seeder.signupAndOnboard(creds, true);
    const { yearId } = await seeder.createTopicAndYear(session.accessToken, "NLP", "2026");
    const { paperId } = await seeder.uploadPaperAndWait(
      session.accessToken,
      TestDataFactory.createSyntheticPdf("Safe Delete Test Paper"),
      yearId
    );

    await seeder.injectBrowserSession(page, session);
    const bank = new BankPage(page);
    await bank.goto();

    await bank.selectYear("2026");
    await bank.expectPaperCount(1);

    // Trigger delete on Year 2026 pill's close button
    await page.locator("div").filter({ hasText: /^20261$/ }).getByRole("button").nth(1).click();
    await bank.safeDeleteModal.expectVisibleWithCounts(1);
    await bank.safeDeleteModal.cancel();

    // Trigger again and move to Unfiled
    await page.locator("div").filter({ hasText: /^20261$/ }).getByRole("button").nth(1).click();
    await bank.safeDeleteModal.moveToUnfiled();

    await bank.openUnfiled();
    await bank.expectPaperCount(1);

    await seeder.deletePaper(session.accessToken, paperId);
  });
});
