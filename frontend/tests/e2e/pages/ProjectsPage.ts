import { expect, type Page } from "@playwright/test";
import { BasePage } from "./BasePage";

export class LinkPaperModalComponent {
  public constructor(private readonly page: Page) {}

  public async linkPaperByTitle(title: string): Promise<void> {
    const modal = this.page.getByTestId("link-paper-modal");
    await expect(modal).toBeVisible();
    const row = modal.locator("div").filter({ hasText: title }).first();
    await row.getByRole("button", { name: "+ Link" }).click();
  }

  public async close(): Promise<void> {
    await this.page.getByTestId("link-paper-close-btn").click();
  }
}

export class ProjectsPage extends BasePage {
  public readonly linkModal: LinkPaperModalComponent;

  public constructor(page: Page) {
    super(page);
    this.linkModal = new LinkPaperModalComponent(page);
  }

  public async goto(): Promise<void> {
    await this.page.goto("/projects");
  }

  public async createProject(title: string): Promise<void> {
    await this.page.getByTestId("project-title-input").fill(title);
    await this.page.getByTestId("project-create-btn").click();
  }

  public async openLinkPaperModal(): Promise<void> {
    await this.page.getByTestId("open-link-paper-btn").click();
  }

  public async exportBibtex(): Promise<string> {
    const downloadPromise = this.page.waitForEvent("download");
    await this.page.getByTestId("export-bibtex-btn").click();
    const download = await downloadPromise;
    return download.suggestedFilename();
  }

  public async exportRis(): Promise<string> {
    const downloadPromise = this.page.waitForEvent("download");
    await this.page.getByTestId("export-ris-btn").click();
    const download = await downloadPromise;
    return download.suggestedFilename();
  }
}
