"use client";

import { useEffect, useRef, useState } from "react";

import type { ChatMessage } from "@/lib/types";

type Accent = "leasing" | "resident";

// Full class names written out so Tailwind can find them when it scans this file.
const ACCENT: Record<Accent, { bar: string; hover: string; bubble: string }> = {
  leasing: { bar: "border-leasing", hover: "hover:border-leasing", bubble: "border-leasing" },
  resident: { bar: "border-resident", hover: "hover:border-resident", bubble: "border-resident" },
};

interface Props {
  title: string;
  subtitle: string;
  placeholder: string;
  accent: Accent;
  suggestions: string[];
  messages: ChatMessage[];
  busy: boolean;
  onSend: (text: string) => void;
}

export function ChatPanel({ title, subtitle, placeholder, accent, suggestions, messages, busy, onSend }: Props) {
  const [text, setText] = useState("");
  const bottom = useRef<HTMLDivElement>(null);
  const style = ACCENT[accent];

  // Keep the newest message in view. (Block body on purpose: an effect must return
  // nothing or a cleanup function, and newer browsers make scrollIntoView return a Promise.)
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  function send(value: string) {
    const trimmed = value.trim();
    if (!trimmed || busy) return;
    onSend(trimmed);
    setText("");
  }

  return (
    <section className="flex h-full flex-col rounded-lg border border-line bg-white">
      <header className={`border-l-4 ${style.bar} px-5 py-4`}>
        <h2 className="font-display text-xl font-semibold">{title}</h2>
        <p className="text-sm text-ink-soft">{subtitle}</p>
      </header>

      <div data-testid="chat-messages" className="flex-1 space-y-4 overflow-y-auto border-t border-line p-5">
        {messages.length === 0 && (
          <div className="max-w-xl">
            <p className="mb-3 text-sm text-ink-soft">Start with one of these, or write your own.</p>
            <div className="grid gap-2 sm:grid-cols-2">
              {suggestions.map((s) => (
                <button
                  key={s}
                  onClick={() => send(s)}
                  className={`rounded-md border border-line bg-paper px-4 py-3 text-left text-sm ${style.hover}`}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              data-testid={`chat-message-${m.role}`}
              className={`max-w-[80%] whitespace-pre-wrap px-4 py-3 text-[15px] leading-relaxed ${
                m.role === "user"
                  ? "rounded-lg rounded-br-sm bg-ink text-paper"
                  : m.role === "error"
                    ? "rounded-lg border border-guard/30 bg-guard/5 text-guard"
                    : `rounded-lg rounded-bl-sm border-l-4 ${style.bubble} bg-paper text-ink`
              }`}
            >
              {m.agent && <p className="mb-1 text-xs font-semibold text-ink-soft">{m.agent} agent</p>}
              {m.text}
            </div>
          </div>
        ))}
        {busy && <p className="text-sm text-ink-soft">The agent is working. Its steps appear on the right.</p>}
        <div ref={bottom} />
      </div>

      <form
        className="flex gap-2 border-t border-line p-3"
        onSubmit={(e) => {
          e.preventDefault();
          send(text);
        }}
      >
        <input
          data-testid="chat-input"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={placeholder}
          aria-label="Message"
          className="flex-1 rounded-md border border-line px-4 py-2.5 outline-none focus:border-ink"
        />
        <button
          data-testid="chat-send"
          type="submit"
          disabled={busy || !text.trim()}
          className="rounded-md bg-ink px-5 py-2.5 font-semibold text-paper disabled:opacity-40"
        >
          Send
        </button>
      </form>
    </section>
  );
}