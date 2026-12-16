import { expect, type Locator, type Page } from "@playwright/test";

/** The chat box shared by the prospect and resident views. */
export class ChatPanel {
  readonly input: Locator;
  readonly sendButton: Locator;
  readonly userMessages: Locator;
  readonly agentMessages: Locator;
  readonly errorMessages: Locator;

  constructor(private readonly page: Page) {
    this.input = page.getByTestId("chat-input");
    this.sendButton = page.getByTestId("chat-send");
    this.userMessages = page.getByTestId("chat-message-user");
    this.agentMessages = page.getByTestId("chat-message-agent");
    this.errorMessages = page.getByTestId("chat-message-error");
  }

  /** Type a message, send it, and wait for the agent's reply. */
  async send(text: string): Promise<Locator> {
    const before = await this.agentMessages.count();
    await this.input.fill(text);
    await this.sendButton.click();
    await expect(this.agentMessages).toHaveCount(before + 1);
    return this.agentMessages.last();
  }

  async clickSuggestion(text: string): Promise<Locator> {
    const before = await this.agentMessages.count();
    await this.page.getByRole("button", { name: text }).click();
    await expect(this.agentMessages).toHaveCount(before + 1);
    return this.agentMessages.last();
  }
}
