import { expect, type Locator, type Page } from "@playwright/test";

/** The manager dashboard: metrics, units by floor, and work orders. */
export class ManagerView {
  readonly tourReady: Locator;
  readonly turning: Locator;
  readonly openOrders: Locator;
  readonly emergencies: Locator;
  readonly workOrderRows: Locator;

  constructor(private readonly page: Page) {
    this.tourReady = page.getByTestId("metric-tour-ready");
    this.turning = page.getByTestId("metric-turning");
    this.openOrders = page.getByTestId("metric-open-orders");
    this.emergencies = page.getByTestId("metric-emergencies");
    this.workOrderRows = page.getByTestId("work-orders").locator("tr");
  }

  unit(unitId: string): Locator {
    return this.page.getByTestId(`unit-${unitId}`);
  }

  async startTurn(unitId: string) {
    await this.page.getByTestId(`turn-unit-${unitId}`).click();
  }

  async expectUnitStatus(unitId: string, label: string) {
    await expect(this.unit(unitId)).toContainText(label);
  }
}
