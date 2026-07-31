"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import type { FormEvent } from "react";
import { Suspense, useState } from "react";

import { AuthShell } from "@/components/auth-shell";
import { FormField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import { ApiError, confirmPasswordReset } from "@/lib/api";

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<ResetPasswordFallback />}>
      <ResetPasswordForm />
    </Suspense>
  );
}

function ResetPasswordForm() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);

    if (!token) {
      setError("This reset link is missing its security token.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);
    try {
      const response = await confirmPasswordReset({ token, password });
      setMessage(response.message);
      setPassword("");
      setConfirmPassword("");
    } catch (caughtError) {
      setError(getFriendlyError(caughtError));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <AuthShell
      description="Choose a new password for your Gmail Support Agent account."
      eyebrow="Secure reset"
      title="Set a new password"
    >
      <form className="grid gap-4" onSubmit={handleSubmit}>
        <FormField
          autoComplete="new-password"
          id="password"
          label="New password"
          minLength={8}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="At least 8 characters"
          required
          type="password"
          value={password}
        />
        <FormField
          autoComplete="new-password"
          id="confirmPassword"
          label="Confirm new password"
          minLength={8}
          onChange={(event) => setConfirmPassword(event.target.value)}
          placeholder="Repeat your new password"
          required
          type="password"
          value={confirmPassword}
        />

        {error ? <p className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}

        {message ? (
          <div className="rounded-xl bg-emerald-50 px-4 py-3 text-sm leading-6 text-emerald-800">
            <p>{message}</p>
            <Link className="mt-3 inline-flex font-semibold text-emerald-900 underline" href="/login">
              Log in with your new password
            </Link>
          </div>
        ) : null}

        <SubmitButton loading={isSubmitting} loadingText="Resetting password...">
          Reset password
        </SubmitButton>
      </form>

      <p className="mt-5 text-center text-sm text-[var(--muted)]">
        Need another link?{" "}
        <Link className="font-semibold text-[var(--brand)]" href="/forgot-password">
          Request password reset
        </Link>
      </p>
    </AuthShell>
  );
}

function ResetPasswordFallback() {
  return (
    <AuthShell
      description="Preparing your secure password reset form."
      eyebrow="Secure reset"
      title="Set a new password"
    >
      <p className="text-sm text-[var(--muted)]">Loading reset form...</p>
    </AuthShell>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not reset your password. Please check the backend server and try again.";
}
