import { expect, type Page } from "@playwright/test";
import { BasePage } from "./BasePage";

export class LoginPage extends BasePage {
  public constructor(page: Page) {
    super(page);
  }

  public async goto(): Promise<void> {
    await this.page.goto("/login");
  }

  public async signIn(email: string, password: string): Promise<void> {
    await this.page.getByTestId("login-email").fill(email);
    await this.page.getByTestId("login-password").fill(password);
    await this.page.getByTestId("login-submit").click();
  }

  public async expectError(textFragment: RegExp | string): Promise<void> {
    await expect(this.page.getByTestId("login-error")).toContainText(textFragment);
  }
}

export class SignupPage extends BasePage {
  public constructor(page: Page) {
    super(page);
  }

  public async goto(): Promise<void> {
    await this.page.goto("/signup");
  }

  public async register(name: string, email: string, password: string): Promise<void> {
    await this.page.getByTestId("signup-name").fill(name);
    await this.page.getByTestId("signup-email").fill(email);
    await this.page.getByTestId("signup-password").fill(password);
    await this.page.getByTestId("signup-submit").click();
  }

  public async expectError(textFragment: RegExp | string): Promise<void> {
    await expect(this.page.getByTestId("signup-error")).toContainText(textFragment);
  }
}

export class OnboardingPage extends BasePage {
  public constructor(page: Page) {
    super(page);
  }

  public async goto(): Promise<void> {
    await this.page.goto("/onboarding");
  }

  public async completeWizard(options: {
    academic: string;
    familiarity: string;
    math: string;
    style: string;
  }): Promise<void> {
    await this.page.getByTestId(`onboarding-option-${options.academic}`).click();
    await this.page.getByTestId("onboarding-next").click();
    await this.page.getByTestId(`onboarding-option-${options.familiarity}`).click();
    await this.page.getByTestId("onboarding-next").click();
    await this.page.getByTestId(`onboarding-option-${options.math}`).click();
    await this.page.getByTestId("onboarding-next").click();
    await this.page.getByTestId(`onboarding-option-${options.style}`).click();
    await this.page.getByTestId("onboarding-finish").click();
  }

  public async skipWithDefaults(): Promise<void> {
    await this.page.getByTestId("onboarding-skip").click();
  }
}
