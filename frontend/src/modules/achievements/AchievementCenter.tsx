import { useCallback, useEffect, useState } from "react";
import { Award, Flame, Lock, Medal, Shield, Trophy } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest } from "../../lib/api";
import type { LeaderboardData, MyAchievementsData } from "../../lib/types";

export function AchievementCenter() {
  const [data, setData] = useState<MyAchievementsData | null>(null);
  const [scope, setScope] = useState<"overall" | "weekly" | "campus">("overall");
  const [leaderboard, setLeaderboard] = useState<LeaderboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatingPrivacy, setUpdatingPrivacy] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const lbPath =
        scope === "weekly"
          ? "/api/v1/leaderboard/weekly"
          : scope === "campus"
            ? "/api/v1/leaderboard/campus"
            : "/api/v1/leaderboard";
      const [achData, lbData] = await Promise.all([
        apiRequest<MyAchievementsData>("/api/v1/achievements/me"),
        apiRequest<LeaderboardData>(lbPath),
      ]);
      setData(achData);
      setLeaderboard(lbData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load achievements.");
    } finally {
      setLoading(false);
    }
  }, [scope]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleToggleOptIn = async () => {
    if (!data) return;
    setUpdatingPrivacy(true);
    setError(null);
    try {
      await apiRequest("/api/v1/achievements/me/privacy", {
        method: "PATCH",
        body: JSON.stringify({ leaderboard_opt_in: !data.leaderboard_opt_in }),
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update leaderboard privacy.");
    } finally {
      setUpdatingPrivacy(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Verified Progress &amp; Recognition
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Achievements, Streaks &amp; Leaderboard
            </h1>
            <p className="mt-1 text-sm text-muted">
              Points and badges are awarded exclusively server-side for verified quizzes, projects, certificates, and milestones.
            </p>
          </div>
          {data ? (
            <label className="inline-flex items-center gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-xs font-medium text-ink">
              <Shield className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
              <input
                type="checkbox"
                checked={data.leaderboard_opt_in}
                disabled={updatingPrivacy}
                onChange={() => void handleToggleOptIn()}
              />
              Show me on public leaderboards
            </label>
          ) : null}
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        {loading || !data ? (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-4">
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
            </div>
            <Skeleton className="h-72" />
          </div>
        ) : (
          <>
            {/* Streak & Points Summary */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Total Points
                </p>
                <p className="mt-2 font-serif text-3xl font-semibold text-primary">
                  {data.total_points}
                </p>
                <p className="mt-1 text-xs text-muted">Server-verified activity ledger</p>
              </Card>
              <Card className="bg-surface">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium uppercase tracking-wide text-muted">
                    Current Streak
                  </p>
                  <Flame className="h-4 w-4 text-primary" aria-hidden="true" />
                </div>
                <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                  {data.current_streak} day(s)
                </p>
                <p className="mt-1 text-xs text-muted">Longest: {data.longest_streak} day(s)</p>
              </Card>
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Badges Earned
                </p>
                <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                  {data.earned_achievements.length}/
                  {data.earned_achievements.length + data.available_achievements.length}
                </p>
                <p className="mt-1 text-xs text-muted">Milestone achievements</p>
              </Card>
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Leaderboard Rank
                </p>
                <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                  {leaderboard?.my_rank ? `#${leaderboard.my_rank}` : "Opted Out"}
                </p>
                <p className="mt-1 text-xs text-muted">{scope} ranking</p>
              </Card>
            </div>

            {/* Badges Collection */}
            <Card className="space-y-4">
              <div className="flex items-center gap-2">
                <Award className="h-5 w-5 text-primary" aria-hidden="true" />
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Achievement Badges
                </h2>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {data.earned_achievements.map((b) => (
                  <div
                    key={b.id}
                    className="rounded-lg border border-primary/40 bg-primary-soft/40 p-3 space-y-1.5"
                  >
                    <div className="flex items-center justify-between">
                      <Badge tone="primary">
                        <Medal className="h-3 w-3" aria-hidden="true" />
                        Earned · +{b.points} pts
                      </Badge>
                      <span className="text-[11px] font-mono text-muted">{b.category}</span>
                    </div>
                    <p className="font-serif text-base font-semibold text-ink">{b.name}</p>
                    <p className="text-xs text-muted">{b.description}</p>
                  </div>
                ))}
                {data.available_achievements.map((b) => (
                  <div
                    key={b.id}
                    className="rounded-lg border border-border bg-surface p-3 space-y-1.5 opacity-80"
                  >
                    <div className="flex items-center justify-between">
                      <Badge tone="neutral">
                        <Lock className="h-3 w-3" aria-hidden="true" />
                        +{b.points} pts
                      </Badge>
                      <span className="text-[11px] font-mono text-muted">{b.category}</span>
                    </div>
                    <p className="font-serif text-base font-semibold text-ink">{b.name}</p>
                    <p className="text-xs text-muted">{b.description}</p>
                  </div>
                ))}
              </div>
            </Card>

            <div className="grid gap-6 lg:grid-cols-3">
              {/* Leaderboard */}
              <Card className="lg:col-span-2 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Trophy className="h-5 w-5 text-primary" aria-hidden="true" />
                    <h2 className="font-serif text-xl font-semibold text-ink">Leaderboard</h2>
                  </div>
                  <div className="flex gap-1.5">
                    {(["overall", "weekly", "campus"] as const).map((sc) => (
                      <button
                        key={sc}
                        type="button"
                        onClick={() => setScope(sc)}
                        className={`rounded-full border px-3 py-1 text-xs font-medium capitalize ${
                          scope === sc
                            ? "border-primary bg-primary text-white"
                            : "border-border bg-bg text-muted hover:text-ink"
                        }`}
                      >
                        {sc}
                      </button>
                    ))}
                  </div>
                </div>

                {!leaderboard || leaderboard.entries.length === 0 ? (
                  <p className="text-sm text-muted">No opted-in students ranked yet in this scope.</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-border text-xs uppercase text-muted">
                        <tr>
                          <th className="py-2 pr-3">Rank</th>
                          <th className="py-2 pr-3">Student</th>
                          <th className="py-2 pr-3">Badges</th>
                          <th className="py-2 pr-3">Streak</th>
                          <th className="py-2 text-right">Points</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {leaderboard.entries.map((entry) => (
                          <tr
                            key={entry.user_id}
                            className={entry.is_current_user ? "bg-primary-soft/40 font-medium" : ""}
                          >
                            <td className="py-2.5 pr-3 font-mono text-xs">#{entry.rank}</td>
                            <td className="py-2.5 pr-3">
                              <span className="text-ink">{entry.full_name}</span>
                              {entry.is_current_user ? (
                                <Badge tone="primary" className="ml-2">
                                  You
                                </Badge>
                              ) : null}
                              {entry.college ? (
                                <p className="text-xs text-muted">{entry.college}</p>
                              ) : null}
                            </td>
                            <td className="py-2.5 pr-3 font-mono text-xs">{entry.badges_count}</td>
                            <td className="py-2.5 pr-3 font-mono text-xs">{entry.current_streak}d</td>
                            <td className="py-2.5 text-right font-mono font-semibold text-primary">
                              {entry.total_points}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </Card>

              {/* Points History */}
              <Card className="space-y-3">
                <h2 className="font-serif text-xl font-semibold text-ink">Points History</h2>
                {data.point_history.length === 0 ? (
                  <p className="text-sm text-muted">
                    Complete quizzes, add projects, or finish roadmap milestones to earn points.
                  </p>
                ) : (
                  <ul className="space-y-2 max-h-96 overflow-y-auto pr-1">
                    {data.point_history.map((tx) => (
                      <li
                        key={tx.id}
                        className="flex items-start justify-between gap-2 rounded-lg border border-border bg-surface p-2.5 text-xs"
                      >
                        <div>
                          <p className="font-medium text-ink">{tx.reason}</p>
                          <p className="text-[11px] text-muted">
                            {new Date(tx.created_at).toLocaleDateString()}
                          </p>
                        </div>
                        <Badge tone="primary">+{tx.points}</Badge>
                      </li>
                    ))}
                  </ul>
                )}
              </Card>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
