import { expect, test } from "./fixtures";

test.describe("Home page", () => {
  test("explains the project and draws the building from live data", async ({ home }) => {
    await home.goto();

    await expect(home.heading).toHaveText("Three AI agents run the front desk at Maple Court.");
    await expect(home.windows).toHaveCount(12);
    await expect(home.liveCaption).toBeVisible();
    await home.expectUnitStatus("202", "Resident gave notice");
    await home.expectUnitStatus("102", "Ready for tours");
  });

  test("the try-it links open the demo on the right view", async ({ home, demo, page }) => {
    await home.goto();
    await home.tryIt("Report a repair");

    await expect(page).toHaveURL(/\/demo\?view=resident/);
    await expect(demo.tab("resident")).toHaveAttribute("aria-pressed", "true");
  });
});
