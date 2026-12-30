"use client";

import { motion } from "framer-motion";
import { ArrowRight, Check, Sparkles, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { BubbleStrip } from "@/components/ui/BubbleStrip";
import { API_BASE } from "@/lib/api";

interface SampleQuestion {
  id: number;
  stem: string;
  options: string[];
  correct_index: number;
  explanation: string;
}

const FALLBACK_SAMPLE: SampleQuestion = {
  id: 0,
  stem: "What does a JavaScript closure capture when an inner function is created?",
  options: [
    "A snapshot of primitive values only",
    "References to its surrounding lexical environment",
    "Only global window properties",
    "A deep clone of the call stack",
  ],
  correct_index: 1,
  explanation:
    "Closures retain live references to variables in their outer lexical scope, not frozen copies.",
};

export default function LandingPage() {
  const [sample, setSample] = useState<SampleQuestion>(FALLBACK_SAMPLE);
  const [selected, setSelected] = useState<number | null>(null);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE}/api/landing-sample`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data?.stem && Array.isArray(data?.options)) setSample(data);
      })
      .catch(() => {});
  }, []);

  const letters = ["A", "B", "C", "D"];

  return (
    <div className="min-h-screen bg-[var(--paper)] text-[var(--ink)]">
      {/* Header */}
      <header className="max-w-5xl mx-auto px-6 py-6 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-[var(--pen-blue)] text-white font-heading font-bold">
            T
          </span>
          <span className="font-heading font-bold text-lg">Tayyari AI</span>
        </div>
        <div className="flex items-center gap-3">
          <Link
            href="/today"
            className="text-sm font-medium text-[var(--ink-muted)] hover:text-[var(--ink)] px-3 py-2"
          >
            Open Dashboard
          </Link>
          <Link
            href="/onboarding"
            className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--pen-blue)] px-4 py-2 text-sm font-medium text-white hover:opacity-90 transition-opacity"
          >
            Start Diagnostic
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      {/* Hero + Live Sample Question */}
      <main className="max-w-5xl mx-auto px-6 pt-6 pb-20 grid lg:grid-cols-12 gap-10 items-start">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="lg:col-span-6 space-y-6"
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-[var(--rule)] bg-[var(--sheet)] px-3.5 py-1 text-xs font-medium text-[var(--pen-blue)]">
            <Sparkles className="h-3.5 w-3.5" />
            Multi-Agent Study Partner &amp; Adaptive Quiz Tutor
          </div>

          <h1 className="font-heading text-4xl sm:text-5xl font-bold tracking-tight leading-[1.12]">
            Yaad rakhe ke aap kahan{" "}
            <span className="marker-highlight">kamzor</span> hain.
          </h1>

          <p className="text-[var(--ink-muted)] text-lg max-w-[54ch]">
            ChatGPT sirf sawal ka jawab deta hai. Tayyari AI aapka skill map banata hai,
            verified sawalon se test leta hai, aur spaced repetition se kamzor concepts wapas laata hai.
          </p>

          {/* Signature Bubble Strip preview */}
          <div className="answer-sheet rounded-xl p-5 space-y-3 max-w-md">
            <div className="text-xs font-mono uppercase tracking-wider text-[var(--ink-muted)]">
              Sample Skill Sheet
            </div>
            <div className="flex items-center justify-between text-sm">
              <span>Closures &amp; Scope</span>
              <BubbleStrip filled={5} label="strong" size="sm" />
            </div>
            <div className="flex items-center justify-between text-sm">
              <span>HTTP &amp; Caching</span>
              <BubbleStrip filled={3} label="developing" size="sm" />
            </div>
            <div className="flex items-center justify-between text-sm">
              <span>Event Loop</span>
              <BubbleStrip filled={1} label="weak" dueToday size="sm" />
            </div>
          </div>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              href="/onboarding"
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--pen-blue)] px-5 py-3 text-sm font-medium text-white hover:opacity-90 transition-opacity"
            >
              Apna Plan Banayein
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/today"
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--rule)] bg-[var(--sheet)] px-5 py-3 text-sm font-medium hover:bg-[var(--paper)] transition-colors"
            >
              Demo Sheet Dekhein
            </Link>
          </div>
        </motion.div>

        {/* Interactive Live Sample Answer Sheet */}
        <motion.section
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, delay: 0.1 }}
          aria-label="Live sample question"
          className="lg:col-span-6 answer-sheet rounded-2xl p-6 sm:p-7 relative overflow-hidden"
        >
          <div className="flex items-center justify-between border-b border-[var(--rule)] pb-3 mb-5">
            <span className="font-mono text-xs text-[var(--pen-blue)] font-medium">
              LIVE SAMPLE • SAWAL 1 / 1
            </span>
            <BubbleStrip filled={checked && selected === sample.correct_index ? 4 : 2} size="sm" />
          </div>

          <p className="text-lg font-medium mb-5 max-w-[65ch]">{sample.stem}</p>

          <div className="space-y-2.5 mb-5">
            {sample.options.map((opt, idx) => {
              const isSelected = selected === idx;
              const isRight = idx === sample.correct_index;
              let rowStyle = "border-[var(--rule)] hover:border-[var(--pen-blue)]/50";
              if (checked) {
                if (isRight) rowStyle = "border-[var(--pass)] bg-[var(--pass)]/10";
                else if (isSelected) rowStyle = "border-[var(--pen-red)] bg-[var(--pen-red)]/10";
              } else if (isSelected) {
                rowStyle = "border-[var(--pen-blue)] bg-[var(--pen-blue)]/5";
              }

              return (
                <button
                  key={idx}
                  type="button"
                  disabled={checked}
                  onClick={() => setSelected(idx)}
                  className={`w-full text-left flex items-center gap-3.5 rounded-xl border px-4 py-3 text-sm transition-all ${rowStyle}`}
                >
                  <span
                    className={`inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full border font-mono text-xs font-semibold transition-colors ${
                      checked && isRight
                        ? "border-[var(--pass)] bg-[var(--pass)] text-white"
                        : checked && isSelected
                          ? "border-[var(--pen-red)] bg-[var(--pen-red)] text-white"
                          : isSelected
                            ? "border-[var(--pen-blue)] bg-[var(--pen-blue)] text-white"
                            : "border-[var(--ink-muted)]/40 text-[var(--ink-muted)]"
                    }`}
                  >
                    {checked && isRight ? (
                      <Check className="h-3.5 w-3.5" />
                    ) : checked && isSelected ? (
                      <X className="h-3.5 w-3.5" />
                    ) : (
                      letters[idx]
                    )}
                  </span>
                  <span className="flex-1">{opt}</span>
                </button>
              );
            })}
          </div>

          {!checked ? (
            <button
              type="button"
              disabled={selected === null}
              onClick={() => setChecked(true)}
              className="w-full rounded-lg bg-[var(--pen-blue)] py-2.5 text-sm font-medium text-white disabled:opacity-40 hover:opacity-90 transition-opacity"
            >
              Check answer
            </button>
          ) : (
            <motion.div
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              className="rounded-xl bg-[var(--paper)] border border-[var(--rule)] p-4 text-sm space-y-2"
            >
              <div
                className={`font-semibold ${
                  selected === sample.correct_index ? "text-[var(--pass)]" : "text-[var(--pen-red)]"
                }`}
              >
                {selected === sample.correct_index
                  ? "Sahi jawab!"
                  : "Ghalat — examiner note dekhein:"}
              </div>
              <p className="text-[var(--ink-muted)]">{sample.explanation}</p>
            </motion.div>
          )}
        </motion.section>
      </main>
    </div>
  );
}
