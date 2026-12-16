import { expect, test } from "./fixtures";

test.describe("Facilities agent and A2A handoff", () => {
  test("turning a unit hands it to Leasing and makes it tour-ready", async ({ demo, home }) => {
    await demo.goto("manager");
    await expect(demo.manager.tourReady).toHaveText("2");

    await demo.manager.startTurn("202");

    const steps = await demo.activity.stepNames();
    expect(steps).toContain("a2a_to_leasing");
    await expect(demo.activity.events("handoff")).toContainText("confirmed");
    await demo.manager.expectUnitStatus("202", "Ready for tours");
    await expect(demo.manager.tourReady).toHaveText("3");

    // The home page reads the same data, so its building changes too.
    await home.goto();
    await home.expectUnitStatus("202", "Ready for tours");
  });

  test("Reset demo puts every unit back", async ({ demo }) => {
    await demo.goto("manager");
    await demo.manager.startTurn("202");
    await demo.manager.expectUnitStatus("202", "Ready for tours");

    await demo.resetButton.click();

    await demo.manager.expectUnitStatus("202", "Gave notice");
  });
});
