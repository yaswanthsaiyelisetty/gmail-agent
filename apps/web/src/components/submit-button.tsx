import type { ComponentPropsWithoutRef } from "react";

type SubmitButtonProps = ComponentPropsWithoutRef<"button"> & {
  loading?: boolean;
  loadingText?: string;
};

export function SubmitButton({
  children,
  disabled,
  loading = false,
  loadingText = "Working...",
  className = "",
  ...props
}: SubmitButtonProps) {
  return (
    <button
      className={`inline-flex w-full items-center justify-center rounded-xl bg-[var(--brand)] px-4 py-3 font-semibold text-white shadow-lg shadow-blue-900/10 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60 ${className}`}
      disabled={loading || disabled}
      type="submit"
      {...props}
    >
      {loading ? loadingText : children}
    </button>
  );
}
