import { Info } from "lucide-react";

export function DisclaimerBadge({ text }: { text?: string }) {
  return (
    <p className="inline-flex items-start gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-xs text-muted">
      <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" aria-hidden="true" />
      <span>
        {text ||
          "Evidence-based skill coverage reflects deterministic competency evidence, not an employment probability."}
      </span>
    </p>
  );
}
