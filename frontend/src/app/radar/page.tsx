"use client";

import { motion } from "framer-motion";
import { ExternalLink, Newspaper } from "lucide-react";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/ui/AppShell";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/StateViews";
import { apiFetch, NewsCard } from "@/lib/api";

export default function RadarPage() {
  const [items, setItems] = useState<NewsCard[]>([]);
  const [filter, setFilter] = useState<string>("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    apiFetch<NewsCard[]>("/api/news")
      .then(setItems)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load news"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const topics = ["All", ...Array.from(new Set(items.map((i) => i.topic_name)))];
  const visible = filter === "All" ? items : items.filter((i) => i.topic_name === filter);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="font-heading text-3xl font-bold">News Radar</h1>
          <p className="text-sm text-[var(--ink-muted)] mt-1">
            Aapke topic se mutalliq taaza summaries (40 alfaaz se kam) aur asli source links.
          </p>
        </div>

        {loading && <LoadingState message="Taaza khabrein load ho rahi hain..." />}
        {!loading && error && <ErrorState onRetry={load} />}
        {!loading && !error && items.length === 0 && (
          <EmptyState
            message="Abhi Radar par koi news item nahi."
            ctaHref="/today"
            ctaLabel="Today par jayein"
          />
        )}

        {!loading && !error && items.length > 0 && (
          <>
            <div className="flex flex-wrap gap-2">
              {topics.map((tp) => (
                <button
                  key={tp}
                  type="button"
                  onClick={() => setFilter(tp)}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-medium border transition-colors ${
                    filter === tp
                      ? "border-[var(--pen-blue)] bg-[var(--pen-blue)] text-white"
                      : "border-[var(--rule)] bg-[var(--sheet)] hover:border-[var(--pen-blue)]"
                  }`}
                >
                  {tp}
                </button>
              ))}
            </div>

            <div className="grid gap-4 max-w-3xl">
              {visible.map((item, idx) => (
                <motion.a
                  key={item.id}
                  href={item.url}
                  target="_blank"
                  rel="noreferrer"
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: idx * 0.04 }}
                  className="answer-sheet rounded-xl p-5 hover:border-[var(--pen-blue)] transition-colors block"
                >
                  <div className="flex items-center justify-between text-xs font-mono text-[var(--pen-blue)] mb-2">
                    <span className="inline-flex items-center gap-1.5">
                      <Newspaper className="h-3.5 w-3.5" />
                      {item.source}
                    </span>
                    <span className="text-[var(--ink-muted)]">
                      {item.published_at ? new Date(item.published_at).toLocaleDateString() : "Recent"}
                    </span>
                  </div>
                  <h2 className="font-heading text-lg font-bold mb-1.5">{item.title}</h2>
                  <p className="text-sm text-[var(--ink-muted)] mb-3 max-w-[65ch]">{item.summary}</p>
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-[var(--pen-blue)]">
                    Asli article parhein
                    <ExternalLink className="h-3.5 w-3.5" />
                  </span>
                </motion.a>
              ))}
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
