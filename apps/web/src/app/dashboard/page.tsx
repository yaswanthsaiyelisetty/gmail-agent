"use client";

import { Bot, FileText, LineChart, LogOut, Mail, Settings, TicketCheck } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import type { Route } from "next";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import {
  getCurrentUser,
  getCurrentWorkspace,
  getGmailStatus,
  type GmailStatus,
  type User,
  type Workspace,
} from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

type DashboardModule = {
  icon: LucideIcon;
  title: string;
  description: string;
  href: Route;
};

const dashboardModules: DashboardModule[] = [
  {
    icon: Mail,
    title: "Gmail connection",
    description: "Connect Google OAuth and sync real Gmail support messages.",
    href: "/gmail",
  },
  {
    icon: TicketCheck,
    title: "Ticket inbox",
    description: "Turn synced emails into tracked support tickets with statuses.",
    href: "/tickets",
  },
  {
    icon: Bot,
    title: "Gemini processing",
    description: "Review AI summaries, intent, urgency, escalation flags, and draft status.",
    href: "/ai",
  },
  {
    icon: FileText,
    title: "Knowledge base",
    description: "Add FAQs and policies for grounded RAG responses.",
    href: "/knowledge",
  },
  {
    icon: LineChart,
    title: "Analytics",
    description: "Track email volume, response time, sentiment, and escalation trends.",
    href: "/analytics",
  },
  {
    icon: Settings,
    title: "Admin settings",
    description: "Manage company tone, reply language, and support signature.",
    href: "/settings",
  },
];

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [gmailStatus, setGmailStatus] = useState<GmailStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    Promise.all([getCurrentUser(token), getCurrentWorkspace(token), getGmailStatus(token)])
      .then(([currentUser, currentWorkspace, currentGmailStatus]) => {
        setUser(currentUser);
        setWorkspace(currentWorkspace);
        setGmailStatus(currentGmailStatus);
      })
      .catch(() => {
        clearAccessToken();
        setError("Your session could not be verified. Please log in again.");
        router.replace("/login");
      })
      .finally(() => setIsLoading(false));
  }, [router]);

  function handleLogout() {
    clearAccessToken();
    router.replace("/login");
  }

  if (isLoading) {
    return (
      <main className="grid min-h-screen place-items-center px-6">
        <p className="rounded-2xl border border-[var(--border)] bg-white px-5 py-4 text-[var(--muted)] shadow-sm">
          Loading dashboard...
        </p>
      </main>
    );
  }

  if (error || !user || !workspace) {
    return (
      <main className="grid min-h-screen place-items-center px-6">
        <p className="rounded-2xl bg-red-50 px-5 py-4 text-red-700">{error ?? "Dashboard unavailable."}</p>
      </main>
    );
  }

  const connectedGmail = gmailStatus?.connected
    ? (gmailStatus.gmail_email ?? "Connected")
    : "Not connected yet";

  return (
    <main className="mx-auto min-h-screen max-w-7xl px-6 py-8 sm:px-10 lg:px-12">
      <nav className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <div>
          <div className="flex items-center gap-3 font-semibold tracking-tight">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-[var(--brand)] text-white">G</span>
            Gmail Support Agent
          </div>
          <p className="mt-2 text-sm text-[var(--muted)]">
            {workspace.company_name} · {workspace.brand_tone} tone · {user.role}
          </p>
        </div>
        <button
          className="inline-flex items-center gap-2 rounded-xl border border-[var(--border)] bg-white px-4 py-2.5 text-sm font-semibold text-[var(--foreground)] shadow-sm transition hover:-translate-y-0.5"
          onClick={handleLogout}
          type="button"
        >
          <LogOut size={16} aria-hidden="true" />
          Log out
        </button>
      </nav>

      <section className="py-10">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Dashboard</p>
        <h1 className="mt-3 max-w-3xl text-4xl font-semibold tracking-[-0.045em] sm:text-5xl">
          Welcome, {user.name}. Your AI support workspace is ready.
        </h1>
        <p className="mt-5 max-w-2xl leading-7 text-[var(--muted)]">
          Connect Gmail, sync messages into tickets, process them with Gemini, ground replies with your knowledge base,
          and track support performance from the analytics dashboard.
        </p>
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        <MetricCard label="Workspace" value={workspace.name} />
        <MetricCard label="Default language" value={workspace.default_language} />
        <MetricCard label="Connected Gmail" value={connectedGmail} />
      </section>

      <section className="mt-8 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {dashboardModules.map(({ icon: Icon, title, description, href }) => (
          <Link
            key={title}
            className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
            href={href}
          >
            <span className="grid h-11 w-11 place-items-center rounded-xl bg-blue-50 text-[var(--brand)]">
              <Icon size={20} aria-hidden="true" />
            </span>
            <h2 className="mt-4 font-semibold">{title}</h2>
            <p className="mt-2 text-sm leading-6 text-[var(--muted)]">{description}</p>
            <span className="mt-4 inline-flex text-sm font-semibold text-[var(--brand)]">Open module</span>
          </Link>
        ))}
      </section>
    </main>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <article className="rounded-2xl border border-[var(--border)] bg-white p-5 shadow-sm">
      <p className="text-sm text-[var(--muted)]">{label}</p>
      <p className="mt-2 text-xl font-semibold">{value}</p>
    </article>
  );
}
