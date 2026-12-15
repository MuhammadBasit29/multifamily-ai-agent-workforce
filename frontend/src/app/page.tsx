import Link from "next/link";

import { Building } from "@/components/Building";

const REPO_URL = "https://github.com/MuhammadBasit29/multifamily-ai-agent-workforce";

const AGENTS = [
  {
    name: "Leasing agent",
    color: "border-leasing",
    dot: "bg-leasing",
    serves: "People looking to rent",
    does: "Answers questions from the community's policy documents and cites its source, shows available units, and books tours.",
    built: "Google ADK. The model decides which tools to call.",
    example: "\u201cDo you allow dogs?\u201d searches the pet policy and answers with a citation.",
  },
  {
    name: "Resident agent",
    color: "border-resident",
    dot: "bg-resident",
    serves: "People who live here",
    does: "Reads a maintenance request, decides how urgent it is, escalates emergencies to a person, then creates the work order and books a technician.",
    built: "LangGraph. A fixed workflow, so an emergency can never skip escalation.",
    example: "\u201cWater near the light switch\u201d is escalated at once and a technician is booked.",
  },
  {
    name: "Facilities agent",
    color: "border-facilities",
    dot: "bg-facilities",
    serves: "The property team",
    does: "Gets an empty unit ready after a move-out: books the inspection and cleaning, marks the unit ready, then tells the Leasing agent.",
    built: "LangGraph, talking to the Leasing agent over the A2A protocol.",
    example: "Turning unit 202 ends with Leasing confirming it can be toured.",
  },
];

const HANDOFF = [
  { agent: "You", dot: "bg-ink", text: "A manager starts the turn on unit 202 after the resident moves out." },
  { agent: "Facilities", dot: "bg-facilities", text: "Books a move-out inspection and a deep clean with the next free technician." },
  { agent: "Facilities", dot: "bg-facilities", text: "Marks the unit ready from the day after the last job." },
  { agent: "Facilities to Leasing", dot: "bg-facilities", text: "Sends an agent-to-agent message: unit 202 is ready for tours." },
  { agent: "Leasing", dot: "bg-leasing", text: "Checks its listings, confirms 202 is there, and can now book tours of it." },
];

const SAFETY = [
  ["Emergencies reach a person", "Gas, smoke, flooding or water near electricity is escalated to the on-call manager before anything else happens."],
  ["Fair Housing", "Questions about who lives here or who would fit in get a neutral answer. Questions about accommodations are answered normally."],
  ["Private numbers are removed", "Social Security and card numbers are stripped out before the model, the logs or a work order can see them."],
  ["Rules live in code", "No tour on a Sunday and no tour of an occupied unit, however the request is worded. The tools refuse, and the agent explains why."],
  ["Stays on topic", "Requests that have nothing to do with renting are politely turned down, and so are attempts to override the agent's instructions."],
  ["Every answer has a source", "Policy answers quote the document and section they came from. If the documents don't cover it, the agent says so."],
];

const STACK = [
  ["Interface", "Next.js, streaming each agent step as it happens"],
  ["API", "FastAPI with server-sent events"],
  ["Agents", "LangGraph workflows and a Google ADK agent"],
  ["Between agents", "A2A protocol"],
  ["Tools", "An MCP server over the property database"],
  ["Models", "Gemini through LiteLLM, with retries, fallbacks and a mock for tests"],
];

