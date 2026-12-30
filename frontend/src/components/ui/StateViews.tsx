"use client";

import { motion } from "framer-motion";
import { AlertCircle, BookOpen, RefreshCw, Sparkles } from "lucide-react";
import Link from "next/link";

export function LoadingState({
  message = "Sawal check ho rahe hain. Taqreeban aik minute.",
}: {
  message?: string;
}) {
  return (
    <div className="answer-sheet rounded-xl p-8 max-w-2xl">
      <div className="flex items-center gap-3 mb-5">
        <div className="flex gap-1.5">
          {[0, 1, 2, 3, 4].map((i) => (
            <motion.span
              key={i}
              animate={{ scale: [1, 1.25, 1], opacity: [0.35, 1, 0.35] }}
              transition={{ repeat: Infinity, duration: 1.2, delay: i * 0.14 }}
              className="h-3 w-3 rounded-full bg-[var(--pen-blue)]"
            />
          ))}
        </div>
        <p className="text-sm font-medium text-[var(--ink)]">{message}</p>
      </div>
      <div className="space-y-3">
        <div className="h-4 w-3/4 rounded bg-[var(--rule)] animate-pulse" />
        <div className="h-4 w-1/2 rounded bg-[var(--rule)] animate-pulse" />
        <div className="h-10 w-full rounded-lg bg-[var(--rule)]/70 animate-pulse mt-4" />
      </div>
    </div>
  );
}

export function EmptyState({
  message = "Abhi koi quiz nahi. Diagnostic se shuru karein.",
  ctaHref = "/onboarding",
  ctaLabel = "Diagnostic shuru karein",
}: {
  message?: string;
  ctaHref?: string;
  ctaLabel?: string;
}) {
  return (
    <div className="answer-sheet rounded-xl p-8 max-w-2xl text-left">
      <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-[var(--paper)] border border-[var(--rule)] text-[var(--pen-blue)] mb-4">
        <BookOpen className="h-5 w-5" />
      </div>
      <h3 className="font-heading text-xl font-semibold mb-2">Khaali Answer Sheet</h3>
      <p className="text-[var(--ink-muted)] mb-5 max-w-[60ch]">{message}</p>
      <Link
        href={ctaHref}
        className="inline-flex items-center gap-2 rounded-lg bg-[var(--pen-blue)] px-4 py-2.5 text-sm font-medium text-white hover:opacity-90 transition-opacity"
      >
        {ctaLabel}
      </Link>
    </div>
  );
}

export function ErrorState({
  message = "Sources load nahi hue. Dobara try karein.",
  onRetry,
}: {
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <div className="answer-sheet rounded-xl p-6 max-w-2xl border-l-4 border-l-[var(--pen-red)]">
      <div className="flex items-start gap-3">
        <AlertCircle className="h-5 w-5 text-[var(--pen-red)] mt-0.5 shrink-0" />
        <div className="space-y-3">
          <p className="font-medium text-[var(--ink)]">{message}</p>
          {onRetry && (
            <button
              onClick={onRetry}
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--rule)] px-3.5 py-2 text-sm font-medium hover:bg-[var(--paper)] transition-colors"
            >
              <RefreshCw className="h-4 w-4" />
              Dobara try karein
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export function QuotaExhaustedBanner() {
  return (
    <div className="rounded-xl border border-[var(--marker)] bg-[var(--marker)]/25 px-4 py-3 text-sm text-[var(--ink)] flex items-center gap-2.5 mb-5 max-w-2xl">
      <Sparkles className="h-4 w-4 shrink-0 text-[var(--pen-blue)]" />
      <span>Aaj naye sawal nahi ban sakte. Saved sawalon se practice karein.</span>
    </div>
  );
}
