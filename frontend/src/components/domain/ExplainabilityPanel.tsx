import { useState } from "react";
import { ChevronDown, ChevronUp, Lock } from "lucide-react";
import type { SkillEvaluation } from "../../lib/types";
import { Badge } from "../ui/Badge";

const CONFIDENCE_LABELS: Record<string, string> = {
  self_reported_only: "Self-reported only (0.30)",
  task_completed: "Task completed (0.60)",
  project_url_only: "Project URL without quiz (0.60)",
  task_and_project_no_quiz: "Task + project, no quiz (0.60)",
  quiz_passed: "Quiz passed >=70% (0.80)",
  quiz_passed_and_project: "Quiz passed + project URL (1.00)",
};

export function ExplainabilityPanel({ skill }: { skill: SkillEvaluation }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-lg border border-border bg-surface p-3.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs text-muted">
            w={skill.importance_weight} · gap={skill.gap} · deps={skill.dependents_count}
          </span>
          <span className="font-mono text-xs font-medium text-primary">
            priority={skill.priority_score}
          </span>
          {skill.is_locked ? (
            <Badge tone="locked">
              <Lock className="h-3 w-3" aria-hidden="true" />
              Locked
            </Badge>
          ) : null}
        </div>
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
        >
          {expanded ? "Hide why" : "Why this score?"}
          {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </button>
      </div>

      {expanded ? (
        <div className="mt-3 space-y-2 border-t border-border pt-3 text-xs text-muted">
          <div className="grid gap-2 sm:grid-cols-2">
            <div>
              <span className="font-medium text-ink">Evidence tier:</span>{" "}
              {CONFIDENCE_LABELS[skill.confidence_tier] || skill.confidence_tier}
            </div>
            <div>
              <span className="font-medium text-ink">Best quiz score:</span>{" "}
              {skill.best_quiz_score !== null ? `${skill.best_quiz_score.toFixed(0)}% (cap ${skill.quiz_cap})` : "Not attempted"}
            </div>
          </div>
          <p className="font-mono text-[11px] text-ink">
            Formula: priority = {skill.importance_weight} × {skill.gap} × (1 + {skill.dependents_count}) = {skill.priority_score}
          </p>
          <p>{skill.explanation}</p>
        </div>
      ) : null}
    </div>
  );
}
