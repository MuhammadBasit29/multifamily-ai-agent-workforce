"use client";

import { useEffect, useState } from "react";

import { getJSON, IS_LOCAL_API } from "@/lib/api";
import type { Unit } from "@/lib/types";

// The same 12 units as the backend seed, so the drawing works even if the API is offline.
const FALLBACK: Pick<Unit, "id" | "status">[] = [
  ["301", "occupied"], ["302", "occupied"], ["303", "vacant_turning"], ["304", "occupied"],
  ["201", "occupied"], ["202", "notice"], ["203", "vacant_ready"], ["204", "occupied"],
  ["101", "occupied"], ["102", "vacant_ready"], ["103", "occupied"], ["104", "vacant_turning"],
].map(([id, status]) => ({ id, status: status as Unit["status"] }));

const WINDOW: Record<Unit["status"], { fill: string; label: string }> = {
  occupied: { fill: "bg-window", label: "Occupied" },
  vacant_ready: { fill: "bg-leasing", label: "Ready for tours" },
  vacant_turning: { fill: "bg-facilities", label: "Being turned" },
  notice: { fill: "bg-resident", label: "Resident gave notice" },
};

/** Maple Court drawn as a building: one window per unit, colored by its live status. */
export function Building() {
  const [units, setUnits] = useState(FALLBACK);
  const [live, setLive] = useState(false);

  useEffect(() => {
    getJSON<Unit[]>("/api/units")
      .then((data) => {
        setUnits(data);
        setLive(true);
      })
      .catch(() => setLive(false));
  }, []);

  // Top floor first, so the drawing reads like a real building.
  const floors = ["3", "2", "1"].map((f) =>
    units.filter((u) => u.id.startsWith(f)).sort((a, b) => a.id.localeCompare(b.id)),
  );

  return (
    <figure className="w-full max-w-md">
      <div className="mx-auto h-3 w-[92%] rounded-t-md bg-ink/80" aria-hidden />
      <div
        className="rounded-b-sm bg-ink px-5 pb-0 pt-6 shadow-[0_30px_60px_-30px_rgba(21,33,59,0.6)]"
        role="img"
        aria-label={`Maple Court: ${units.length} units across 3 floors`}
      >
        {floors.map((floor, f) => (
          <div key={f} className="mb-5 grid grid-cols-4 gap-4">
            {floor.map((u, i) => (
              <div
                key={u.id}
                title={`Unit ${u.id}: ${WINDOW[u.status].label}`}
                className={`window-light relative aspect-[3/4] rounded-sm ${WINDOW[u.status].fill}`}
                style={{ animationDelay: `${(2 - f) * 250 + i * 70}ms` }}
              >
                <span className="absolute inset-x-0 top-1/2 h-px bg-ink/25" aria-hidden />
                <span className="absolute inset-y-0 left-1/2 w-px bg-ink/25" aria-hidden />
                <span className="absolute bottom-1 left-1.5 text-[11px] font-semibold text-ink/70">
                  {u.id}
                </span>
              </div>
            ))}
          </div>
        ))}
        <div className="mx-auto h-14 w-16 rounded-t-md bg-paper/15" aria-hidden />
      </div>
      <div className="h-2 bg-ink-soft/40" aria-hidden />

      <figcaption className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm text-ink-soft">
        {Object.entries(WINDOW).map(([status, w]) => (
          <span key={status} className="flex items-center gap-2">
            <span className={`h-3 w-3 rounded-sm ${w.fill} ${status === "occupied" ? "ring-1 ring-ink/20" : ""}`} />
            {w.label}
          </span>
        ))}
        <span className="w-full text-xs text-ink-soft/80">
          {live
            ? "Live from the API: these change as the agents work."
            : IS_LOCAL_API
              ? "Start the backend to see live unit status."
              : "Waking up the demo server. This can take a minute after it has been idle."}
        </span>
      </figcaption>
    </figure>
  );
}
