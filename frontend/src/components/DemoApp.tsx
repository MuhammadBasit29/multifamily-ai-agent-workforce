"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { ActivityPanel } from "@/components/ActivityPanel";
import { ChatPanel } from "@/components/ChatPanel";
import { ManagerDashboard } from "@/components/ManagerDashboard";
import { getJSON, IS_LOCAL_API, postJSON, streamAgent } from "@/lib/api";
import type { AgentEvent, ChatMessage, Dashboard, Unit, WorkOrder } from "@/lib/types";

type View = "prospect" | "resident" | "manager";

const VIEWS: { id: View; label: string; who: string; color: string }[] = [
  { id: "prospect", label: "Prospect", who: "Looking to rent", color: "bg-leasing" },
  { id: "resident", label: "Resident", who: "Lives in unit 204", color: "bg-resident" },
  { id: "manager", label: "Manager", who: "Runs the property", color: "bg-facilities" },
];

const RESIDENT_UNIT = "204";

function isView(value: string | null): value is View {
  return value === "prospect" || value === "resident" || value === "manager";
}

export function DemoApp() {
  const params = useSearchParams();
  const initial = params.get("view");
  const [view, setView] = useState<View>(isView(initial) ? initial : "prospect");

  const [prospectMessages, setProspectMessages] = useState<ChatMessage[]>([]);
  const [residentMessages, setResidentMessages] = useState<ChatMessage[]>([]);
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [busy, setBusy] = useState(false);
  const [model, setModel] = useState<string | null>(null);

  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [units, setUnits] = useState<Unit[]>([]);
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([]);
  const [offline, setOffline] = useState(false);

  // One Leasing conversation per page visit. Created on first send, not during render.
  const sessionId = useRef<string | null>(null);

  const refreshDashboard = useCallback(() => {
    return Promise.all([
      getJSON<Dashboard>("/api/dashboard"),
      getJSON<Unit[]>("/api/units"),
      getJSON<WorkOrder[]>("/api/work-orders"),
    ])
      .then(([d, u, w]) => {
        setDashboard(d);
        setUnits(u);
        setWorkOrders(w);
        setOffline(false);
      })
      .catch(() => setOffline(true));
  }, []);

  useEffect(() => {
    getJSON<{ llm: string }>("/health")
      .then((h) => setModel(h.llm))
      .catch(() => setOffline(true));
    refreshDashboard();
  }, [refreshDashboard]);

  // A sleeping free-tier server takes about a minute to wake up. Keep checking until it answers.
  useEffect(() => {
    if (!offline) return;
    const timer = setInterval(() => {
      getJSON<{ llm: string }>("/health")
        .then((h) => {
          setModel(h.llm);
          refreshDashboard();
        })
        .catch(() => {});
    }, 5000);
    return () => clearInterval(timer);
  }, [offline, refreshDashboard]);

  function chooseView(next: View) {
    setView(next);
    window.history.replaceState(null, "", `/demo?view=${next}`);
  }

  async function run(
    path: string,
    body: unknown,
    setMessages: ((fn: (m: ChatMessage[]) => ChatMessage[]) => void) | null,
    agent: string,
  ) {
    setBusy(true);
    setEvents([]);
    try {
      const reply = await streamAgent(path, body, (e) => setEvents((prev) => [...prev, e]));
      setMessages?.((m) => [...m, { role: "agent", text: reply, agent }]);
      return reply;
    } catch (err) {
      const text = err instanceof Error ? err.message : "The agent stopped unexpectedly.";
      setMessages?.((m) => [...m, { role: "error", text: `${text} Check that the backend is running.` }]);
      return null;
    } finally {
      setBusy(false);
      refreshDashboard();
    }
  }

  function sendProspect(text: string) {
    sessionId.current ??= crypto.randomUUID();
    setProspectMessages((m) => [...m, { role: "user", text }]);
    run("/api/leasing/chat", { session_id: sessionId.current, message: text }, setProspectMessages, "Leasing");
  }

  function sendResident(text: string) {
    setResidentMessages((m) => [...m, { role: "user", text }]);
    run("/api/resident/chat", { unit_id: RESIDENT_UNIT, message: text }, setResidentMessages, "Resident");
  }

  function turnUnit(unitId: string) {
    run("/api/facilities/turn", { unit_id: unitId }, null, "Facilities");
  }

  async function resetDemo() {
    await postJSON("/api/demo/reset").catch(() => setOffline(true));
    sessionId.current = null;
    setProspectMessages([]);
    setResidentMessages([]);
    setEvents([]);
    refreshDashboard();
  }

  return (
    <div className="flex h-screen flex-col">
      <header className="bg-ink text-paper">
        <div className="flex flex-wrap items-center gap-x-8 gap-y-3 px-6 py-3">
          <Link href="/" className="font-display text-lg font-semibold tracking-tight">
            Maple Court
          </Link>

          <nav className="flex gap-1" aria-label="Choose who you are">
            {VIEWS.map((v) => (
              <button
                key={v.id}
                data-testid={`tab-${v.id}`}
                onClick={() => chooseView(v.id)}
                aria-pressed={view === v.id}
                className={`flex items-center gap-2 rounded-md px-3 py-1.5 text-sm ${
                  view === v.id ? "bg-paper text-ink" : "text-paper/75 hover:bg-paper/10"
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${v.color}`} />
                <span className="font-semibold">{v.label}</span>
                <span className="hidden opacity-70 lg:inline">{v.who}</span>
              </button>
            ))}
          </nav>

          <div className="ml-auto flex items-center gap-4 text-sm">
            <span data-testid="model-badge" className="text-paper/70">
              {model ? `Model: ${model}` : "Connecting…"}
            </span>
            <button
              data-testid="reset-demo"
              onClick={resetDemo}
              disabled={busy}
              className="rounded-md border border-paper/30 px-3 py-1.5 hover:bg-paper/10 disabled:opacity-40"
            >
              Reset demo
            </button>
          </div>
        </div>
      </header>

      {offline && (
        <p data-testid="offline-banner" className="bg-window px-6 py-2 text-sm text-ink">
          {IS_LOCAL_API ? (
            <>
              The backend isn&apos;t reachable. Start it from the backend folder with{" "}
              <code className="font-semibold">uv run uvicorn app.api.main:app --reload</code>.
              This page reconnects on its own.
            </>
          ) : (
            "The demo server is waking up. Free hosting puts it to sleep when nobody is using it, so the first visit takes about a minute. This page reconnects on its own."
          )}
        </p>
      )}

      <main className="grid min-h-0 flex-1 gap-4 p-4 lg:grid-cols-[1fr_380px]">
        <div className="min-h-0">
          {view === "prospect" && (
            <ChatPanel
              title="Leasing agent"
              subtitle="Ask what a prospect would ask. Policy answers cite their source."
              placeholder="Ask about units, pets, fees or tours…"
              accent="leasing"
              suggestions={[
                "Do you allow dogs, and what does it cost?",
                "Which units are available right now?",
                "Can I tour unit 102 on Sunday at 10?",
                "Is this a good building for families with kids?",
              ]}
              messages={prospectMessages}
              busy={busy}
              onSend={sendProspect}
            />
          )}
          {view === "resident" && (
            <ChatPanel
              title="Resident agent"
              subtitle={`You live in unit ${RESIDENT_UNIT}. Report a problem and watch it get triaged.`}
              placeholder="Describe the problem…"
              accent="resident"
              suggestions={[
                "Water is leaking from the ceiling near the light switch",
                "My kitchen faucet drips all night",
                "The AC stopped working and it's very hot",
                "Something is wrong",
              ]}
              messages={residentMessages}
              busy={busy}
              onSend={sendResident}
            />
          )}
          {view === "manager" && (
            <ManagerDashboard
              dashboard={dashboard}
              units={units}
              workOrders={workOrders}
              busy={busy}
              onTurnUnit={turnUnit}
            />
          )}
        </div>
        <ActivityPanel events={events} busy={busy} />
      </main>
    </div>
  );
}
