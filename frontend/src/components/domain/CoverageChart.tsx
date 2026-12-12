import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ProgressSnapshot, SkillEvaluation } from "../../lib/types";

export function SkillCoverageBarChart({ skills }: { skills: SkillEvaluation[] }) {
  const topSkills = skills.slice(0, 8).map((s) => ({
    name: s.skill_name.length > 18 ? `${s.skill_name.slice(0, 16)}…` : s.skill_name,
    Claimed: Math.round(Math.min(s.claimed_level / s.required_level, 1) * 100),
    Evidenced: Math.round(Math.min(s.effective_level / s.required_level, 1) * s.confidence * 100),
  }));

  if (topSkills.length === 0) return null;

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={topSkills} margin={{ top: 10, right: 12, left: -12, bottom: 24 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis
            dataKey="name"
            tick={{ fontSize: 11, fill: "var(--text-muted)" }}
            interval={0}
            angle={-15}
            textAnchor="end"
            height={50}
          />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "var(--text-muted)" }} unit="%" />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg)",
              borderColor: "var(--border)",
              borderRadius: "8px",
              fontSize: "12px",
            }}
          />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Bar dataKey="Claimed" fill="var(--primary-ring)" radius={[4, 4, 0, 0]} />
          <Bar dataKey="Evidenced" fill="var(--primary)" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ReadinessHistoryChart({ history }: { history: ProgressSnapshot[] }) {
  const data = history.map((h, idx) => ({
    step: `#${idx + 1}`,
    Claimed: Number(h.claimed_coverage.toFixed(1)),
    Evidenced: Number(h.evidenced_coverage.toFixed(1)),
    event: h.event_summary,
  }));

  if (data.length === 0) return null;

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 12, left: -12, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis dataKey="step" tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "var(--text-muted)" }} unit="%" />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg)",
              borderColor: "var(--border)",
              borderRadius: "8px",
              fontSize: "12px",
            }}
          />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Area
            type="monotone"
            dataKey="Claimed"
            stroke="var(--primary-ring)"
            fill="var(--primary-soft)"
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="Evidenced"
            stroke="var(--primary)"
            fill="var(--accent-bright)"
            fillOpacity={0.18}
            strokeWidth={2.5}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
