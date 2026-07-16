"use client";

import { AlertTriangle, BarChart3, Clock, LineChartIcon, Mail, TicketCheck } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  getAnalyticsOverview,
  getEmailVolumeAnalytics,
  getEscalationAnalytics,
  getIntentAnalytics,
  getResponseTimeAnalytics,
  getSentimentAnalytics,
  getStatusAnalytics,
  getUrgencyAnalytics,
  type AnalyticsBucket,
  type AnalyticsOverview,
  type AnalyticsTimePoint,
  type EscalationAnalytics,
  type ResponseTimePoint,
} from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

const COLORS = ["#3157d8", "#16a34a", "#f97316", "#dc2626", "#7c3aed", "#0f172a", "#0891b2"];

type AnalyticsData = {
  overview: AnalyticsOverview;
  volume: AnalyticsTimePoint[];
  intents: AnalyticsBucket[];
  sentiment: AnalyticsBucket[];
  statuses: AnalyticsBucket[];
  urgency: AnalyticsBucket[];
  responseTime: ResponseTimePoint[];
  escalations: EscalationAnalytics;
};

export default function AnalyticsPage() {
  const router = useRouter();
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    Promise.all([
      getAnalyticsOverview(token),
      getEmailVolumeAnalytics(token),
      getIntentAnalytics(token),
      getSentimentAnalytics(token),
      getStatusAnalytics(token),
      getUrgencyAnalytics(token),
      getResponseTimeAnalytics(token),
      getEscalationAnalytics(token),
    ])
      .then(([overview, volume, intents, sentiment, statuses, urgency, responseTime, escalations]) => {
        setData({ overview, volume, intents, sentiment, statuses, urgency, responseTime, escalations });
      })
      .catch(() => {
        setError("Could not load analytics. Please make sure the backend is running and your session is valid.");
        clearAccessToken();
        router.replace("/login");
      })
      .finally(() => setIsLoading(false));
  }, [router]);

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
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Analytics</p>
        <h1 className="mt-3 text-4xl font-semibold tracking-[-0.045em] sm:text-5xl">
          Support performance in one view.
        </h1>
        <p className="mt-5 max-w-2xl leading-7 text-[var(--muted)]">
          Track Gmail volume, ticket health, customer sentiment, AI usage, response time, and escalations from live
          workspace data.
        </p>
      </section>

      {isLoading ? (
        <Panel>
          <p className="text-[var(--muted)]">Loading analytics...</p>
        </Panel>
      ) : error || !data ? (
        <section className="rounded-2xl bg-red-50 p-5 text-red-700">{error ?? "Analytics unavailable."}</section>
      ) : (
        <AnalyticsContent data={data} />
      )}
    </main>
  );
}

