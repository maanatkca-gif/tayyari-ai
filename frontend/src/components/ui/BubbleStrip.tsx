"use client";

import { motion, useReducedMotion } from "framer-motion";

interface BubbleStripProps {
  filled: number; // 0..5
  total?: number;
  label?: "weak" | "developing" | "strong";
  dueToday?: boolean;
  size?: "sm" | "md";
}

export function BubbleStrip({
  filled,
  total = 5,
  label,
  dueToday = false,
  size = "md",
}: BubbleStripProps) {
  const shouldReduceMotion = useReducedMotion();
  const dotSize = size === "sm" ? "h-2.5 w-2.5" : "h-3.5 w-3.5";

  const labelText = label
    ? dueToday && label === "weak"
      ? "weak, aaj review"
      : label
    : null;

  const badgeTone =
    label === "strong"
      ? "text-[var(--pass)]"
      : label === "weak"
        ? "text-[var(--pen-red)]"
        : "text-[var(--pen-blue)]";

  return (
    <div className="inline-flex items-center gap-3">
      <div
        className="inline-flex items-center gap-1.5"
        role="img"
        aria-label={`${filled} out of ${total} mastery bubbles${labelText ? `, ${labelText}` : ""}`}
      >
        {Array.from({ length: total }).map((_, idx) => {
          const isFilled = idx < filled;
          return (
            <motion.span
              key={idx}
              initial={shouldReduceMotion ? false : { scale: 0.65, opacity: 0.5 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{
                type: "spring",
                stiffness: 420,
                damping: 26,
                delay: shouldReduceMotion ? 0 : idx * 0.045,
              }}
              className={`${dotSize} rounded-full border transition-colors ${
                isFilled
                  ? "border-[var(--pen-blue)] bg-[var(--pen-blue)] shadow-[0_0_0_2px_rgba(35,54,160,0.08)]"
                  : "border-[var(--ink-muted)]/45 bg-transparent"
              }`}
            />
          );
        })}
      </div>
      {labelText && (
        <span className={`font-mono text-xs font-medium tracking-tight ${badgeTone}`}>
          {labelText}
        </span>
      )}
    </div>
  );
}
