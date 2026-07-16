import type { LucideIcon } from "lucide-react";
import Link from "next/link";

type ModulePlaceholderProps = {
  icon: LucideIcon;
  eyebrow: string;
  title: string;
  description: string;
  nextStep: string;
};

export function ModulePlaceholder({
  icon: Icon,
  eyebrow,
  title,
  description,
  nextStep,
}: ModulePlaceholderProps) {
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

      <section className="grid min-h-[70vh] place-items-center py-10">
        <article className="w-full max-w-2xl rounded-3xl border border-[var(--border)] bg-white p-8 shadow-xl shadow-slate-900/5">
          <span className="grid h-14 w-14 place-items-center rounded-2xl bg-blue-50 text-[var(--brand)]">
            <Icon size={26} aria-hidden="true" />
          </span>
          <p className="mt-6 text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">{eyebrow}</p>
          <h1 className="mt-3 text-4xl font-semibold tracking-[-0.045em]">{title}</h1>
          <p className="mt-5 leading-7 text-[var(--muted)]">{description}</p>
          <div className="mt-7 rounded-2xl bg-slate-50 p-5">
            <p className="text-sm font-semibold">Next development step</p>
            <p className="mt-2 text-sm leading-6 text-[var(--muted)]">{nextStep}</p>
          </div>
        </article>
      </section>
    </main>
  );
}
