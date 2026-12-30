"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeft, ArrowRight, CheckCircle2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { API_BASE, apiFetch } from "@/lib/api";

const STEPS = [
  { key: "role", title: "Aap kaun hain?", subtitle: "System is ke mutabiq practice tayyar karega." },
  { key: "level", title: "Aapka current level?", subtitle: "Sawal aur lessons is level par shuru honge." },
  { key: "topic", title: "Kya seekhna chahte hain?", subtitle: "Pehle ek focused topic chunein." },
  { key: "goal", title: "Aapka main goal kya hai?", subtitle: "Exam, pehli job, ya promotion?" },
  { key: "schedule", title: "Rozana kitna waqt de sakte hain?", subtitle: "Hum daily session is budget mein rakhenge." },
  { key: "language", title: "Kis zuban mein parhna pasand karenge?", subtitle: "Technical terms English mein hi rahengi." },
] as const;

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [role, setRole] = useState<"student" | "graduate" | "professional">("graduate");
  const [level, setLevel] = useState<"beginner" | "intermediate" | "advanced">("intermediate");
  const [topic, setTopic] = useState("Web Development Interview Prep");
  const [goal, setGoal] = useState("Crack Frontend & Full-Stack Interviews");
  const [minutes, setMinutes] = useState(25);
  const [deadline, setDeadline] = useState("14 days");
  const [language, setLanguage] = useState<"English" | "Roman Urdu">("English");

  const [submitting, setSubmitting] = useState(false);
  const [jobProgress, setJobProgress] = useState("Aapka study pack tayyar ho raha hai...");
  const [jobPercent, setJobPercent] = useState(15);
  const [error, setError] = useState<string | null>(null);

  const handleFinish = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await apiFetch<{ status: string; topic_id: number; job_id: string }>(
        "/api/onboarding",
        {
          method: "POST",
          body: JSON.stringify({
            role,
            level,
            topic,
            goal,
            minutes_per_day: minutes,
            deadline,
            language,
          }),
        }
      );

      const es = new EventSource(`${API_BASE}/api/jobs/${res.job_id}/events`);
      es.onmessage = (evt) => {
        try {
          const data = JSON.parse(evt.data);
          if (data.progress) setJobProgress(data.progress);
          if (typeof data.percent === "number") setJobPercent(data.percent);
          if (data.status === "completed" || data.status === "failed") {
            es.close();
            router.push("/today");
          }
        } catch {
          es.close();
          router.push("/today");
        }
      };
      es.onerror = () => {
        es.close();
        router.push("/today");
      };
    } catch (err) {
      setError(err instanceof Error ? err.message : "Onboarding failed");
      setSubmitting(false);
    }
  };

  if (submitting) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--paper)] px-6">
        <div className="answer-sheet rounded-2xl p-8 max-w-md w-full space-y-5">
          <div className="flex items-center gap-3">
            <CheckCircle2 className="h-6 w-6 text-[var(--pen-blue)] animate-pulse" />
            <h2 className="font-heading text-xl font-bold">Topic Pack Ban Raha Hai</h2>
          </div>
          <p className="text-sm text-[var(--ink-muted)]">{jobProgress}</p>
          <div className="h-2.5 w-full rounded-full bg-[var(--rule)] overflow-hidden">
            <motion.div
              className="h-full bg-[var(--pen-blue)]"
              initial={{ width: "10%" }}
              animate={{ width: `${jobPercent}%` }}
              transition={{ duration: 0.4 }}
            />
          </div>
          <div className="font-mono text-xs text-[var(--ink-muted)]">{jobPercent}% complete</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--paper)] px-6 py-12">
      <div className="answer-sheet rounded-2xl p-7 sm:p-9 max-w-xl w-full">
        {/* Progress dots */}
        <div className="flex items-center justify-between mb-8">
          <span className="font-mono text-xs text-[var(--ink-muted)]">
            STEP {step + 1} / {STEPS.length}
          </span>
          <div className="flex gap-1.5">
            {STEPS.map((_, idx) => (
              <span
                key={idx}
                className={`h-2.5 w-2.5 rounded-full transition-colors ${
                  idx <= step ? "bg-[var(--pen-blue)]" : "border border-[var(--ink-muted)]/40"
                }`}
              />
            ))}
          </div>
        </div>

        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={{ opacity: 0, x: 16 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -16 }}
            transition={{ duration: 0.22 }}
            className="space-y-5 min-h-[210px]"
          >
            <div>
              <h1 className="font-heading text-2xl font-bold">{STEPS[step].title}</h1>
              <p className="text-sm text-[var(--ink-muted)] mt-1">{STEPS[step].subtitle}</p>
            </div>

            {step === 0 && (
              <div className="grid gap-2.5">
                {[
                  { id: "student", label: "Student", desc: "Exam & concepts focus" },
                  { id: "graduate", label: "Graduate / Job Seeker", desc: "Skill gaps & interview prep" },
                  { id: "professional", label: "Professional", desc: "Scenarios & industry updates" },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setRole(opt.id as typeof role)}
                    className={`text-left rounded-xl border p-4 transition-colors ${
                      role === opt.id
                        ? "border-[var(--pen-blue)] bg-[var(--pen-blue)]/5"
                        : "border-[var(--rule)] hover:border-[var(--pen-blue)]/50"
                    }`}
                  >
                    <div className="font-medium text-sm">{opt.label}</div>
                    <div className="text-xs text-[var(--ink-muted)]">{opt.desc}</div>
                  </button>
                ))}
              </div>
            )}

            {step === 1 && (
              <div className="grid gap-2.5">
                {[
                  { id: "beginner", label: "Beginner", desc: "Nayi buniyad rakh rahe hain" },
                  { id: "intermediate", label: "Intermediate", desc: "Basics aate hain, depth chahiye" },
                  { id: "advanced", label: "Advanced", desc: "Edge cases aur system design" },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setLevel(opt.id as typeof level)}
                    className={`text-left rounded-xl border p-4 transition-colors ${
                      level === opt.id
                        ? "border-[var(--pen-blue)] bg-[var(--pen-blue)]/5"
                        : "border-[var(--rule)] hover:border-[var(--pen-blue)]/50"
                    }`}
                  >
                    <div className="font-medium text-sm">{opt.label}</div>
                    <div className="text-xs text-[var(--ink-muted)]">{opt.desc}</div>
                  </button>
                ))}
              </div>
            )}

            {step === 2 && (
              <div className="space-y-3">
                <input
                  type="text"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  className="w-full rounded-xl border border-[var(--rule)] bg-[var(--paper)] px-4 py-3 text-sm"
                  placeholder="e.g. Web Development Interview Prep"
                />
                <div className="flex flex-wrap gap-2">
                  {[
                    "Web Development Interview Prep",
                    "Python & Data Structures",
                    "System Design Basics",
                  ].map((preset) => (
                    <button
                      key={preset}
                      type="button"
                      onClick={() => setTopic(preset)}
                      className="rounded-full border border-[var(--rule)] px-3 py-1 text-xs hover:border-[var(--pen-blue)]"
                    >
                      {preset}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {step === 3 && (
              <input
                type="text"
                value={goal}
                onChange={(e) => setGoal(e.target.value)}
                className="w-full rounded-xl border border-[var(--rule)] bg-[var(--paper)] px-4 py-3 text-sm"
                placeholder="e.g. Crack Frontend & Full-Stack Interviews"
              />
            )}

            {step === 4 && (
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">
                    Minutes per day: <span className="font-mono text-[var(--pen-blue)]">{minutes} min</span>
                  </label>
                  <input
                    type="range"
                    min={10}
                    max={90}
                    step={5}
                    value={minutes}
                    onChange={(e) => setMinutes(Number(e.target.value))}
                    className="w-full accent-[var(--pen-blue)]"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Target deadline</label>
                  <input
                    type="text"
                    value={deadline}
                    onChange={(e) => setDeadline(e.target.value)}
                    className="w-full rounded-xl border border-[var(--rule)] bg-[var(--paper)] px-4 py-2.5 text-sm"
                  />
                </div>
              </div>
            )}

            {step === 5 && (
              <div className="grid grid-cols-2 gap-3">
                {(["English", "Roman Urdu"] as const).map((lang) => (
                  <button
                    key={lang}
                    type="button"
                    onClick={() => setLanguage(lang)}
                    className={`rounded-xl border p-4 text-left transition-colors ${
                      language === lang
                        ? "border-[var(--pen-blue)] bg-[var(--pen-blue)]/5"
                        : "border-[var(--rule)] hover:border-[var(--pen-blue)]/50"
                    }`}
                  >
                    <div className="font-medium text-sm">{lang}</div>
                    <div className="text-xs text-[var(--ink-muted)]">
                      {lang === "English" ? "Clear standard English" : "Aasaan Roman Urdu"}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </motion.div>
        </AnimatePresence>

        {error && <p className="text-sm text-[var(--pen-red)] mt-4">{error}</p>}

        <div className="flex items-center justify-between pt-6 mt-6 border-t border-[var(--rule)]">
          <button
            type="button"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            className="inline-flex items-center gap-1.5 text-sm font-medium text-[var(--ink-muted)] disabled:opacity-30 hover:text-[var(--ink)]"
          >
            <ArrowLeft className="h-4 w-4" />
            Back
          </button>

          {step < STEPS.length - 1 ? (
            <button
              type="button"
              onClick={() => setStep((s) => s + 1)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--pen-blue)] px-5 py-2.5 text-sm font-medium text-white hover:opacity-90"
            >
              Next
              <ArrowRight className="h-4 w-4" />
            </button>
          ) : (
            <button
              type="button"
              onClick={handleFinish}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--pen-blue)] px-5 py-2.5 text-sm font-medium text-white hover:opacity-90"
            >
              Plan Banayein
              <ArrowRight className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
