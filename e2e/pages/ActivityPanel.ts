import { expect, type Locator, type Page } from "@playwright/test";

type EventType = "classification" | "guardrail" | "tool_call" | "handoff" | "message";

/** The timeline that shows every step the agents took. */
export class ActivityPanel {
  readonly list: Locator;
  readonly status: Locator;

  constructor(private readonly page: Page) {
    this.list = page.getByTestId("activity-list");
    this.status = page.getByTestId("activity-status");
  }

  events(type?: EventType): Locator {
    return type ? this.page.getByTestId(`activity-event-${type}`) : this.list.locator("li[data-testid]");
  }

  /** Step names in the order they happened, e.g. ["triage", "human_escalation", ...]. */
  async stepNames(): Promise<string[]> {
    await expect(this.status).toHaveText("Idle");
    return this.list.getByTestId("activity-event-name").allInnerTexts();
  }
}
