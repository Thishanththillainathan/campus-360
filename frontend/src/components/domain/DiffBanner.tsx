import { ArrowUpRight, Unlock, X } from "lucide-react";
import type { RecalculationDiff } from "../../lib/types";
import { Badge } from "../ui/Badge";

export function DiffBanner({
  diff,
  onDismiss,
}: {
  diff: RecalculationDiff;
  onDismiss?: () => void;
}) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="rounded-card border border-primary/30 bg-primary-soft p-4 text-sm text-ink"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 font-semibold text-primary">
              <ArrowUpRight className="h-4 w-4" aria-hidden="true" />
              Readiness recalculated
            </span>
            <span className="font-mono text-xs text-ink">
              {diff.evidenced_before.toFixed(1)}% → {diff.evidenced_after.toFixed(1)}% (
              {diff.evidenced_delta >= 0 ? "+" : ""}
              {diff.evidenced_delta.toFixed(1)}%)
            </span>
          </div>
          {diff.newly_unlocked_skills.length > 0 ? (
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge tone="primary">
                <Unlock className="h-3 w-3" aria-hidden="true" />
                Unlocked: {diff.newly_unlocked_skills.join(", ")}
              </Badge>
            </div>
          ) : null}
          {diff.reordered_top_priorities.length > 0 ? (
            <p className="text-xs text-muted">
              Top priorities now: {diff.reordered_top_priorities.join(" · ")}
            </p>
          ) : null}
        </div>
        {onDismiss ? (
          <button
            type="button"
            onClick={onDismiss}
            aria-label="Dismiss recalculation notice"
            className="rounded p-1 text-muted hover:bg-bg hover:text-ink"
          >
            <X className="h-4 w-4" />
          </button>
        ) : null}
      </div>
    </div>
  );
}
