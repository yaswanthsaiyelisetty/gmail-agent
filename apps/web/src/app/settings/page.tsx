"use client";

import { Save, Settings } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import { ApiError, getCurrentWorkspace, updateCurrentWorkspace, type Workspace } from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

const toneOptions = ["professional", "friendly", "formal", "apologetic", "simple"];

export default function SettingsPage() {
  const router = useRouter();
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [workspaceName, setWorkspaceName] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [brandTone, setBrandTone] = useState("professional");
  const [defaultLanguage, setDefaultLanguage] = useState("en");
  const [supportSignature, setSupportSignature] = useState("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    getCurrentWorkspace(token)
      .then((currentWorkspace) => {
        setWorkspace(currentWorkspace);
        setWorkspaceName(currentWorkspace.name);
        setCompanyName(currentWorkspace.company_name);
        setBrandTone(currentWorkspace.brand_tone);
        setDefaultLanguage(currentWorkspace.default_language);
        setSupportSignature(currentWorkspace.support_signature ?? "");
      })
      .catch(() => {
        clearAccessToken();
        router.replace("/login");
      })
      .finally(() => setIsLoading(false));
  }, [router]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setStatusMessage(null);
    setIsSaving(true);

    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    try {
      const updatedWorkspace = await updateCurrentWorkspace(token, {
        name: workspaceName,
        company_name: companyName,
        brand_tone: brandTone,
        default_language: defaultLanguage,
        support_signature: supportSignature.trim() || null,
      });
      setWorkspace(updatedWorkspace);
      setStatusMessage("Settings saved. Gemini will use the updated tone and signature for new drafts.");
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSaving(false);
    }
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

      <section className="py-10">
        <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[var(--brand)]">Admin settings</p>
        <h1 className="mt-3 text-4xl font-semibold tracking-[-0.045em] sm:text-5xl">
          Configure workspace behavior.
        </h1>
        <p className="mt-5 max-w-2xl leading-7 text-[var(--muted)]">
          These settings guide Gemini draft style, default language, and the support signature shown in replies.
        </p>
      </section>

      {isLoading ? (
        <Panel>
          <p className="text-[var(--muted)]">Loading settings...</p>
        </Panel>
      ) : (
        <form className="grid gap-6 rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm" onSubmit={handleSubmit}>
          <div className="flex items-start gap-4">
            <span className="grid h-12 w-12 place-items-center rounded-2xl bg-blue-50 text-[var(--brand)]">
              <Settings size={22} aria-hidden="true" />
            </span>
            <div>
              <h2 className="text-xl font-semibold">{workspace?.company_name ?? "Workspace settings"}</h2>
              <p className="mt-1 text-sm text-[var(--muted)]">Workspace ID: {workspace?.id}</p>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <TextField
              id="workspace-name"
              label="Workspace name"
              minLength={2}
              onChange={setWorkspaceName}
              value={workspaceName}
            />
            <TextField
              id="company-name"
              label="Company name"
              minLength={2}
              onChange={setCompanyName}
              value={companyName}
            />
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <label className="grid gap-2 text-sm font-medium" htmlFor="brand-tone">
              Brand tone
              <select
                className="rounded-xl border border-[var(--border)] bg-white px-4 py-3 font-normal outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
                id="brand-tone"
                onChange={(event) => setBrandTone(event.target.value)}
                value={brandTone}
              >
                {toneOptions.map((tone) => (
                  <option key={tone} value={tone}>
                    {tone}
                  </option>
                ))}
              </select>
            </label>
            <TextField
              id="default-language"
              label="Default reply language"
              maxLength={16}
              minLength={2}
              onChange={setDefaultLanguage}
              value={defaultLanguage}
            />
          </div>

          <label className="grid gap-2 text-sm font-medium" htmlFor="support-signature">
            Support signature
            <textarea
              className="min-h-36 rounded-xl border border-[var(--border)] bg-white px-4 py-3 font-normal outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
              id="support-signature"
              maxLength={2000}
              onChange={(event) => setSupportSignature(event.target.value)}
              placeholder={"Regards,\nCustomer Support Team"}
              value={supportSignature}
            />
          </label>

          {statusMessage ? (
            <p className="rounded-xl bg-green-50 px-4 py-3 text-sm text-green-700">{statusMessage}</p>
          ) : null}
          {error ? <p className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}

          <button
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--brand)] px-5 py-3 font-semibold text-white shadow-lg shadow-blue-900/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={isSaving}
            type="submit"
          >
            <Save className={isSaving ? "animate-pulse" : ""} size={18} aria-hidden="true" />
            {isSaving ? "Saving..." : "Save settings"}
          </button>
        </form>
      )}
    </main>
  );
}

function Panel({ children }: { children: React.ReactNode }) {
  return <section className="rounded-3xl border border-[var(--border)] bg-white p-6 shadow-sm">{children}</section>;
}

function TextField({
  id,
  label,
  maxLength,
  minLength,
  onChange,
  value,
}: {
  id: string;
  label: string;
  maxLength?: number;
  minLength?: number;
  onChange: (value: string) => void;
  value: string;
}) {
  return (
    <label className="grid gap-2 text-sm font-medium" htmlFor={id}>
      {label}
      <input
        className="rounded-xl border border-[var(--border)] bg-white px-4 py-3 font-normal outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
        id={id}
        maxLength={maxLength}
        minLength={minLength}
        onChange={(event) => onChange(event.target.value)}
        required
        value={value}
      />
    </label>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not save settings. Please check the backend server and try again.";
}
