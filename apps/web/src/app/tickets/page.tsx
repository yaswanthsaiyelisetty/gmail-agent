"use client";

import { RefreshCcw, TicketCheck } from "lucide-react";
import type { Route } from "next";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { ApiError, getTickets, syncGmail, type GmailSyncResponse, type Ticket } from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

export default function TicketsPage() {
  const router = useRouter();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [syncResult, setSyncResult] = useState<GmailSyncResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSyncing, setIsSyncing] = useState(false);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    getTickets(token)
      .then(setTickets)
      .catch(() => {
        clearAccessToken();
        router.replace("/login");
      })
      .finally(() => setIsLoading(false));
  }, [router]);

  async function refreshTickets(token: string) {
    setTickets(await getTickets(token));
  }

  async function handleSync() {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    setError(null);
    setSyncResult(null);
    setIsSyncing(true);
    try {
      const result = await syncGmail(token);
      setSyncResult(result);
      await refreshTickets(token);
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSyncing(false);
    }
  }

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

      <section className="flex flex-wrap items-end justify-between gap-5 py-10">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Ticket inbox</p>
          <h1 className="mt-3 text-4xl font-semibold tracking-[-0.045em] sm:text-5xl">
            Gmail emails become tickets here.
          </h1>
          <p className="mt-5 max-w-2xl leading-7 text-[var(--muted)]">
            Sync recent Gmail inbox messages, store them safely, and create support tickets for human review.
          </p>
        </div>
        <button
          className="inline-flex items-center gap-2 rounded-xl bg-[var(--brand)] px-5 py-3 font-semibold text-white shadow-lg shadow-blue-900/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
          disabled={isSyncing}
          onClick={handleSync}
          type="button"
        >
          <RefreshCcw className={isSyncing ? "animate-spin" : ""} size={18} aria-hidden="true" />
          {isSyncing ? "Syncing..." : "Sync Gmail"}
        </button>
      </section>

      {syncResult ? (
        <section className="mb-6 rounded-2xl border border-blue-100 bg-blue-50 p-5 text-sm text-[var(--brand)]">
          Sync complete: fetched {syncResult.fetched}, created {syncResult.created_tickets} tickets, skipped{" "}
          {syncResult.skipped_existing} existing messages.
        </section>
      ) : null}

      {error ? <section className="mb-6 rounded-2xl bg-red-50 p-5 text-sm text-red-700">{error}</section> : null}

      {isLoading ? (
        <p className="rounded-2xl border border-[var(--border)] bg-white p-5 text-[var(--muted)]">Loading tickets...</p>
      ) : tickets.length === 0 ? (
        <section className="grid min-h-80 place-items-center rounded-3xl border border-dashed border-[var(--border)] bg-white p-8 text-center">
          <div>
            <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-blue-50 text-[var(--brand)]">
              <TicketCheck size={26} aria-hidden="true" />
            </span>
            <h2 className="mt-5 text-2xl font-semibold">No tickets yet</h2>
            <p className="mt-2 max-w-md text-[var(--muted)]">
              Click “Sync Gmail” to fetch recent inbox messages and create your first support tickets.
            </p>
          </div>
        </section>
      ) : (
        <section className="grid gap-4">
          {tickets.map((ticket) => (
            <Link
              key={ticket.id}
              className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
              href={`/tickets/${ticket.id}` as Route}
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <p className="text-sm text-[var(--muted)]">{ticket.sender_email}</p>
                  <h2 className="mt-1 text-xl font-semibold">{ticket.subject}</h2>
                  <p className="mt-2 line-clamp-2 text-sm leading-6 text-[var(--muted)]">
                    {ticket.snippet ?? ticket.body_text ?? "No preview available."}
                  </p>
                </div>
                <StatusBadge status={ticket.status} />
              </div>
            </Link>
          ))}
        </section>
      )}
    </main>
  );
}

function StatusBadge({ status }: { status: string }) {
  return (
    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-slate-700">
      {status.replaceAll("_", " ")}
    </span>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not sync Gmail or load tickets. Please check the backend and try again.";
}
