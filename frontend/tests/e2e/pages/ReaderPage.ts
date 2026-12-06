import { expect, type Page } from "@playwright/test";
import type { PdfUploadFixture } from "../fixtures/TestDataFactory";
import { BasePage } from "./BasePage";

export class UploadModalComponent {
  public constructor(private readonly page: Page) {}

  public async openFromSidebar(): Promise<void> {
    await this.page.getByTestId("sidebar-upload-btn").click();
    await expect(this.page.getByTestId("upload-modal")).toBeVisible();
  }

  public async uploadPdf(pdf: PdfUploadFixture, folderId?: string): Promise<void> {
    await this.page.getByTestId("upload-file-input").setInputFiles({
      name: pdf.name,
      mimeType: pdf.mimeType,
      buffer: pdf.buffer,
    });
    if (folderId) {
      await this.page.getByTestId("upload-folder-select").selectOption(folderId);
    }
    await this.page.getByTestId("upload-submit").click();
  }

  public async expectDuplicateConflict(): Promise<void> {
    await expect(this.page.getByTestId("upload-duplicate-banner")).toBeVisible();
  }
}

export class NotesDrawerComponent {
  public constructor(private readonly page: Page) {}

  public async expectOpen(): Promise<void> {
    await expect(this.page.getByTestId("notes-drawer")).toBeVisible();
  }

  public async createDefaultNote(): Promise<void> {
    await this.page.getByTestId("create-note-btn").click();
    await expect(this.page.getByTestId("note-save-state")).toContainText(/Saved/);
  }

  public async editFirstField(value: string): Promise<void> {
    const field = this.page
      .getByTestId("notes-drawer")
      .locator("textarea")
      .first();
    await field.fill(value);
  }

  public async waitForSaved(): Promise<void> {
    await expect(this.page.getByTestId("note-save-state")).toContainText(/Saved/, {
      timeout: 10_000,
    });
  }

  public async expectConflict(): Promise<void> {
    await expect(this.page.getByTestId("note-save-state")).toContainText("Conflict", {
      timeout: 10_000,
    });
  }

  public async toggleKatexPreview(): Promise<void> {
    await this.page.getByTestId("note-preview-toggle").click();
  }
}

export class ReaderPage extends BasePage {
  public readonly uploadModal: UploadModalComponent;
  public readonly notesDrawer: NotesDrawerComponent;
  private readonly paperId?: string;

  public constructor(page: Page, paperId?: string) {
    super(page);
    this.paperId = paperId;
    this.uploadModal = new UploadModalComponent(page);
    this.notesDrawer = new NotesDrawerComponent(page);
  }

  public async goto(): Promise<void> {
    if (this.paperId) {
      await this.page.goto(`/papers/${this.paperId}/summary`);
    } else {
      await this.page.goto("/summary");
    }
  }

  public async assertStrictlyFourToFiveSections(): Promise<number> {
    const sections = this.page.getByTestId("comprehension-section-card");
    await expect(sections.first()).toBeVisible({ timeout: 20_000 });
    const count = await sections.count();
    expect(count).toBeGreaterThanOrEqual(4);
    expect(count).toBeLessThanOrEqual(5);
    return count;
  }

  public async openNotesDrawer(): Promise<void> {
    await this.page.getByTestId("open-notes-btn").click();
    await this.notesDrawer.expectOpen();
  }

  public async exportMarkdown(): Promise<string> {
    const dl = this.page.waitForEvent("download");
    await this.page.getByTestId("export-md-btn").click();
    return (await dl).suggestedFilename();
  }

  public async exportPdf(): Promise<string> {
    const dl = this.page.waitForEvent("download");
    await this.page.getByTestId("export-pdf-btn").click();
    return (await dl).suggestedFilename();
  }
}

export class SettingsPage extends BasePage {
  public constructor(page: Page) {
    super(page);
  }

  public async goto(): Promise<void> {
    await this.page.goto("/settings");
  }

  public async updateAcademicLevel(level: string): Promise<void> {
    await this.page.getByTestId("settings-academic-level").selectOption(level);
    const savePromise = this.page.waitForResponse(
      (res) => res.url().includes("/profile/background") && res.request().method() === "PUT"
    );
    await this.page.getByTestId("settings-save-profile-btn").click();
    const res = await savePromise;
    expect(res.status()).toBe(200);
    await expect(this.page.getByTestId("settings-academic-level")).toHaveValue(level);
  }
}
