"use client";

import type { Dashboard, Unit, WorkOrder } from "@/lib/types";

// Same colors as the building on the home page.
const STATUS: Record<Unit["status"], { label: string; swatch: string }> = {
  occupied: { label: "Occupied", swatch: "bg-window" },
  vacant_ready: { label: "Ready for tours", swatch: "bg-leasing" },
  vacant_turning: { label: "Being turned", swatch: "bg-facilities" },
  notice: { label: "Gave notice", swatch: "bg-resident" },
};

const URGENCY: Record<WorkOrder["urgency"], string> = {
  emergency: "bg-guard text-white",
  urgent: "bg-resident/15 text-ink",
  routine: "bg-paper text-ink-soft",
};

interface Props {
  dashboard: Dashboard | null;
  units: Unit[];
  workOrders: WorkOrder[];
  busy: boolean;
  onTurnUnit: (unitId: string) => void;
}

function Metric({ label, value, testId }: { label: string; value: number | string; testId: string }) {
  return (
    <div className="border-l border-line pl-4 first:border-0 first:pl-0">
      <p data-testid={testId} className="font-display text-4xl font-semibold">{value}</p>
      <p className="text-sm text-ink-soft">{label}</p>
    </div>
  );
}

export function ManagerDashboard({ dashboard, units, workOrders, busy, onTurnUnit }: Props) {
  // Top floor first, like the building on the home page.
  const floors = ["3", "2", "1"].map((f) => units.filter((u) => u.id.startsWith(f)));

  return (
    <div className="flex h-full flex-col gap-4 overflow-y-auto">
      <section className="grid grid-cols-2 gap-6 rounded-lg border border-line bg-white p-5 md:grid-cols-4">
        <Metric label="Ready for tours" value={dashboard?.units_tour_ready ?? "–"} testId="metric-tour-ready" />
        <Metric label="Being turned" value={dashboard?.units_turning ?? "–"} testId="metric-turning" />
        <Metric label="Open work orders" value={dashboard?.work_orders_open ?? "–"} testId="metric-open-orders" />
        <Metric label="Emergencies" value={dashboard?.emergencies ?? "–"} testId="metric-emergencies" />
      </section>

      <section className="rounded-lg border border-line bg-white p-5">
        <h2 className="font-display text-xl font-semibold">Units</h2>
        <p className="mt-1 max-w-2xl text-sm text-ink-soft">
          When a resident has given notice, start the turn. The Facilities agent books the
          inspection and cleaning, marks the unit ready, and tells the Leasing agent.
        </p>
        <div className="mt-5 space-y-3">
          {floors.map((floor, f) => (
            <div key={f} className="grid grid-cols-2 gap-3 md:grid-cols-4">
              {floor.map((u) => (
                <div key={u.id} data-testid={`unit-${u.id}`} className="rounded-md border border-line p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-display text-lg font-semibold">{u.id}</span>
                    <span className="flex items-center gap-1.5 text-xs text-ink-soft">
                      <span className={`h-2.5 w-2.5 rounded-sm ${STATUS[u.status].swatch}`} />
                      {STATUS[u.status].label}
                    </span>
                  </div>
                  <p className="mt-1 text-sm text-ink-soft">
                    {u.bedrooms} bed, ${u.rent.toLocaleString()} a month
                  </p>
                  {u.status === "notice" && (
                    <button
                      data-testid={`turn-unit-${u.id}`}
                      disabled={busy}
                      onClick={() => onTurnUnit(u.id)}
                      className="mt-3 w-full rounded-md bg-facilities px-2 py-1.5 text-sm font-semibold text-white disabled:opacity-40"
                    >
                      Start unit turn
                    </button>
                  )}
                </div>
              ))}
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-lg border border-line bg-white p-5">
        <h2 className="font-display text-xl font-semibold">Work orders</h2>
        <table className="mt-3 w-full text-left text-sm">
          <thead className="text-ink-soft">
            <tr className="border-b border-line">
              <th className="py-2 pr-3 font-semibold">#</th>
              <th className="py-2 pr-3 font-semibold">Unit</th>
              <th className="py-2 pr-3 font-semibold">Urgency</th>
              <th className="py-2 pr-3 font-semibold">Description</th>
              <th className="py-2 font-semibold">Status</th>
            </tr>
          </thead>
          <tbody data-testid="work-orders">
            {workOrders.map((wo) => (
              <tr key={wo.id} className="border-b border-line last:border-0">
                <td className="py-2 pr-3 text-ink-soft">{wo.id}</td>
                <td className="py-2 pr-3 font-semibold">{wo.unit_id}</td>
                <td className="py-2 pr-3">
                  <span className={`rounded px-2 py-0.5 text-xs font-semibold capitalize ${URGENCY[wo.urgency]}`}>
                    {wo.urgency}
                  </span>
                </td>
                <td className="py-2 pr-3">{wo.description}</td>
                <td className="py-2 capitalize text-ink-soft">{wo.status.replace("_", " ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}