"use client";

import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import { AuthShell } from "@/components/auth-shell";
import { FormField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import { ApiError, createWorkspace, getCurrentUser } from "@/lib/api";
import { clearAccessToken, readAccessToken } from "@/lib/auth-storage";

const toneOptions = ["professional", "friendly", "formal", "apologetic", "simple"];

export default function WorkspacePage() {
  const router = useRouter();
  const [workspaceName, setWorkspaceName] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [brandTone, setBrandTone] = useState("professional");
  const [defaultLanguage, setDefaultLanguage] = useState("en");
  const [supportSignature, setSupportSignature] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isCheckingSession, setIsCheckingSession] = useState(true);

  useEffect(() => {
    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    getCurrentUser(token)
      .then((user) => {
        if (user.workspace_id) {
          router.replace("/dashboard");
        }
      })
      .catch(() => {
        clearAccessToken();
        router.replace("/login");
      })
      .finally(() => setIsCheckingSession(false));
  }, [router]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    const token = readAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    try {
      await createWorkspace(token, {
        name: workspaceName,
        company_name: companyName,
        brand_tone: brandTone,
        default_language: defaultLanguage,
        support_signature: supportSignature.trim() || null,
      });
      router.replace("/dashboard");
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isCheckingSession) {
    return (
      <AuthShell
        description="Checking your session before workspace setup."
        eyebrow="One moment"
        title="Preparing setup"
      >
        <p className="rounded-xl bg-blue-50 px-4 py-3 text-sm text-[var(--brand)]">Loading workspace setup...</p>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      description="These settings will later guide Gemini draft replies, support tone, and workspace-level policies."
      eyebrow="Workspace setup"
      title="Create your company workspace"
    >
      <form className="grid gap-4" onSubmit={handleSubmit}>
        <FormField
          id="workspace-name"
          label="Workspace name"
          minLength={2}
          onChange={(event) => setWorkspaceName(event.target.value)}
          placeholder="Acme Support"
          required
          value={workspaceName}
        />
        <FormField
          id="company-name"
          label="Company name"
          minLength={2}
          onChange={(event) => setCompanyName(event.target.value)}
          placeholder="Acme Store"
          required
          value={companyName}
        />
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
        <FormField
          id="default-language"
          label="Default reply language"
          maxLength={16}
          minLength={2}
          onChange={(event) => setDefaultLanguage(event.target.value)}
          placeholder="en"
          required
          value={defaultLanguage}
        />
        <label className="grid gap-2 text-sm font-medium" htmlFor="support-signature">
          Support signature
          <textarea
            className="min-h-28 rounded-xl border border-[var(--border)] bg-white px-4 py-3 font-normal outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100"
            id="support-signature"
            maxLength={2000}
            onChange={(event) => setSupportSignature(event.target.value)}
            placeholder={"Regards,\nCustomer Support Team"}
            value={supportSignature}
          />
        </label>

        {error ? <p className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}

        <SubmitButton loading={isSubmitting} loadingText="Creating workspace...">
          Create workspace
        </SubmitButton>
      </form>
    </AuthShell>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not create your workspace. Please check the backend server and try again.";
}
