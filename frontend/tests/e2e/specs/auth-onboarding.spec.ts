import { expect, test } from "../fixtures/test";
import { PrismApiSeeder } from "../fixtures/ApiSeeder";
import { TestDataFactory } from "../fixtures/TestDataFactory";
import { LoginPage, OnboardingPage, SignupPage } from "../pages/AuthPages";
import { ReaderPage, SettingsPage } from "../pages/ReaderPage";

test.describe("Module 1: Auth & Background Onboarding (US-3)", () => {
  test("TC-E2E-AUTH-01 & TC-E2E-PROF-01: Signup redirects to 4-step Onboarding and persists profile", async ({
    page,
  }) => {
    const creds = TestDataFactory.createUniqueUser("auth01");
    const signup = new SignupPage(page);
    const onboarding = new OnboardingPage(page);

    await signup.goto();
    await signup.register(creds.name, creds.email, creds.password);

    await expect(page).toHaveURL(/\/onboarding/, { timeout: 15_000 });
    await onboarding.completeWizard({
      academic: "PhD",
      familiarity: "Expert",
      math: "Formal",
      style: "Concise",
    });

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 15_000 });

    const settings = new SettingsPage(page);
    await settings.goto();
    await expect(page.getByTestId("settings-academic-level")).toHaveValue("PhD");
  });

  test("TC-E2E-AUTH-02: Weak password displays client validation error without leaving /signup", async ({
    page,
  }) => {
    const creds = TestDataFactory.createUniqueUser("weakpw");
    const signup = new SignupPage(page);
    await signup.goto();
    await signup.register(creds.name, creds.email, "short1");
    await signup.expectError(/10 characters/);
    await expect(page).toHaveURL(/\/signup/);
  });

  test("TC-E2E-AUTH-03 & TC-E2E-AUTH-04: Login persistence, Logout revocation, and 5-failure lockout", async ({
    page,
  }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("lockout");
    await seeder.signupAndOnboard(creds, true);

    const login = new LoginPage(page);
    await login.goto();
    await login.signIn(creds.email, creds.password);
    await expect(page).toHaveURL(/\/dashboard/, { timeout: 15_000 });

    // Session persists on reload
    await page.reload();
    await expect(page).toHaveURL(/\/dashboard/);

    // Logout revokes session
    await page.getByTestId("navbar-user-menu").click();
    await page.getByTestId("logout-button").click();
    await expect(page).toHaveURL(/\/login/, { timeout: 15_000 });

    // 5 failed attempts trigger 429 lockout on attempt #6 even with valid password
    for (let i = 0; i < 5; i++) {
      await login.signIn(creds.email, "WrongPassword999!");
      await login.expectError(/Invalid|locked|Too many/i);
    }
    await login.signIn(creds.email, creds.password);
    await login.expectError(/locked|Too many/i);
  });

  test("TC-E2E-PROF-02 & TC-E2E-PROF-03: Profile update shows mismatch banner and regenerates comprehension", async ({
    page,
  }) => {
    const seeder = new PrismApiSeeder();
    const creds = TestDataFactory.createUniqueUser("profregen");
    const session = await seeder.signupAndOnboard(creds, true);
    const pdf = TestDataFactory.createSyntheticPdf("Profile Adaptation Paper");
    const { paperId } = await seeder.uploadPaperAndWait(session.accessToken, pdf);

    await seeder.injectBrowserSession(page, session);
    const settings = new SettingsPage(page);
    await settings.goto();
    await settings.updateAcademicLevel("PhD");

    const reader = new ReaderPage(page, paperId);
    await reader.goto();
    await expect(page.getByTestId("profile-mismatch-banner")).toBeVisible();
    await page.getByTestId("regenerate-btn").click();
    await reader.assertStrictlyFourToFiveSections();

    await seeder.deletePaper(session.accessToken, paperId);
  });
});
