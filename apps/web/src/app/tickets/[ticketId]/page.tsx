"use client";

import { Bot, RefreshCcw } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import {
  ApiError,
  getTicket,
  getTicketDrafts,
  processTicketWithAI,
  sendTicketReply,
  updateTicketStatus,
  type AiDraft,
  type Ticket,
} from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

const ticketStatuses = [
  "new",
  "processing",
  "draft_ready",
  "waiting_for_review",
  "sent",
  "escalated",
  "resolved",
  "closed",
  "spam",
];

export default function TicketDetailPage() {
  const router = useRouter();
  const params = useParams<{ ticketId: string }>();
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [drafts, setDrafts] = useState<AiDraft[]>([]);
  const [replyBody, setReplyBody] = useState("");
  const [aiMessage, setAiMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isUpdating, setIsUpdating] = useState(false);
  const [isProcessingAI, setIsProcessingAI] = useState(false);
  const [isSendingReply, setIsSendingReply] = useState(false);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    Promise.all([getTicket(token, params.ticketId), getTicketDrafts(token, params.ticketId)])
      .then(([ticketResponse, draftResponse]) => {
        setTicket(ticketResponse);
        setDrafts(draftResponse);
        setReplyBody(draftResponse[0]?.draft_body ?? "");
      })
      .catch(() => {
        clearAccessToken();
        router.replace("/login");
      })
      .finally(() => setIsLoading(false));
  }, [params.ticketId, router]);

  async function handleStatusChange(status: string) {
    const token = readAccessToken();
    if (!token || !ticket) {
      router.replace("/login");
      return;
    }

    setError(null);
    setIsUpdating(true);
    try {
      setTicket(await updateTicketStatus(token, ticket.id, status));
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsUpdating(false);
    }
  }

  async function handleProcessAI() {
    const token = readAccessToken();
    if (!token || !ticket) {
      router.replace("/login");
      return;
    }

    setError(null);
    setAiMessage(null);
    setIsProcessingAI(true);
    try {
      const result = await processTicketWithAI(token, ticket.id);
      setTicket(result.ticket);
      setDrafts((currentDrafts) => [result.draft, ...currentDrafts]);
      setReplyBody(result.draft.draft_body);
      setAiMessage("Gemini processing completed. Draft reply is ready for review.");
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsProcessingAI(false);
    }
  }

  async function handleSendReply() {
    const token = readAccessToken();
    if (!token || !ticket) {
      router.replace("/login");
      return;
    }
    if (!replyBody.trim()) {
      setError("Reply body cannot be empty.");
      return;
    }
    if (!window.confirm("Send this reply through Gmail in the original conversation thread?")) {
      return;
    }

    setError(null);
    setAiMessage(null);
    setIsSendingReply(true);
    try {
      await sendTicketReply(token, ticket.id, replyBody);
      setTicket({ ...ticket, status: "sent" });
      setAiMessage("Reply sent through Gmail and ticket marked as sent.");
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSendingReply(false);
    }
  }

  if (isLoading) {
    return (
      <main className="grid min-h-screen place-items-center px-6">
        <p className="rounded-2xl border border-[var(--border)] bg-white px-5 py-4 text-[var(--muted)] shadow-sm">
          Loading ticket...
        </p>
      </main>
    );
  }

  if (!ticket) {
    return (
      <main className="grid min-h-screen place-items-center px-6">
        <p className="rounded-2xl bg-red-50 px-5 py-4 text-red-700">Ticket unavailable.</p>
      </main>
    );
  }

  const latestDraft = drafts[0];

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-6 py-8 sm:px-10 lg:px-12">
      <nav className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <Link className="flex items-center gap-3 font-semibold tracking-tight" href="/dashboard">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-[var(--brand)] text-white">G</span>
          Gmail Support Agent
        </Link>
        <Link
          className="rounded-xl border border-[var(--border)] bg-white px-4 py-2.5 text-sm font-semibold shadow-sm"
          href="/tickets"
        >
          Back to tickets
        </Link>
      </nav>

      <section className="py-10">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Ticket detail</p>
        <h1 className="mt-3 text-4xl font-semibold tracking-[-0.045em]">{ticket.subject}</h1>
        <p className="mt-4 text-[var(--muted)]">
          From {ticket.sender_name ? `${ticket.sender_name} ` : ""}
          &lt;{ticket.sender_email}&gt;
        </p>
      </section>

      <section className="grid gap-6 lg:grid-cols-[1fr_18rem]">
        <article className="rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h2 className="font-semibold">Customer email</h2>
          <pre className="mt-4 whitespace-pre-wrap rounded-2xl bg-slate-50 p-5 font-sans text-sm leading-7 text-[var(--foreground)]">
            {ticket.body_text ?? ticket.snippet ?? "No readable body available."}
          </pre>
        </article>

        <aside className="rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h2 className="font-semibold">Ticket controls</h2>
          <button
            className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[var(--brand)] px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-900/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={isProcessingAI}
            onClick={() => void handleProcessAI()}
            type="button"
          >
            {isProcessingAI ? (
              <RefreshCcw className="animate-spin" size={17} aria-hidden="true" />
            ) : (
              <Bot size={17} aria-hidden="true" />
            )}
            {isProcessingAI ? "Processing..." : "Run Gemini processing"}
          </button>

          <label className="mt-5 grid gap-2 text-sm font-medium" htmlFor="ticket-status">
            Status
            <select
              className="rounded-xl border border-[var(--border)] bg-white px-4 py-3 font-normal outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
              disabled={isUpdating}
              id="ticket-status"
              onChange={(event) => void handleStatusChange(event.target.value)}
              value={ticket.status}
            >
              {ticketStatuses.map((status) => (
                <option key={status} value={status}>
                  {status.replaceAll("_", " ")}
                </option>
              ))}
            </select>
          </label>

          <dl className="mt-6 grid gap-4 text-sm">
            <div>
              <dt className="text-[var(--muted)]">Intent</dt>
              <dd className="mt-1 font-semibold">{ticket.intent ?? "Not processed yet"}</dd>
            </div>
            <div>
              <dt className="text-[var(--muted)]">Urgency</dt>
              <dd className="mt-1 font-semibold">{ticket.urgency ?? "Not processed yet"}</dd>
            </div>
            <div>
              <dt className="text-[var(--muted)]">Sentiment</dt>
              <dd className="mt-1 font-semibold">{ticket.sentiment ?? "Not processed yet"}</dd>
            </div>
            <div>
              <dt className="text-[var(--muted)]">Confidence</dt>
              <dd className="mt-1 font-semibold">
                {ticket.confidence_score === null ? "Not processed yet" : `${Math.round(ticket.confidence_score * 100)}%`}
              </dd>
            </div>
          </dl>

          {aiMessage ? (
            <p className="mt-5 rounded-xl bg-blue-50 px-4 py-3 text-sm text-[var(--brand)]">{aiMessage}</p>
          ) : null}

          {error ? <p className="mt-5 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}
        </aside>
      </section>

      <section className="mt-6 grid gap-6 lg:grid-cols-2">
        <article className="rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <h2 className="font-semibold">AI summary</h2>
          <p className="mt-4 whitespace-pre-wrap rounded-2xl bg-slate-50 p-5 text-sm leading-7 text-[var(--foreground)]">
            {ticket.ai_summary ?? "Run Gemini processing to generate a summary, intent, sentiment, urgency, and draft."}
          </p>
          {ticket.internal_note ? (
            <>
              <h3 className="mt-5 text-sm font-semibold text-[var(--muted)]">Internal note</h3>
              <p className="mt-2 rounded-2xl bg-amber-50 p-4 text-sm leading-6 text-amber-900">
                {ticket.internal_note}
              </p>
            </>
          ) : null}
        </article>

        <article className="rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-semibold">AI draft reply</h2>
            {latestDraft ? (
              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-slate-700">
                {latestDraft.model_used}
              </span>
            ) : null}
          </div>
          <label className="mt-4 grid gap-2 text-sm font-medium" htmlFor="reply-body">
            Review / edit before sending
            <textarea
              className="min-h-72 rounded-2xl border border-[var(--border)] bg-slate-50 p-5 font-sans text-sm font-normal leading-7 text-[var(--foreground)] outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
              id="reply-body"
              onChange={(event) => setReplyBody(event.target.value)}
              placeholder="No draft yet. Run Gemini processing to create one."
              value={replyBody}
            />
          </label>
          <button
            className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-slate-950 px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-slate-950/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={isSendingReply || !replyBody.trim()}
            onClick={() => void handleSendReply()}
            type="button"
          >
            {isSendingReply ? (
              <RefreshCcw className="animate-spin" size={17} aria-hidden="true" />
            ) : null}
            {isSendingReply ? "Sending..." : "Send reply through Gmail"}
          </button>
        </article>
      </section>
    </main>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not update or process this ticket. Please try again.";
}
