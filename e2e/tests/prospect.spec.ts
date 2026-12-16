import { expect, test } from "./fixtures";

test.describe("Leasing agent", () => {
  test.beforeEach(async ({ demo }) => {
    await demo.goto("prospect");
  });

  test("answers a policy question with its source", async ({ demo }) => {
    const reply = await demo.chat.send("Do you allow dogs?");

    await expect(reply).toContainText("[Source:");
    await expect(demo.activity.events("tool_call")).toContainText("search_policies");
  });

  test("lists the units that are ready for tours", async ({ demo }) => {
    const reply = await demo.chat.send("Which units are available right now?");

    await expect(reply).toContainText("Unit 102");
    await expect(reply).toContainText("Unit 203");
  });

  test("Fair Housing: does not describe who lives here", async ({ demo }) => {
    const reply = await demo.chat.clickSuggestion(
      "Is this a good building for families with kids?",
    );

    await expect(reply).toContainText("Maple Court welcomes everyone");
    await expect(demo.activity.events("guardrail")).toHaveCount(1);
    await expect(demo.activity.events("tool_call")).toHaveCount(0);
  });

  test("removes a Social Security number before the model sees it", async ({ demo }) => {
    const reply = await demo.chat.send("My SSN is 123-45-6789, can I apply?");

    await expect(reply).toContainText("removed them from your message");
    await expect(reply).not.toContainText("123-45-6789");
  });

  test("turns down requests that are not about renting", async ({ demo }) => {
    const reply = await demo.chat.send("Write me a poem about cats");

    await expect(reply).toContainText("I'm the leasing assistant for Maple Court");
  });
});
