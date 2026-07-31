"use client";

import Link from "next/link";
import type { FormEvent } from "react";
import { useState } from "react";

import { AuthShell } from "@/components/auth-shell";
import { FormField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import { ApiError, requestPasswordReset } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [resetUrl, setResetUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setResetUrl(null);
    setIsSubmitting(true);

    try {
      const response = await requestPasswordReset({ email });
      setMessage(response.message);
      setResetUrl(response.reset_url);
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthShell
      description="Enter your account email. If the account exists, you will receive a secure one-time reset link."
      eyebrow="Password help"
      title="Reset your password"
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

        {error ? <p className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}

        {message ? (
          <div className="rounded-xl bg-emerald-50 px-4 py-3 text-sm leading-6 text-emerald-800">
            <p>{message}</p>
            {resetUrl ? (
              <a className="mt-3 inline-flex font-semibold text-emerald-900 underline" href={resetUrl}>
                Open reset password link
              </a>
            ) : null}
          </div>
        ) : null}

        <SubmitButton loading={isSubmitting} loadingText="Preparing reset link...">
          Send reset link
        </SubmitButton>
      </form>

      <p className="mt-5 text-center text-sm text-[var(--muted)]">
        Remembered your password?{" "}
        <Link className="font-semibold text-[var(--brand)]" href="/login">
          Back to login
        </Link>
      </p>
    </AuthShell>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not request a reset link. Please check the backend server and try again.";
}
