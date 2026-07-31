"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { useState } from "react";

import { AuthShell } from "@/components/auth-shell";
import { FormField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import { ApiError, login } from "@/lib/api";
import { saveAccessToken } from "@/lib/auth-storage";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      const session = await login({ email, password });
      saveAccessToken(session.access_token);
      router.replace(session.user.workspace_id ? "/dashboard" : "/workspace");
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthShell
      description="Log in to review tickets, drafts, workspace settings, and upcoming Gmail connection steps."
      eyebrow="Welcome back"
      title="Log in to your dashboard"
    >
      <form className="grid gap-4" onSubmit={handleSubmit}>
        <FormField
          autoComplete="email"
          id="email"
          label="Email"
          onChange={(event) => setEmail(event.target.value)}
          placeholder="you@company.com"
          required
          type="email"
          value={email}
        />
        <FormField
          autoComplete="current-password"
          id="password"
          label="Password"
          onChange={(event) => setPassword(event.target.value)}
          placeholder="Your password"
          required
          type="password"
          value={password}
        />
        <div className="-mt-2 text-right text-sm">
          <Link className="font-semibold text-[var(--brand)]" href="/forgot-password">
            Forgot password?
          </Link>
        </div>

        {error ? <p className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}

        <SubmitButton loading={isSubmitting} loadingText="Logging in...">
          Log in
        </SubmitButton>
      </form>

      <p className="mt-5 text-center text-sm text-[var(--muted)]">
        New here?{" "}
        <Link className="font-semibold text-[var(--brand)]" href="/signup">
          Create an account
        </Link>
      </p>
    </AuthShell>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not log in. Please check the backend server and try again.";
}
