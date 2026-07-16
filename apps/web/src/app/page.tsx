import Link from "next/link";

import { ArrowRight, BookOpenCheck, MailCheck, ShieldCheck, Sparkles } from "lucide-react";

const capabilities = [
  {
    icon: MailCheck,
    title: "Gmail-native ticketing",
    description: "Synchronize support conversations and keep approved replies in the original Gmail thread.",
  },
  {
    icon: Sparkles,
    title: "Gemini-assisted review",
    description: "Classify urgency and intent, then prepare a professional draft for a human agent.",
  },
  {
    icon: BookOpenCheck,
    title: "Grounded in company policy",
    description: "Retrieve approved knowledge with pgvector and surface the sources used by each draft.",
  },
  {
    icon: ShieldCheck,
    title: "Human control by design",
    description: "Escalate risky or unsupported requests. AI-generated customer replies are never auto-sent.",
  },
];

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen max-w-6xl flex-col px-6 py-8 sm:px-10 lg:px-12">
      <nav className="flex items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <div className="flex items-center gap-3 font-semibold tracking-tight">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-[var(--brand)] text-white">G</span>
          Gmail Support Agent
        </div>
        <div className="flex items-center gap-3">
          <Link
            className="text-sm font-semibold text-[var(--muted)] transition hover:text-[var(--foreground)]"
            href="/login"
          >
            Log in
          </Link>
          <Link className="rounded-full bg-[var(--brand)] px-4 py-2 text-sm font-semibold text-white" href="/signup">
            Sign up
          </Link>
        </div>
      </nav>

      <section className="grid flex-1 items-center gap-12 py-20 lg:grid-cols-[1.15fr_0.85fr]">
        <div>
          <p className="mb-5 text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">
            Gmail · Gemini · Azure
          </p>
          <h1 className="max-w-3xl text-5xl font-semibold leading-[1.04] tracking-[-0.045em] sm:text-6xl">
            Customer support that moves quickly without losing human judgment.
          </h1>
          <p className="mt-7 max-w-2xl text-lg leading-8 text-[var(--muted)]">
            Turn Gmail conversations into prioritized tickets, grounded draft replies, and a clear review workflow for
            your support team.
          </p>
          <Link
            className="mt-9 inline-flex items-center gap-2 rounded-xl bg-[var(--brand)] px-5 py-3 font-medium text-white shadow-lg shadow-blue-900/10 transition hover:-translate-y-0.5"
            href="/signup"
          >
            Start with signup <ArrowRight size={18} aria-hidden="true" />
          </Link>
        </div>

        <div className="grid gap-4">
          {capabilities.map(({ icon: Icon, title, description }) => (
            <article key={title} className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
              <div className="flex gap-4">
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-blue-50 text-[var(--brand)]">
                  <Icon size={20} aria-hidden="true" />
                </span>
                <div>
                  <h2 className="font-semibold">{title}</h2>
                  <p className="mt-1 text-sm leading-6 text-[var(--muted)]">{description}</p>
                </div>
              </div>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