export default function Home() {
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <span className="font-display text-xl font-semibold tracking-tight">Maple Court</span>
        <nav className="flex items-center gap-6 text-sm text-ink-soft">
          <a href="#agents" className="hidden hover:text-ink sm:inline">The agents</a>
          <a href="#safety" className="hidden hover:text-ink sm:inline">Safety</a>
          <a href="#stack" className="hidden hover:text-ink sm:inline">How it&apos;s built</a>
          <Link href="/demo" className="rounded-md bg-ink px-4 py-2 font-semibold text-paper hover:bg-ink/90">
            Open the demo
          </Link>
        </nav>
      </header>

      {/* Hero: the building is the memorable element. */}
      <section className="mx-auto grid max-w-6xl items-center gap-14 px-6 pb-24 pt-10 lg:grid-cols-[1.1fr_1fr]">
        <div>
          <h1 className="font-display text-5xl font-semibold leading-[1.02] tracking-tight sm:text-6xl">
            Three AI agents run the front desk at Maple Court.
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-ink-soft">
            Maple Court is a fictional 12-unit apartment community. Prospects chat with a
            leasing agent, residents report repairs to a resident agent, and a facilities agent
            gets empty units ready to rent. The demo shows every step they take, live.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link href="/demo" className="rounded-md bg-ink px-5 py-3 font-semibold text-paper hover:bg-ink/90">
              Open the live demo
            </Link>
            <a
              href={REPO_URL}
              className="rounded-md border border-ink/20 px-5 py-3 font-semibold hover:bg-ink/5"
            >
              Read the code
            </a>
          </div>
        </div>
        <div className="flex justify-center lg:justify-end">
          <Building />
        </div>
      </section>

      <section className="border-y border-line bg-white">
        <div className="mx-auto grid max-w-6xl gap-10 px-6 py-16 md:grid-cols-[1fr_1.4fr]">
          <h2 className="font-display text-3xl font-semibold tracking-tight">What is Maple Court?</h2>
          <div className="space-y-4 text-lg leading-relaxed text-ink-soft">
            <p>
              A made-up apartment building with everything an operations team deals with: 12
              units on three floors, 8 residents, 4 technicians with open time slots, and five
              policy documents covering pets, fees, parking, amenities and leasing.
            </p>
            <p>
              The agents work against this data through real tools. When one books a technician,
              the slot is taken; when one marks a unit ready, it shows up for prospects. The
              building on this page reads the same data.
            </p>
          </div>
        </div>
      </section>

      <section id="agents" className="mx-auto max-w-6xl px-6 py-20">
        <h2 className="font-display text-3xl font-semibold tracking-tight">The agents</h2>
        <p className="mt-3 max-w-2xl text-lg text-ink-soft">
          Each one has a single job and its own tools. Two are built as fixed workflows, one lets
          the model choose its steps, and the choice was made per job.
        </p>
        <div className="mt-10 grid gap-10 md:grid-cols-3">
          {AGENTS.map((a) => (
            <article key={a.name} className={`border-l-4 ${a.color} pl-5`}>
              <h3 className="font-display text-2xl font-semibold">{a.name}</h3>
              <p className="mt-1 text-sm font-semibold text-ink-soft">For {a.serves.toLowerCase()}</p>
              <p className="mt-4 leading-relaxed text-ink-soft">{a.does}</p>
              <p className="mt-4 text-sm leading-relaxed">{a.built}</p>
              <p className="mt-4 text-sm italic leading-relaxed text-ink-soft">{a.example}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="bg-ink text-paper">
        <div className="mx-auto max-w-6xl px-6 py-20">
          <h2 className="font-display text-3xl font-semibold tracking-tight">One move-out, two agents, no hand-holding</h2>
          <p className="mt-3 max-w-2xl text-lg text-paper/70">
            The agents are built with different frameworks and still pass work to each other
            through an open protocol. This is the sequence you can trigger from the manager view.
          </p>
          <ol className="mt-12 grid gap-8 md:grid-cols-5">
            {HANDOFF.map((step, i) => (
              <li key={i} className="relative">
                <div className="flex items-center gap-3">
                  <span className="font-display text-3xl font-semibold text-paper/30">{i + 1}</span>
                  <span className={`h-2.5 w-2.5 rounded-full ${step.dot} ring-2 ring-paper/40`} />
                </div>
                <p className="mt-3 text-sm font-semibold">{step.agent}</p>
                <p className="mt-1 text-sm leading-relaxed text-paper/70">{step.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section id="safety" className="mx-auto max-w-6xl px-6 py-20">
        <h2 className="font-display text-3xl font-semibold tracking-tight">Safety is enforced, not requested</h2>
        <p className="mt-3 max-w-2xl text-lg text-ink-soft">
          Telling a model to behave is not enough. These checks run in code, before and after
          the model, and each one is covered by automated tests.
        </p>
        <dl className="mt-10 grid gap-x-12 gap-y-8 md:grid-cols-2">
          {SAFETY.map(([title, text]) => (
            <div key={title} className="border-t border-line pt-4">
              <dt className="font-semibold">{title}</dt>
              <dd className="mt-1 leading-relaxed text-ink-soft">{text}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section id="stack" className="border-t border-line bg-white">
        <div className="mx-auto grid max-w-6xl gap-10 px-6 py-20 md:grid-cols-[1fr_1.4fr]">
          <div>
            <h2 className="font-display text-3xl font-semibold tracking-tight">How it&apos;s built</h2>
            <p className="mt-3 text-lg text-ink-soft">
              From the screen down to the database, each layer has one responsibility and can
              be tested on its own.
            </p>
          </div>
          <table className="w-full text-left">
            <tbody>
              {STACK.map(([layer, what]) => (
                <tr key={layer} className="border-b border-line last:border-0">
                  <th scope="row" className="w-40 py-3 pr-4 align-top font-semibold">{layer}</th>
                  <td className="py-3 text-ink-soft">{what}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-6 py-20">
        <h2 className="font-display text-3xl font-semibold tracking-tight">Try it yourself</h2>
        <div className="mt-8 grid gap-4 md:grid-cols-3">
          <Link href="/demo?view=prospect" className="rounded-lg border border-line bg-white p-6 hover:border-leasing">
            <p className="font-semibold">Ask about renting</p>
            <p className="mt-2 text-sm leading-relaxed text-ink-soft">
              Pets, fees, available units and tours, with every policy answer cited.
            </p>
          </Link>
          <Link href="/demo?view=resident" className="rounded-lg border border-line bg-white p-6 hover:border-resident">
            <p className="font-semibold">Report a repair</p>
            <p className="mt-2 text-sm leading-relaxed text-ink-soft">
              Try an emergency and watch it get escalated before anything else.
            </p>
          </Link>
          <Link href="/demo?view=manager" className="rounded-lg border border-line bg-white p-6 hover:border-facilities">
            <p className="font-semibold">Turn a unit</p>
            <p className="mt-2 text-sm leading-relaxed text-ink-soft">
              Start a move-out turn and follow the handoff between two agents.
            </p>
          </Link>
        </div>
      </section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-8 text-sm text-ink-soft">
          <p>A portfolio project. Maple Court and everyone in it are fictional.</p>
          <a href={REPO_URL} className="font-semibold text-ink hover:underline">Source code on GitHub</a>
        </div>
      </footer>
    </div>
  );
}