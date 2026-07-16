import type { ComponentPropsWithoutRef } from "react";

type FormFieldProps = ComponentPropsWithoutRef<"input"> & {
  label: string;
};

export function FormField({ label, id, className = "", ...props }: FormFieldProps) {
  return (
    <label className="grid gap-2 text-sm font-medium" htmlFor={id}>
      {label}
      <input
        className={`rounded-xl border border-[var(--border)] bg-white px-4 py-3 font-normal outline-none transition focus:border-[var(--brand)] focus:ring-4 focus:ring-blue-100 ${className}`}
        id={id}
        {...props}
      />
    </label>
  );
}
