// Shapes of the data our FastAPI backend sends. Keep in sync with app/agents/events.py.

export type EventType = "classification" | "guardrail" | "tool_call" | "handoff" | "message";

export interface AgentEvent {
  type: EventType;
  agent: "resident" | "leasing" | "facilities" | string;
  name: string;
  detail: Record<string, unknown>;
}

// One Server-Sent Event message from an agent endpoint.
export type StreamMessage =
  | { type: "event"; event: AgentEvent }
  | { type: "done"; reply: string }
  | { type: "error"; message: string };

export interface ChatMessage {
  role: "user" | "agent" | "error";
  text: string;
  agent?: string;
}

export interface Dashboard {
  units_total: number;
  units_tour_ready: number;
  units_turning: number;
  work_orders_open: number;
  emergencies: number;
}

export interface Unit {
  id: string;
  bedrooms: number;
  bathrooms: number;
  sqft: number;
  rent: number;
  status: "occupied" | "vacant_ready" | "vacant_turning" | "notice";
  available_from: string | null;
}

export interface WorkOrder {
  id: number;
  unit_id: string;
  category: string;
  urgency: "emergency" | "urgent" | "routine";
  description: string;
  status: string;
  created_at: string;
}