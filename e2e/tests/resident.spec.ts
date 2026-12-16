import { expect, test } from "./fixtures";

test.describe("Resident agent", () => {
  test.beforeEach(async ({ demo }) => {
    await demo.goto("resident");
  });

  test("an emergency is escalated before the work order is created", async ({ demo }) => {
    const reply = await demo.chat.clickSuggestion(
      "Water is leaking from the ceiling near the light switch",
    );

    await expect(reply).toContainText("emergency");
    await expect(reply).toContainText("call 911");
    expect(await demo.activity.stepNames()).toEqual([
      "triage",
      "human_escalation",
      "create_work_order",
      "find_tech_slots",
      "book_tech_slot",
      "reply",
    ]);
  });

  test("a vague request gets a question, not a work order", async ({ demo }) => {
    const reply = await demo.chat.send("Something is wrong");

    await expect(reply).toContainText("?");
    await expect(demo.activity.events("tool_call")).toHaveCount(0);
  });

  test("the new work order shows up on the manager dashboard", async ({ demo }) => {
    await demo.chat.send("My kitchen faucet is dripping all night long");
    await demo.switchTo("manager");

    await expect(demo.manager.workOrderRows.first()).toContainText("kitchen faucet");
    await expect(demo.manager.openOrders).toHaveText("2");
  });
});
