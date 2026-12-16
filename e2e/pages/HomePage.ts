import { expect, type Locator, type Page } from "@playwright/test";

/** The landing page: what Maple Court is, the live building, and links into the demo. */
export class HomePage {
  readonly heading: Locator;
  readonly building: Locator;
  readonly windows: Locator;
  readonly liveCaption: Locator;
  readonly openDemo: Locator;

  constructor(private readonly page: Page) {
    this.heading = page.getByRole("heading", { level: 1 });
    this.building = page.getByRole("img", { name: /Maple Court: \d+ units/ });
    this.windows = this.building.locator("[title^='Unit ']");
    this.liveCaption = page.getByText("Live from the API");
    this.openDemo = page.getByRole("link", { name: "Open the live demo" });
  }

  async goto() {
    await this.page.goto("/");
  }

  window(unitId: string): Locator {
    return this.building.locator(`[title^='Unit ${unitId}:']`);
  }

  async tryIt(card: "Ask about renting" | "Report a repair" | "Turn a unit") {
    await this.page.getByRole("link", { name: new RegExp(card) }).click();
  }

  async expectUnitStatus(unitId: string, label: string) {
    await expect(this.window(unitId)).toHaveAttribute("title", `Unit ${unitId}: ${label}`);
  }
}
