import { expect, type Locator, type Page } from "@playwright/test";

import { ActivityPanel } from "./ActivityPanel";
import { ChatPanel } from "./ChatPanel";
import { ManagerView } from "./ManagerView";

type View = "prospect" | "resident" | "manager";

/** The /demo page. Built from smaller page objects, one per panel. */
export class DemoPage {
  readonly chat: ChatPanel;
  readonly activity: ActivityPanel;
  readonly manager: ManagerView;
  readonly modelBadge: Locator;
  readonly resetButton: Locator;

  constructor(private readonly page: Page) {
    this.chat = new ChatPanel(page);
    this.activity = new ActivityPanel(page);
    this.manager = new ManagerView(page);
    this.modelBadge = page.getByTestId("model-badge");
    this.resetButton = page.getByTestId("reset-demo");
  }

  async goto(view: View = "prospect") {
    await this.page.goto(`/demo?view=${view}`);
    await expect(this.modelBadge).toHaveText("Model: mock");
  }

  tab(view: View): Locator {
    return this.page.getByTestId(`tab-${view}`);
  }

  async switchTo(view: View) {
    await this.tab(view).click();
    await expect(this.tab(view)).toHaveAttribute("aria-pressed", "true");
  }
}
