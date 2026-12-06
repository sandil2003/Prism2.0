import crypto from "node:crypto";

export interface UserCredentials {
  readonly name: string;
  readonly email: string;
  readonly password: string;
  readonly affiliation: string;
  readonly primaryField: string;
}

export interface PdfUploadFixture {
  readonly name: string;
  readonly mimeType: string;
  readonly buffer: Buffer;
}

export class TestDataFactory {
  public static createUniqueUser(prefix = "qa"): UserCredentials {
    const id = crypto.randomUUID().slice(0, 10);
    return {
      name: `${prefix.toUpperCase()} Researcher`,
      email: `${prefix}_${id}@prism-test.local`,
      password: "StrongPassword123!",
      affiliation: "Prism QA Studio",
      primaryField: "Machine Learning",
    };
  }

  public static createUniqueLabel(prefix: string): string {
    return `${prefix}_${crypto.randomUUID().slice(0, 6)}`;
  }

  public static createSyntheticPdf(
    title = "Attention Is All You Need",
    salt?: string
  ): PdfUploadFixture {
    const unique = salt || crypto.randomUUID();
    const safeTitle = title.replace(/[()]/g, " ");
    const stream = `BT /F1 12 Tf 72 720 Td (${safeTitle} ${unique}) Tj ET`;
    const pdfText = [
      "%PDF-1.4",
      `% PrismE2E: ${unique}`,
      "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
      "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
      "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >> endobj",
      `4 0 obj << /Length ${Buffer.byteLength(stream, "utf8")} >> stream`,
      stream,
      "endstream",
      "endobj",
      "trailer << /Root 1 0 R >>",
      "%%EOF",
    ].join("\n");

    return {
      name: `paper_${unique.slice(0, 8)}.pdf`,
      mimeType: "application/pdf",
      buffer: Buffer.from(pdfText, "utf8"),
    };
  }
}
