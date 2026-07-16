import Link from "next/link";
import type { ReactNode } from "react";

type AuthShellProps = {
  eyebrow: string;
  title: string;
  description: string;
  children: ReactNode;
};

export function AuthShell({ eyebrow, title, description, children }: AuthShellProps) {
  return (
    <main className="grid min-h-screen place-items-center px-6 py-10">
      <section className="w-full max-w-md">
        <Link className="mb-8 inline-flex items-center gap-3 font-semibold tracking-tight" href="/">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-[var(--brand)] text-white">G</span>
          Gmail Support Agent
        </Link>

        <div className="rounded-3xl border border-[var(--border)] bg-white p-7 shadow-xl shadow-slate-900/5">
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">{eyebrow}</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-[-0.04em]">{title}</h1>
          <p className="mt-3 leading-7 text-[var(--muted)]">{description}</p>
          <div className="mt-7">{children}</div>
        </div>
      </section>
    </main>
  );
}
