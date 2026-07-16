"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { MailCheck, PlugZap, ShieldCheck, Unplug } from "lucide-react";

import {
  ApiError,
  disconnectGmail,
  getCurrentUser,
  getGmailConnectUrl,
  getGmailStatus,
  type GmailStatus,
} from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

export default function GmailPage() {
  const router = useRouter();
  const [gmailStatus, setGmailStatus] = useState<GmailStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isConnecting, setIsConnecting] = useState(false);
  const [isDisconnecting, setIsDisconnecting] = useState(false);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    getCurrentUser(token)
      .then((user) => {
        if (!user.workspace_id) {
          router.replace("/workspace");
          return null;
        }
        return getGmailStatus(token);
      })
      .then((status) => {
        if (status) {
          setGmailStatus(status);
        }
      })
      .catch(() => {
        clearAccessToken();
        router.replace("/login");
      })
      .finally(() => setIsLoading(false));
  }, [router]);

  async function handleConnect() {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    setError(null);
    setIsConnecting(true);
    try {
      const response = await getGmailConnectUrl(token);
      window.location.href = response.authorization_url;
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
      setIsConnecting(false);
    }
  }

  async function handleDisconnect() {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    setError(null);
    setIsDisconnecting(true);
    try {
      setGmailStatus(await disconnectGmail(token));
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsDisconnecting(false);
    }
  }

  if (isLoading) {
    return (
      <main className="grid min-h-screen place-items-center px-6">
        <p className="rounded-2xl border border-[var(--border)] bg-white px-5 py-4 text-[var(--muted)] shadow-sm">
          Checking Gmail connection...
        </p>
      </main>
    );
  }

  return (
    <main className="mx-auto min-h-screen max-w-5xl px-6 py-8 sm:px-10 lg:px-12">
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

      <section className="grid gap-8 py-10 lg:grid-cols-[0.95fr_1.05fr]">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Gmail connection</p>
          <h1 className="mt-3 text-4xl font-semibold tracking-[-0.045em] sm:text-5xl">
            Connect the support Gmail inbox.
          </h1>
          <p className="mt-5 leading-7 text-[var(--muted)]">
            This authorizes the backend to read support emails and later send approved replies in the same Gmail
            conversation thread.
          </p>

          <div className="mt-7 grid gap-3">
            <SecurityPoint text="Tokens are stored only on the backend." />
            <SecurityPoint text="The frontend never receives Gmail access or refresh tokens." />
            <SecurityPoint text="Replies will still require human approval before sending." />
          </div>
        </div>

        <section className="rounded-3xl border border-[var(--border)] bg-white p-7 shadow-xl shadow-slate-900/5">
          <div className="flex items-start gap-4">
            <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-blue-50 text-[var(--brand)]">
              <MailCheck size={24} aria-hidden="true" />
            </span>
            <div>
              <h2 className="text-xl font-semibold">Connection status</h2>
              <p className="mt-2 text-sm leading-6 text-[var(--muted)]">
                {gmailStatus?.connected
                  ? "Your Gmail account is connected and ready for the next email sync module."
                  : "No Gmail account is connected yet."}
              </p>
            </div>
          </div>

          <div className="mt-6 rounded-2xl bg-slate-50 p-5">
            <p className="text-sm text-[var(--muted)]">Gmail account</p>
            <p className="mt-2 text-lg font-semibold">{gmailStatus?.gmail_email ?? "Not connected"}</p>
          </div>

          {error ? <p className="mt-4 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}

          <div className="mt-6 grid gap-3 sm:grid-cols-2">
            <button
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--brand)] px-4 py-3 font-semibold text-white shadow-lg shadow-blue-900/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={isConnecting}
              onClick={handleConnect}
              type="button"
            >
              <PlugZap size={18} aria-hidden="true" />
              {gmailStatus?.connected ? "Reconnect Gmail" : isConnecting ? "Opening Google..." : "Connect Gmail"}
            </button>

            <button
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-[var(--border)] bg-white px-4 py-3 font-semibold text-[var(--foreground)] shadow-sm transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={!gmailStatus?.connected || isDisconnecting}
              onClick={handleDisconnect}
              type="button"
            >
              <Unplug size={18} aria-hidden="true" />
              {isDisconnecting ? "Disconnecting..." : "Disconnect"}
            </button>
          </div>
        </section>
      </section>
    </main>
  );
}

function SecurityPoint({ text }: { text: string }) {
  return (
    <div className="flex gap-3 rounded-2xl border border-[var(--border)] bg-white p-4 shadow-sm">
      <ShieldCheck className="mt-0.5 shrink-0 text-[var(--brand)]" size={18} aria-hidden="true" />
      <p className="text-sm leading-6 text-[var(--muted)]">{text}</p>
    </div>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not start Gmail connection. Check Google OAuth settings and try again.";
}
