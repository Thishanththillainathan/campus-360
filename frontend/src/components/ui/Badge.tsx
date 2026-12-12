import type { ReactNode } from "react";

type Tone = "neutral" | "primary" | "warning" | "danger" | "locked";

interface BadgeProps {
  tone?: Tone;
  children: ReactNode;
  className?: string;
}

const TONE_CLASSES: Record<Tone, string> = {
  neutral: "bg-surface text-muted border-border",
  primary: "bg-primary-soft text-primary border-primary/20",
  warning: "bg-bg text-warning border-warning/30",
  danger: "bg-bg text-danger border-danger/30",
  locked: "bg-surface text-locked border-border",
};

export function Badge({ tone = "neutral", children, className = "" }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${TONE_CLASSES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
