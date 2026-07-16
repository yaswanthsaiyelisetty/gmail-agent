"use client";

import { AlertTriangle, Bot, CheckCircle2, Clock, Sparkles } from "lucide-react";
import type { Route } from "next";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { getTickets, type Ticket } from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

export default function AiPage() {
  const router = useRouter();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    getTickets(token)
      .then(setTickets)
      .catch(() => {
        setError("Could not load tickets. Please check the backend and try again.");
        clearAccessToken();
        router.replace("/login");
      })
      .finally(() => setIsLoading(false));
  }, [router]);

  const stats = useMemo(() => {
    const processed = tickets.filter((ticket) => ticket.ai_summary || ticket.intent || ticket.status === "draft_ready");
    const waiting = tickets.filter((ticket) => !ticket.ai_summary && ticket.status === "new");
    const escalated = tickets.filter((ticket) => ticket.escalation_required || ticket.status === "escalated");
    const draftsReady = tickets.filter((ticket) => ticket.status === "draft_ready");
    return {
      processed: processed.length,
      waiting: waiting.length,
      escalated: escalated.length,
      draftsReady: draftsReady.length,
    };
  }, [tickets]);

  return (
    <main className="mx-auto min-h-screen max-w-7xl px-6 py-8 sm:px-10 lg:px-12">
      <nav className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <Link className="flex items-center gap-3 font-semibold tracking-tight" href="/dashboard">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-[var(--brand)] text-white">G</span>
          Gmail Support Agent
        </Link>
        <Link
          className="rounded-xl border border-[var(--border)] bg-white px-4 py-2.5 text-sm font-semibold shadow-sm"
          href="/dashboard"
        >
          Back to dashboard
        </Link>
      </nav>

      <section className="py-10">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Gemini processing</p>
        <h1 className="mt-3 text-4xl font-semibold tracking-[-0.045em] sm:text-5xl">
          AI triage and draft queue.
        </h1>
        <p className="mt-5 max-w-2xl leading-7 text-[var(--muted)]">
          Review which Gmail tickets have Gemini summaries, intent classification, urgency scoring, and draft replies.
          Open any ticket to run or regenerate AI processing.
        </p>
      </section>

      {isLoading ? (
        <Panel>
          <p className="text-[var(--muted)]">Loading AI queue...</p>
        </Panel>
      ) : error ? (
        <section className="rounded-2xl bg-red-50 p-5 text-red-700">{error}</section>
      ) : (
        <>
          <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <MetricCard icon={Sparkles} label="Processed" value={stats.processed} />
            <MetricCard icon={Clock} label="Waiting" value={stats.waiting} />
            <MetricCard icon={CheckCircle2} label="Drafts ready" value={stats.draftsReady} />
            <MetricCard icon={AlertTriangle} label="Escalated" value={stats.escalated} />
          </section>

          <section className="mt-8 grid gap-4">
            {tickets.length === 0 ? (
              <Panel>
                <div className="grid min-h-56 place-items-center text-center">
                  <div>
                    <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-blue-50 text-[var(--brand)]">
                      <Bot size={26} aria-hidden="true" />
                    </span>
                    <h2 className="mt-5 text-2xl font-semibold">No tickets to process yet</h2>
                    <p className="mt-2 text-[var(--muted)]">Sync Gmail first, then run Gemini processing on tickets.</p>
                  </div>
                </div>
              </Panel>
            ) : (
              tickets.map((ticket) => <TicketAiCard key={ticket.id} ticket={ticket} />)
            )}
          </section>
        </>
      )}
    </main>
  );
}

function TicketAiCard({ ticket }: { ticket: Ticket }) {
  return (
    <Link
      className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
      href={`/tickets/${ticket.id}` as Route}
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="max-w-3xl">
          <p className="text-sm text-[var(--muted)]">{ticket.customer_email}</p>
          <h2 className="mt-1 text-xl font-semibold">{ticket.subject}</h2>
          <p className="mt-2 line-clamp-2 text-sm leading-6 text-[var(--muted)]">
            {ticket.ai_summary ?? ticket.snippet ?? "No AI summary yet. Open this ticket to process it with Gemini."}
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Pill label={ticket.intent ?? "intent pending"} tone="blue" />
            <Pill label={ticket.sentiment ?? "sentiment pending"} tone="slate" />
            <Pill label={ticket.urgency ?? "urgency pending"} tone={ticket.urgency === "critical" ? "red" : "slate"} />
          </div>
        </div>
        <div className="grid gap-2 text-right">
          <StatusBadge status={ticket.status} />
          {ticket.escalation_required ? <span className="text-xs font-semibold text-red-600">Escalation required</span> : null}
        </div>
      </div>
    </Link>
  );
}

function MetricCard({
  icon: Icon,
  label,
  value,
}: {
  icon: typeof Bot;
  label: string;
  value: number;
}) {
  return (
    <article className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
      <span className="grid h-11 w-11 place-items-center rounded-xl bg-blue-50 text-[var(--brand)]">
        <Icon size={20} aria-hidden="true" />
      </span>
      <p className="mt-4 text-sm text-[var(--muted)]">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{value}</p>
    </article>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return <section className="rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm">{children}</section>;
}

function StatusBadge({ status }: { status: string }) {
  return (
    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-slate-700">
      {status.replaceAll("_", " ")}
    </span>
  );
}

function Pill({ label, tone }: { label: string; tone: "blue" | "red" | "slate" }) {
  const className =
    tone === "red"
      ? "bg-red-50 text-red-700"
      : tone === "blue"
        ? "bg-blue-50 text-[var(--brand)]"
        : "bg-slate-100 text-slate-700";
  return <span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${className}`}>{label}</span>;
}