function AnalyticsContent({ data }: { data: AnalyticsData }) {
  const overview = data.overview;
  return (
    <>
      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard icon={Mail} label="Emails synced" value={overview.total_emails_synced} />
        <MetricCard icon={TicketCheck} label="Total tickets" value={overview.total_tickets} />
        <MetricCard icon={BarChart3} label="Drafts ready" value={overview.drafts_ready} />
        <MetricCard icon={AlertTriangle} label="Escalated" value={overview.escalated_tickets} />
        <MetricCard icon={TicketCheck} label="Pending review" value={overview.pending_review} />
        <MetricCard icon={Mail} label="Sent replies" value={overview.sent_replies} />
        <MetricCard icon={Clock} label="Avg response time" value={formatMinutes(overview.average_response_time_minutes)} />
        <MetricCard icon={LineChartIcon} label="AI confidence" value={formatPercent(overview.ai_confidence_average)} />
      </section>

      <section className="mt-8 grid gap-6 xl:grid-cols-2">
        <ChartPanel title="Email volume" description="Synced Gmail messages over the last 14 days.">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={formatDateSeries(data.volume)}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="label" tickLine={false} axisLine={false} />
              <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
              <Tooltip />
              <Bar dataKey="count" fill="#3157d8" radius={[8, 8, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartPanel>

        <ChartPanel title="Intent distribution" description="Most common AI-classified customer issues.">
          {data.intents.length > 0 ? <PieDistribution buckets={data.intents} /> : <EmptyChart message="No intents yet." />}
        </ChartPanel>

        <ChartPanel title="Ticket status" description="Operational queue state across all tickets.">
          <BucketBars buckets={data.statuses} emptyMessage="No tickets yet." />
        </ChartPanel>

        <ChartPanel title="Sentiment" description="Customer emotion detected by Gemini.">
          <BucketBars buckets={data.sentiment} emptyMessage="No sentiment data yet." />
        </ChartPanel>

        <ChartPanel title="Urgency" description="Priority spread across processed tickets.">
          <BucketBars buckets={data.urgency} emptyMessage="No urgency data yet." />
        </ChartPanel>

        <ChartPanel title="Response time" description="Average minutes from received email to sent reply.">
          {data.responseTime.length > 0 ? (
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={formatResponseSeries(data.responseTime)}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" tickLine={false} axisLine={false} />
                <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
                <Tooltip />
                <Line type="monotone" dataKey="average_minutes" stroke="#3157d8" strokeWidth={3} dot />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <EmptyChart message="No sent replies yet." />
          )}
        </ChartPanel>
      </section>

      <section className="mt-6 grid gap-6 lg:grid-cols-[1fr_1.2fr]">
        <Panel>
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Escalations</p>
          <h2 className="mt-3 text-3xl font-semibold tracking-[-0.04em]">{data.escalations.total} risky tickets</h2>
          <p className="mt-2 text-sm text-[var(--muted)]">
            {data.escalations.critical_or_high} are high or critical urgency.
          </p>
        </Panel>
        <Panel>
          <h2 className="font-semibold">Escalation reasons</h2>
          <div className="mt-4 grid gap-3">
            {data.escalations.reasons.length > 0 ? (
              data.escalations.reasons.map((reason) => (
                <BucketRow bucket={reason} key={reason.label} />
              ))
            ) : (
              <p className="text-sm text-[var(--muted)]">No escalation reasons recorded yet.</p>
            )}
          </div>
        </Panel>
      </section>
    </>
  );
}

function MetricCard({
  icon: Icon,
  label,
  value,
}: {
  icon: typeof Mail;
  label: string;
  value: number | string;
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

function ChartPanel({
  children,
  description,
  title,
}: {
  children: React.ReactNode;
  description: string;
  title: string;
}) {
  return (
    <Panel>
      <div className="mb-5">
        <h2 className="font-semibold">{title}</h2>
        <p className="mt-1 text-sm text-[var(--muted)]">{description}</p>
      </div>
      {children}
    </Panel>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return <section className="rounded-3xl border border-[var(--border)] bg-white p-5 shadow-sm">{children}</section>;
}

function BucketBars({ buckets, emptyMessage }: { buckets: AnalyticsBucket[]; emptyMessage: string }) {
  if (buckets.length === 0) {
    return <EmptyChart message={emptyMessage} />;
  }
  return (
    <div className="grid gap-3">
      {buckets.map((bucket) => (
        <BucketRow bucket={bucket} key={bucket.label} />
      ))}
    </div>
  );
}

function BucketRow({ bucket }: { bucket: AnalyticsBucket }) {
  return (
    <div>
      <div className="flex items-center justify-between gap-3 text-sm">
        <span className="font-medium capitalize">{formatLabel(bucket.label)}</span>
        <span className="text-[var(--muted)]">
          {bucket.count} · {bucket.percentage}%
        </span>
      </div>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-100">
        <div className="h-full rounded-full bg-[var(--brand)]" style={{ width: `${bucket.percentage}%` }} />
      </div>
    </div>
  );
}

function PieDistribution({ buckets }: { buckets: AnalyticsBucket[] }) {
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_0.9fr]">
      <ResponsiveContainer width="100%" height={280}>
        <PieChart>
          <Pie data={buckets} dataKey="count" innerRadius={65} outerRadius={105} paddingAngle={2}>
            {buckets.map((bucket, index) => (
              <Cell fill={COLORS[index % COLORS.length]} key={bucket.label} />
            ))}
          </Pie>
          <Tooltip />
        </PieChart>
      </ResponsiveContainer>
      <div className="grid content-center gap-3">
        {buckets.map((bucket, index) => (
          <div className="flex items-center gap-2 text-sm" key={bucket.label}>
            <span className="h-3 w-3 rounded-full" style={{ backgroundColor: COLORS[index % COLORS.length] }} />
            <span className="flex-1 capitalize">{formatLabel(bucket.label)}</span>
            <span className="text-[var(--muted)]">{bucket.count}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function EmptyChart({ message }: { message: string }) {
  return (
    <div className="grid min-h-64 place-items-center rounded-2xl border border-dashed border-[var(--border)] bg-slate-50 text-sm text-[var(--muted)]">
      {message}
    </div>
  );
}

function formatDateSeries(points: AnalyticsTimePoint[]) {
  return points.map((point) => ({
    ...point,
    label: new Date(point.date).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
  }));
}

function formatResponseSeries(points: ResponseTimePoint[]) {
  return points.map((point) => ({
    ...point,
    label: new Date(point.date).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
  }));
}

function formatLabel(label: string) {
  return label.replaceAll("_", " ");
}

function formatMinutes(value: number | null) {
  if (value === null) {
    return "—";
  }
  return `${Math.round(value)} min`;
}

function formatPercent(value: number | null) {
  if (value === null) {
    return "—";
  }
  return `${Math.round(value * 100)}%`;
}
