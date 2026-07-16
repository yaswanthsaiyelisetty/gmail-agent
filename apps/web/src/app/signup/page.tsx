"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { useState } from "react";

import { AuthShell } from "@/components/auth-shell";
import { FormField } from "@/components/form-field";
import { SubmitButton } from "@/components/submit-button";
import { ApiError, login, register } from "@/lib/api";
import { saveAccessToken } from "@/lib/auth-storage";

export default function SignupPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      await register({ name, email, password });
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
      description="Create your admin account first. In the next step you will create your company workspace."
      eyebrow="Create account"
      title="Start your support workspace"
    >
      <form className="grid gap-4" onSubmit={handleSubmit}>
        <FormField
          autoComplete="name"
          id="name"
          label="Full name"
          minLength={2}
          onChange={(event) => setName(event.target.value)}
          placeholder="Yaswanth"
          required
          value={name}
        />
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
          autoComplete="new-password"
          id="password"
          label="Password"
          minLength={8}
          onChange={(event) => setPassword(event.target.value)}
          placeholder="At least 8 characters"
          required
          type="password"
          value={password}
        />

        {error ? <p className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}

        <SubmitButton loading={isSubmitting} loadingText="Creating account...">
          Create account
        </SubmitButton>
      </form>

      <p className="mt-5 text-center text-sm text-[var(--muted)]">
        Already have an account?{" "}
        <Link className="font-semibold text-[var(--brand)]" href="/login">
          Log in
        </Link>
      </p>
    </AuthShell>
  );
}

function getFriendlyError(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  return "Could not create your account. Please check the backend server and try again.";
}
