import { expect, type Page } from "@playwright/test";
import { BasePage } from "./BasePage";

export class SafeDeleteModalComponent {
  public constructor(private readonly page: Page) {}

  public async expectVisibleWithCounts(papersCount: number): Promise<void> {
    const modal = this.page.getByTestId("safe-delete-modal");
    await expect(modal).toBeVisible();
    await expect(modal).toContainText(String(papersCount));
  }

  public async cancel(): Promise<void> {
    await this.page.getByTestId("safe-delete-cancel").click();
    await expect(this.page.getByTestId("safe-delete-modal")).toBeHidden();
  }

  public async moveToUnfiled(): Promise<void> {
    await this.page.getByTestId("safe-delete-move-unfiled").click();
    await expect(this.page.getByTestId("safe-delete-modal")).toBeHidden();
  }

  public async deletePermanently(): Promise<void> {
    await this.page.getByTestId("safe-delete-permanent").click();
    await expect(this.page.getByTestId("safe-delete-modal")).toBeHidden();
  }
}

export class BankPage extends BasePage {
  public readonly safeDeleteModal: SafeDeleteModalComponent;

  public constructor(page: Page) {
    super(page);
    this.safeDeleteModal = new SafeDeleteModalComponent(page);
  }

  public async goto(): Promise<void> {
    await this.page.goto("/bank");
  }

  public async createTopic(name: string): Promise<void> {
    await this.page.getByTestId("bank-topic-input").fill(name);
    await this.page.getByTestId("bank-topic-submit").click();
  }

  public async createYear(year: string): Promise<void> {
    await this.page.getByTestId("bank-year-input").fill(year);
    await this.page.getByTestId("bank-year-submit").click();
  }

  public async selectTopic(name: string): Promise<void> {
    await this.page.getByRole("button", { name: new RegExp(name) }).first().click();
  }

  public async selectYear(year: string): Promise<void> {
    await this.page.getByRole("button", { name: new RegExp(`^${year}`) }).click();
  }

  public async openUnfiled(): Promise<void> {
    await this.page.getByTestId("bank-unfiled-btn").click();
  }

  public async searchPapers(query: string): Promise<void> {
    await this.page.getByTestId("bank-search-input").fill(query);
  }

  public async expectPaperCount(count: number): Promise<void> {
    await expect(this.page.getByTestId("bank-paper-row")).toHaveCount(count);
  }

  public async expectError(fragment: RegExp | string): Promise<void> {
    await expect(this.page.getByTestId("bank-error")).toContainText(fragment);
  }
}
