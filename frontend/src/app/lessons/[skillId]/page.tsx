"use client";

import { motion } from "framer-motion";
import { ArrowRight, ExternalLink } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/ui/AppShell";
import { ErrorState, LoadingState } from "@/components/ui/StateViews";
import { apiFetch } from "@/lib/api";

interface LessonData {
  skill_id: number;
  skill_name: string;
  level: string;
  language: string;
  content: {
    title: string;
    sections: { heading: string; body: string; source_ids: number[] }[];
    example: string;
    common_mistakes: string[];
  };
  sources: { id: number; url: string; title: string }[];
}

export default function LessonPage() {
  const params = useParams<{ skillId: string }>();
  const [lesson, setLesson] = useState<LessonData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiFetch<LessonData>(`/api/lessons/${params.skillId}`)
      .then(setLesson)
      .catch((e) => setError(e instanceof Error ? e.message : "Lesson load failed"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.skillId]);

  return (
    <AppShell>
      {loading && <LoadingState message="Cited lesson tayyar ho raha hai..." />}
      {!loading && error && <ErrorState onRetry={load} />}
      {!loading && !error && lesson && (
        <motion.article
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="answer-sheet rounded-2xl p-6 sm:p-9 max-w-[70ch] space-y-7"
        >
          <header className="border-b border-[var(--rule)] pb-4">
            <div className="font-mono text-xs uppercase text-[var(--pen-blue)] mb-1">
              {lesson.level} • {lesson.language}
            </div>
            <h1 className="font-heading text-3xl font-bold">{lesson.content.title}</h1>
          </header>

          {lesson.content.sections.map((sec, idx) => (
            <section key={idx} className="space-y-2">
              <h2 className="font-heading text-xl font-bold">{sec.heading}</h2>
              <p className="text-[var(--ink)] leading-relaxed">{sec.body}</p>
              {sec.source_ids.length > 0 && (
                <div className="flex flex-wrap gap-2 pt-1">
                  {sec.source_ids.map((sid) => {
                    const src = lesson.sources.find((s) => s.id === sid);
                    if (!src) return null;
                    return (
                      <a
                        key={sid}
                        href={src.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-full border border-[var(--rule)] bg-[var(--paper)] px-2.5 py-0.5 text-xs text-[var(--pen-blue)] hover:border-[var(--pen-blue)]"
                      >
                        {src.title}
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    );
                  })}
                </div>
              )}
            </section>
          ))}

          {lesson.content.example && (
            <section className="space-y-2">
              <h2 className="font-heading text-lg font-bold">Code Example</h2>
              <pre className="rounded-xl bg-[var(--paper)] border border-[var(--rule)] p-4 overflow-x-auto font-mono text-xs sm:text-sm">
                <code>{lesson.content.example}</code>
              </pre>
            </section>
          )}

          {lesson.content.common_mistakes.length > 0 && (
            <section className="rounded-xl border border-[var(--marker)] bg-[var(--marker)]/20 p-5 space-y-2">
              <h2 className="font-heading text-base font-bold">Aam Ghaltiyan</h2>
              <ul className="list-disc pl-5 text-sm space-y-1">
                {lesson.content.common_mistakes.map((m, i) => (
                  <li key={i}>{m}</li>
                ))}
              </ul>
            </section>
          )}

          <div className="pt-2">
            <Link
              href={`/practice?skillId=${lesson.skill_id}`}
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--pen-blue)] px-5 py-2.5 text-sm font-medium text-white hover:opacity-90"
            >
              Is par quiz do
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </motion.article>
      )}
    </AppShell>
  );
}
