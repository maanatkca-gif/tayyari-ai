"use client";

import { Play, Sparkles } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { AppShell } from "@/components/ui/AppShell";
import { BubbleStrip } from "@/components/ui/BubbleStrip";
import { ErrorState, LoadingState } from "@/components/ui/StateViews";
import { apiFetch, CreateQuizResponse, TodayData } from "@/lib/api";

function PracticeContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const preselectedSkillId = searchParams.get("skillId");

  const [today, setToday] = useState<TodayData | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<TodayData>("/api/today")
      .then((d) => {
        setToday(d);
        if (preselectedSkillId) {
          startQuiz(Number(preselectedSkillId), "practice");
        }
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const startQuiz = async (skillId: number | null, mode: "diagnostic" | "practice" | "review") => {
    setStarting(true);
    setError(null);
    try {
      const res = await apiFetch<CreateQuizResponse>("/api/quizzes", {
        method: "POST",
        body: JSON.stringify({ skill_id: skillId, mode, count: 5 }),
      });
      sessionStorage.setItem(`quiz_${res.session_id}`, JSON.stringify(res));
      router.push(`/quiz/${res.session_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Quiz start failed");
      setStarting(false);
    }
  };

  if (loading || starting) {
    return <LoadingState message="Sawal check ho rahe hain. Taqreeban aik minute." />;
  }
  if (error) {
    return <ErrorState message={error} onRetry={() => window.location.reload()} />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-heading text-3xl font-bold">Practice Sheet</h1>
        <p className="text-sm text-[var(--ink-muted)] mt-1">
          Har sawal doosre model se verify kiya gaya hai. Keyboard: 1–4 select, Enter submit.
        </p>
      </div>

      <div className="grid sm:grid-cols-2 gap-4">
        <button
          type="button"
          onClick={() => startQuiz(null, "practice")}
          className="answer-sheet rounded-2xl p-6 text-left hover:border-[var(--pen-blue)] transition-colors"
        >
          <div className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--pen-blue)] text-white mb-3">
            <Play className="h-4 w-4" />
          </div>
          <h2 className="font-heading text-lg font-bold">Adaptive Mixed Quiz</h2>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Kamzor aur due skills par 5 verified sawal.
          </p>
        </button>

        <button
          type="button"
          onClick={() => startQuiz(null, "diagnostic")}
          className="answer-sheet rounded-2xl p-6 text-left hover:border-[var(--pen-blue)] transition-colors"
        >
          <div className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--paper)] border border-[var(--rule)] text-[var(--pen-blue)] mb-3">
            <Sparkles className="h-4 w-4" />
          </div>
          <h2 className="font-heading text-lg font-bold">Diagnostic Check</h2>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Poora topic scan karein aur apna skill map update karein.
          </p>
        </button>
      </div>

      {today && today.skills.length > 0 && (
        <div className="answer-sheet rounded-2xl p-6">
          <h2 className="font-heading text-lg font-bold mb-4">Skill ke hisaab se practice</h2>
          <div className="divide-y divide-[var(--rule)]">
            {today.skills.map((sk) => (
              <div key={sk.skill_id} className="py-3 flex items-center justify-between gap-4">
                <div>
                  <div className="font-medium text-sm">{sk.name}</div>
                  <BubbleStrip filled={sk.bubbles} label={sk.label} dueToday={sk.due_today} size="sm" />
                </div>
                <button
                  type="button"
                  onClick={() => startQuiz(sk.skill_id, "practice")}
                  className="rounded-lg border border-[var(--rule)] px-3.5 py-1.5 text-xs font-medium hover:border-[var(--pen-blue)] hover:text-[var(--pen-blue)] transition-colors"
                >
                  Start 5 Qs
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default function PracticePage() {
  return (
    <AppShell>
      <Suspense fallback={<LoadingState />}>
        <PracticeContent />
      </Suspense>
    </AppShell>
  );
}
