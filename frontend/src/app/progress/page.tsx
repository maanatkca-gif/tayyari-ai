"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/ui/AppShell";
import { BubbleStrip } from "@/components/ui/BubbleStrip";
import { ErrorState, LoadingState } from "@/components/ui/StateViews";
import { apiFetch, SkillStatus } from "@/lib/api";

interface ProgressData {
  skills: SkillStatus[];
  weekly_trend: { label: string; score: number }[];
  total_attempts: number;
  average_mastery: number;
}

export default function ProgressPage() {
  const [data, setData] = useState<ProgressData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiFetch<ProgressData>("/api/progress")
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load progress"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <AppShell>
      {loading && <LoadingState message="Progress sheet load ho raha hai..." />}
      {!loading && error && <ErrorState onRetry={load} />}
      {!loading && !error && data && (
        <div className="space-y-8 max-w-3xl">
          <div>
            <h1 className="font-heading text-3xl font-bold">Progress &amp; Skill Sheet</h1>
            <p className="text-sm text-[var(--ink-muted)] mt-1">
              Total attempts: <span className="font-mono">{data.total_attempts}</span> • Average mastery:{" "}
              <span className="font-mono">{Math.round(data.average_mastery * 100)}%</span>
            </p>
          </div>

          {/* Weekly Trend */}
          <section className="answer-sheet rounded-2xl p-6">
            <h2 className="font-heading text-lg font-bold mb-5">Weekly Trend</h2>
            <div className="flex items-end gap-4 h-36 pt-4">
              {data.weekly_trend.map((pt, i) => (
                <div key={i} className="flex-1 flex flex-col items-center gap-2">
                  <span className="font-mono text-xs text-[var(--ink-muted)]">{pt.score}%</span>
                  <div className="w-full max-w-[44px] h-24 bg-[var(--paper)] rounded-t-md flex items-end overflow-hidden border border-[var(--rule)]">
                    <motion.div
                      initial={{ height: 0 }}
                      animate={{ height: `${Math.max(8, pt.score)}%` }}
                      transition={{ duration: 0.45, delay: i * 0.06 }}
                      className="w-full bg-[var(--pen-blue)]"
                    />
                  </div>
                  <span className="font-mono text-xs">{pt.label}</span>
                </div>
              ))}
            </div>
          </section>

          {/* Full Skill Sheet */}
          <section className="answer-sheet rounded-2xl p-6">
            <h2 className="font-heading text-lg font-bold mb-4">Poora Skill Sheet</h2>
            <div className="divide-y divide-[var(--rule)]">
              {data.skills.map((sk) => (
                <div
                  key={sk.skill_id}
                  className="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div>
                    <Link
                      href={`/lessons/${sk.skill_id}`}
                      className="font-medium text-sm hover:text-[var(--pen-blue)]"
                    >
                      {sk.name}
                    </Link>
                    <div className="text-xs text-[var(--ink-muted)] font-mono">
                      Attempts: {sk.attempts} • Difficulty: {sk.difficulty}/5
                    </div>
                  </div>
                  <BubbleStrip filled={sk.bubbles} label={sk.label} dueToday={sk.due_today} />
                </div>
              ))}
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}
