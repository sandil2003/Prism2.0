import type { Page } from "@playwright/test";
import type { PdfUploadFixture, UserCredentials } from "./TestDataFactory";

export interface SeededSession {
  readonly userId: string;
  readonly email: string;
  readonly accessToken: string;
  readonly refreshToken: string;
}

export class PrismApiSeeder {
  private readonly apiBase: string;

  public constructor(apiBase = process.env.E2E_API_URL || "http://127.0.0.1:8010/api/v1") {
    this.apiBase = apiBase;
  }

  private async requestJson<T>(
    path: string,
    options: RequestInit = {},
    token?: string
  ): Promise<T> {
    const headers: Record<string, string> = {
      ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
    const res = await fetch(`${this.apiBase}${path}`, { ...options, headers });
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(`Seeder ${options.method || "GET"} ${path} failed (${res.status}): ${txt}`);
    }
    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  }

  public async signupAndOnboard(
    creds: UserCredentials,
    completeOnboarding = true
  ): Promise<SeededSession> {
    const auth = await this.requestJson<{
      user: { id: string; email: string };
      access_token: string;
      refresh_token: string;
    }>("/auth/signup", {
      method: "POST",
      body: JSON.stringify({
        name: creds.name,
        email: creds.email,
        password: creds.password,
        affiliation: creds.affiliation,
        primary_field: creds.primaryField,
      }),
    });

    if (completeOnboarding) {
      await this.requestJson(
        "/profile/onboarding",
        {
          method: "POST",
          body: JSON.stringify({
            academic_level: "Undergraduate",
            domain_familiarity: "Beginner",
            math_comfort_level: "Conceptual",
            preferred_explanation_style: "Intuitive",
          }),
        },
        auth.access_token
      );
    }

    return {
      userId: auth.user.id,
      email: creds.email,
      accessToken: auth.access_token,
      refreshToken: auth.refresh_token,
    };
  }

  public async injectBrowserSession(page: Page, session: SeededSession): Promise<void> {
    const userPayload = JSON.stringify({
      id: session.userId,
      email: session.email,
      name: "QA Researcher",
      onboarding_completed: true,
    });
    await page.context().addCookies([
      {
        name: "prism_has_session",
        value: "1",
        url: process.env.E2E_BASE_URL || "http://localhost:3000",
        sameSite: "Lax",
      },
    ]);
    await page.addInitScript(
      ({ token, userJson }) => {
        localStorage.setItem("prism_auth_token", token);
        localStorage.setItem("prism_user", userJson);
      },
      { token: session.accessToken, userJson: userPayload }
    );
    await page.goto("/login");
    await page.evaluate(
      ({ token, userJson }) => {
        localStorage.setItem("prism_auth_token", token);
        localStorage.setItem("prism_user", userJson);
        document.cookie = "prism_has_session=1; Path=/; Max-Age=1209600; SameSite=Lax";
      },
      { token: session.accessToken, userJson: userPayload }
    );
  }

  public async createTopicAndYear(
    token: string,
    topicName: string,
    yearName: string
  ): Promise<{ topicId: string; yearId: string }> {
    const topic = await this.requestJson<{ id: string }>(
      "/bank/folders",
      { method: "POST", body: JSON.stringify({ name: topicName, folder_type: "TOPIC" }) },
      token
    );
    const year = await this.requestJson<{ id: string }>(
      "/bank/folders",
      {
        method: "POST",
        body: JSON.stringify({ name: yearName, folder_type: "YEAR", parent_id: topic.id }),
      },
      token
    );
    return { topicId: topic.id, yearId: year.id };
  }

  public async uploadPaperAndWait(
    token: string,
    pdf: PdfUploadFixture,
    folderId?: string | null
  ): Promise<{ paperId: string; jobId: string }> {
    const form = new FormData();
    form.append("file", new Blob([new Uint8Array(pdf.buffer)], { type: pdf.mimeType }), pdf.name);
    if (folderId) form.append("folder_id", folderId);

    const job = await this.requestJson<{ id: string; paper_id: string }>(
      "/papers/upload",
      { method: "POST", body: form },
      token
    );

    for (let i = 0; i < 60; i++) {
      const status = await this.requestJson<{ status: string; error_message?: string }>(
        `/jobs/${job.id}`,
        {},
        token
      );
      if (status.status === "COMPLETED") {
        return { paperId: job.paper_id, jobId: job.id };
      }
      if (status.status === "FAILED") {
        throw new Error(`Paper analysis job failed: ${status.error_message}`);
      }
      await new Promise((r) => setTimeout(r, 300));
    }
    throw new Error(`Timed out waiting for job ${job.id}`);
  }

  public async createProject(token: string, title: string): Promise<{ id: string; title: string }> {
    return this.requestJson<{ id: string; title: string }>(
      "/projects/",
      { method: "POST", body: JSON.stringify({ title, description: "E2E test project" }) },
      token
    );
  }

  public async deletePaper(token: string, paperId: string): Promise<void> {
    await fetch(`${this.apiBase}/papers/${paperId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    }).catch(() => null);
  }
}
