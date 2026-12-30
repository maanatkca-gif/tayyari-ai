"use client";

import { AnimatePresence, motion } from "framer-motion";
import { Check, Clock, ExternalLink, Flag, X } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/ui/AppShell";
import { BubbleStrip } from "@/components/ui/BubbleStrip";
import { EmptyState, QuotaExhaustedBanner } from "@/components/ui/StateViews";
import {
  apiFetch,
  CreateQuizResponse,
  QuizResult,
  SubmitAnswerResponse,
} from "@/lib/api";

export default function QuizSessionPage() {
  const params = useParams<{ id: string }>();
  const sessionId = Number(params.id);

  const [quiz, setQuiz] = useState<CreateQuizResponse | null>(null);
  const [index, setIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [feedback, setFeedback] = useState<SubmitAnswerResponse | null>(null);
  const [result, setResult] = useState<QuizResult | null>(null);
  const [seconds, setSeconds] = useState(0);
  const [timerOn, setTimerOn] = useState(true);
  const [reported, setReported] = useState(false);

  useEffect(() => {
    const raw = sessionStorage.getItem(`quiz_${sessionId}`);
    if (raw) {
      const parsed: CreateQuizResponse = JSON.parse(raw);
      setQuiz(parsed);
      setTimerOn(parsed.timer_enabled);
    }
  }, [sessionId]);

  useEffect(() => {
    if (!timerOn || result || feedback) return;
    const id = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, [timerOn, result, feedback]);

  const currentQ = quiz?.questions[index];

  const handleCheck = useCallback(async () => {
    if (!currentQ || selected === null || feedback) return;
    const res = await apiFetch<SubmitAnswerResponse>(`/api/quizzes/${sessionId}/answers`, {
      method: "POST",
      body: JSON.stringify({
        question_id: currentQ.id,
        answer: String(selected),
        seconds,
      }),
    });
    setFeedback(res);
  }, [currentQ, selected, feedback, sessionId, seconds]);

  const handleNext = useCallback(async () => {
    if (!quiz) return;
    if (index + 1 < quiz.questions.length) {
      setIndex((i) => i + 1);
      setSelected(null);
      setFeedback(null);
      setSeconds(0);
      setReported(false);
    } else {
      const res = await apiFetch<QuizResult>(`/api/quizzes/${sessionId}/result`);
      setResult(res);
    }
  }, [quiz, index, sessionId]);

  // Keyboard navigation: 1-4 select, Enter submit/next
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (result || !currentQ) return;
      if (!feedback && ["1", "2", "3", "4"].includes(e.key)) {
        const idx = Number(e.key) - 1;
        if (idx < currentQ.options.length) setSelected(idx);
      } else if (e.key === "Enter") {
        if (!feedback && selected !== null) handleCheck();
        else if (feedback) handleNext();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [result, currentQ, feedback, selected, handleCheck, handleNext]);

  const handleReport = async () => {
    if (!currentQ || reported) return;
    await apiFetch(`/api/questions/${currentQ.id}/report`, {
      method: "POST",
      body: JSON.stringify({ reason: "User flagged question from quiz UI" }),
    });
    setReported(true);
  };

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60)
      .toString()
      .padStart(2, "0");
    const rem = (s % 60).toString().padStart(2, "0");
    return `${m}:${rem}`;
  };

  return (
    <AppShell>
      {!quiz || quiz.questions.length === 0 ? (
        <EmptyState ctaHref="/practice" ctaLabel="Naya Quiz Shuru Karein" />
      ) : result ? (
        /* Result Screen */
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="answer-sheet rounded-2xl p-7 max-w-2xl space-y-6"
        >
          <div className="border-b border-[var(--rule)] pb-4">
            <div className="font-mono text-xs uppercase text-[var(--ink-muted)]">
              Session Result • {result.mode}
            </div>
            <h1 className="font-heading text-3xl font-bold mt-1">
              Score: {result.score_percent}%
            </h1>
            <p className="text-sm text-[var(--ink-muted)] mt-1">
              {result.answered_count} / {result.total_questions} sawal hal kiye gaye
            </p>
          </div>

          {result.weak_skills.length > 0 && (
            <div className="space-y-2.5">
              <h2 className="font-heading font-semibold text-base">Kamzor Skills</h2>
              {result.weak_skills.map((sk) => (
                <div
                  key={sk.skill_id}
                  className="flex items-center justify-between rounded-xl border border-[var(--rule)] px-4 py-3"
                >
                  <span className="text-sm font-medium">{sk.name}</span>
                  <BubbleStrip filled={sk.bubbles} label={sk.label} dueToday={sk.due_today} size="sm" />
                </div>
              ))}
            </div>
          )}

          <div className="rounded-xl bg-[var(--paper)] border border-[var(--rule)] p-4 text-sm">
            <span className="font-semibold text-[var(--pen-blue)]">Agla Qadam: </span>
            {result.next_recommendation}
          </div>

          <div className="flex flex-wrap gap-3">
            <Link
              href="/today"
              className="rounded-lg bg-[var(--pen-blue)] px-5 py-2.5 text-sm font-medium text-white hover:opacity-90"
            >
              Today Sheet par wapas
            </Link>
            <Link
              href="/practice"
              className="rounded-lg border border-[var(--rule)] px-5 py-2.5 text-sm font-medium hover:bg-[var(--paper)]"
            >
              Aur Practice Karein
            </Link>
          </div>
        </motion.div>
      ) : (
        /* Active Quiz Screen */
        <div className="max-w-2xl space-y-4">
          {quiz.quota_exhausted && <QuotaExhaustedBanner />}

          <div className="answer-sheet rounded-2xl p-6 sm:p-8">
            {/* Header bar */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--rule)] pb-4 mb-6">
              <span className="font-mono text-sm font-semibold text-[var(--pen-blue)]">
                Sawal {index + 1} / {quiz.questions.length}
              </span>

              <BubbleStrip
                filled={index + (feedback ? 1 : 0)}
                total={quiz.questions.length}
                size="sm"
              />

              <button
                type="button"
                onClick={() => setTimerOn((t) => !t)}
                className="inline-flex items-center gap-1.5 font-mono text-xs text-[var(--ink-muted)] hover:text-[var(--ink)]"
                title="Click to toggle timer"
              >
                <Clock className="h-3.5 w-3.5" />
                {timerOn ? formatTime(seconds) : "Timer off"}
              </button>
            </div>

            <AnimatePresence mode="wait">
              <motion.div
                key={currentQ?.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.2 }}
              >
                <p className="text-lg font-medium mb-6 max-w-[65ch]">{currentQ?.stem}</p>

                <div className="space-y-2.5 mb-6">
                  {currentQ?.options.map((opt, optIdx) => {
                    const letters = ["A", "B", "C", "D"];
                    const isSelected = selected === optIdx;
                    const isCorrectOpt = feedback && optIdx === feedback.correct_index;
                    const isWrongSelected = feedback && isSelected && !feedback.is_correct;

                    let cardCls = "border-[var(--rule)] hover:border-[var(--pen-blue)]/50";
                    if (isCorrectOpt) cardCls = "border-[var(--pass)] bg-[var(--pass)]/10";
                    else if (isWrongSelected) cardCls = "border-[var(--pen-red)] bg-[var(--pen-red)]/10";
                    else if (isSelected) cardCls = "border-[var(--pen-blue)] bg-[var(--pen-blue)]/5";

                    return (
                      <button
                        key={optIdx}
                        type="button"
                        disabled={Boolean(feedback)}
                        onClick={() => setSelected(optIdx)}
                        className={`w-full text-left flex items-center gap-3.5 rounded-xl border px-4 py-3 text-sm transition-all ${cardCls}`}
                      >
                        <span
                          className={`inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full border font-mono text-xs font-semibold ${
                            isCorrectOpt
                              ? "border-[var(--pass)] bg-[var(--pass)] text-white"
                              : isWrongSelected
                                ? "border-[var(--pen-red)] bg-[var(--pen-red)] text-white"
                                : isSelected
                                  ? "border-[var(--pen-blue)] bg-[var(--pen-blue)] text-white"
                                  : "border-[var(--ink-muted)]/45 text-[var(--ink-muted)]"
                          }`}
                        >
                          {isCorrectOpt ? (
                            <Check className="h-3.5 w-3.5" />
                          ) : isWrongSelected ? (
                            <X className="h-3.5 w-3.5" />
                          ) : (
                            letters[optIdx]
                          )}
                        </span>
                        <span className="flex-1">{opt}</span>
                      </button>
                    );
                  })}
                </div>
              </motion.div>
            </AnimatePresence>

            {feedback && (
              <motion.div
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className="rounded-xl bg-[var(--paper)] border border-[var(--rule)] p-4 mb-6 space-y-2 text-sm"
              >
                <div className="flex items-center justify-between">
                  <span
                    className={`font-semibold ${
                      feedback.is_correct ? "text-[var(--pass)]" : "text-[var(--pen-red)]"
                    }`}
                  >
                    {feedback.is_correct ? "Sahi jawab!" : "Ghalat jawab"}
                  </span>
                  <BubbleStrip
                    filled={feedback.updated_skill.bubbles}
                    label={feedback.updated_skill.label}
                    size="sm"
                  />
                </div>
                <p className="text-[var(--ink-muted)]">{feedback.explanation}</p>
                {feedback.source_urls.length > 0 && (
                  <div className="flex flex-wrap gap-3 pt-1">
                    {feedback.source_urls.map((src, i) => (
                      <a
                        key={i}
                        href={src.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs text-[var(--pen-blue)] hover:underline"
                      >
                        {src.title}
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    ))}
                  </div>
                )}
              </motion.div>
            )}

            <div className="flex items-center justify-between gap-4">
              {!feedback ? (
                <button
                  type="button"
                  disabled={selected === null}
                  onClick={handleCheck}
                  className="rounded-lg bg-[var(--pen-blue)] px-5 py-2.5 text-sm font-medium text-white disabled:opacity-40 hover:opacity-90"
                >
                  Check answer
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handleNext}
                  className="rounded-lg bg-[var(--pen-blue)] px-5 py-2.5 text-sm font-medium text-white hover:opacity-90"
                >
                  {index + 1 < quiz.questions.length ? "Agla sawal →" : "Result dekhein"}
                </button>
              )}

              <button
                type="button"
                onClick={handleReport}
                disabled={reported}
                className="inline-flex items-center gap-1.5 text-xs text-[var(--ink-muted)] hover:text-[var(--pen-red)] disabled:opacity-50"
              >
                <Flag className="h-3.5 w-3.5" />
                {reported ? "Reported" : "Report question"}
              </button>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
