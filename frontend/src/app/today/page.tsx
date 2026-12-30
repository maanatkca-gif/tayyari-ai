"use client";

import { motion } from "framer-motion";
import { ArrowRight, BookOpen, ExternalLink, Play } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/ui/AppShell";
import { BubbleStrip } from "@/components/ui/BubbleStrip";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/StateViews";
import { apiFetch, TodayData } from "@/lib/api";

export default function TodayPage() {
  const [data, setData] = useState<TodayData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadToday = () => {
    setLoading(true);
    setError(null);
    apiFetch<TodayData>("/api/today")
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Load failed"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadToday();
  }, []);

  return (
    <AppShell>
      {loading && <LoadingState message="Aaj ka study sheet load ho raha hai..." />}
      {!loading && error && <ErrorState onRetry={loadToday} />}
      {!loading && !error && data && data.skills.length === 0 && <EmptyState />}

      {!loading && !error && data && data.skills.length > 0 && (
        <div className="space-y-8">
          {/* Today Focus Hero */}
          <motion.section
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="answer-sheet rounded-2xl p-6 sm:p-7 border-l-4 border-l-[var(--pen-blue)]"
          >
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="font-mono text-xs uppercase tracking-wider text-[var(--ink-muted)] mb-1">
                  {data.profile.topic_name} • {data.due_count} due today
                </div>
                <h1 className="font-heading text-2xl sm:text-3xl font-bold">
                  Aaj: {data.focus_skill?.name || "Practice"}, {data.profile.minutes_per_day} minute
                </h1>
                <p className="text-sm text-[var(--ink-muted)] mt-1">
                  Goal: {data.profile.goal}
                </p>
              </div>

              <div className="flex flex-wrap gap-2.5">
                {data.focus_skill && (
                  <Link
                    href={`/lessons/${data.focus_skill.skill_id}`}
                    className="inline-flex items-center gap-2 rounded-lg border border-[var(--rule)] bg-[var(--paper)] px-4 py-2.5 text-sm font-medium hover:border-[var(--pen-blue)] transition-colors"
                  >
                    <BookOpen className="h-4 w-4 text-[var(--pen-blue)]" />
                    Lesson Parhein
                  </Link>
                )}
                <Link
                  href={
                    data.focus_skill
                      ? `/practice?skillId=${data.focus_skill.skill_id}`
                      : "/practice"
                  }
                  className="inline-flex items-center gap-2 rounded-lg bg-[var(--pen-blue)] px-5 py-2.5 text-sm font-medium text-white hover:opacity-90 transition-opacity"
                >
                  <Play className="h-4 w-4" />
                  Start session
                </Link>
              </div>
            </div>
          </motion.section>

          {/* Skill Sheet (Bubble Strips) */}
          <section className="answer-sheet rounded-2xl p-6 sm:p-7">
            <div className="flex items-center justify-between mb-4 pb-3 border-b border-[var(--rule)]">
              <h2 className="font-heading text-xl font-bold">Skill Sheet</h2>
              <Link
                href="/progress"
                className="inline-flex items-center gap-1 text-xs font-medium text-[var(--pen-blue)] hover:underline"
              >
                Full Progress
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            <div className="divide-y divide-[var(--rule)]">
              {data.skills.map((sk, idx) => (
                <motion.div
                  key={sk.skill_id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: idx * 0.04 }}
                  className="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="flex items-center gap-3">
                    <Link
                      href={`/lessons/${sk.skill_id}`}
                      className="font-medium text-sm sm:text-base hover:text-[var(--pen-blue)] transition-colors"
                    >
                      {sk.name}
                    </Link>
                  </div>
                  <div className="flex items-center justify-between sm:justify-end gap-4">
                    <BubbleStrip
                      filled={sk.bubbles}
                      label={sk.label}
                      dueToday={sk.due_today}
                    />
                    <Link
                      href={`/practice?skillId=${sk.skill_id}`}
                      className="text-xs font-mono text-[var(--pen-blue)] hover:underline"
                    >
                      Quiz →
                    </Link>
                  </div>
                </motion.div>
              ))}
            </div>
          </section>

          {/* Radar: 3 Fresh News Items */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-heading text-xl font-bold">
                Radar: {data.radar.length} taaza khabrein
              </h2>
              <Link
                href="/radar"
                className="text-xs font-medium text-[var(--pen-blue)] hover:underline"
              >
                Sab dekhein →
              </Link>
            </div>
            <div className="grid sm:grid-cols-3 gap-4">
              {data.radar.map((item) => (
                <a
                  key={item.id}
                  href={item.url}
                  target="_blank"
                  rel="noreferrer"
                  className="answer-sheet rounded-xl p-4 flex flex-col justify-between hover:border-[var(--pen-blue)] transition-colors"
                >
                  <div>
                    <div className="text-[11px] font-mono text-[var(--pen-blue)] mb-1.5">
                      {item.source}
                    </div>
                    <h3 className="font-heading font-semibold text-sm mb-2 line-clamp-2">
                      {item.title}
                    </h3>
                    <p className="text-xs text-[var(--ink-muted)] line-clamp-3">
                      {item.summary}
                    </p>
                  </div>
                  <div className="inline-flex items-center gap-1 text-xs font-medium text-[var(--pen-blue)] mt-3">
                    Source parhein
                    <ExternalLink className="h-3 w-3" />
                  </div>
                </a>
              ))}
            </div>
          </section>
        </div>
      )}
    </AppShell>
  );
}
