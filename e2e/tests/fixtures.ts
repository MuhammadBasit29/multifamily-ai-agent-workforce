import { test as base } from "@playwright/test";

import { API_URL } from "../env";
import { DemoPage } from "../pages/DemoPage";
import { HomePage } from "../pages/HomePage";

type Fixtures = { home: HomePage; demo: DemoPage; freshData: void };

/**
 * Every test gets ready-made page objects and starts from the seeded database.
 *
 * The reset is an *auto fixture*, not a test.beforeEach in this file: this module is
 * loaded once per worker, so a beforeEach here would attach only to the first spec file.
 */
export const test = base.extend<Fixtures>({
  freshData: [
    async ({ request }, use) => {
      const response = await request.post(`${API_URL}/api/demo/reset`);
      if (!response.ok()) throw new Error(`Reset failed: ${response.status()}`);
      await use();
    },
    { auto: true },
  ],
  home: async ({ page }, use) => use(new HomePage(page)),
  demo: async ({ page }, use) => use(new DemoPage(page)),
});

export { expect } from "@playwright/test";
