"use client";

import { Download, Save, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/ui/AppShell";
import { ErrorState, LoadingState } from "@/components/ui/StateViews";
import { API_BASE, apiFetch } from "@/lib/api";

interface UserSettings {
  user_id: string;
  role: string;
  level: string;
  goal: string;
  language: "English" | "Roman Urdu";
  minutes_per_day: number;
  timer_enabled: boolean;
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<UserSettings>("/api/settings")
      .then(setSettings)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load settings"))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async () => {
    if (!settings) return;
    setSavedMsg(null);
    await apiFetch("/api/settings", {
      method: "PATCH",
      body: JSON.stringify({
        language: settings.language,
        minutes_per_day: settings.minutes_per_day,
        timer_enabled: settings.timer_enabled,
        goal: settings.goal,
      }),
    });
    setSavedMsg("Settings save ho gayin!");
  };

  const handleExport = async () => {
    const res = await fetch(`${API_BASE}/api/settings/export`, {
      headers: { "X-Demo-User": "demo-user" },
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "tayyari-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDelete = async () => {
    if (!confirm("Kya aap waqai apna local account data delete karna chahte hain?")) return;
    await apiFetch("/api/settings/account", { method: "DELETE" });
    setSavedMsg("Account data delete ho gaya.");
  };

  return (
    <AppShell>
      {loading && <LoadingState message="Settings load ho rahi hain..." />}
      {!loading && error && <ErrorState message={error} />}
      {!loading && !error && settings && (
        <div className="max-w-xl space-y-6">
          <h1 className="font-heading text-3xl font-bold">Settings</h1>

          <div className="answer-sheet rounded-2xl p-6 space-y-5">
            <div>
              <label className="block text-sm font-medium mb-1.5">Language</label>
              <select
                value={settings.language}
                onChange={(e) =>
                  setSettings({ ...settings, language: e.target.value as "English" | "Roman Urdu" })
                }
                className="w-full rounded-xl border border-[var(--rule)] bg-[var(--paper)] px-3.5 py-2.5 text-sm"
              >
                <option value="English">English</option>
                <option value="Roman Urdu">Roman Urdu</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1.5">
                Daily Study Minutes: <span className="font-mono">{settings.minutes_per_day} min</span>
              </label>
              <input
                type="range"
                min={10}
                max={90}
                step={5}
                value={settings.minutes_per_day}
                onChange={(e) =>
                  setSettings({ ...settings, minutes_per_day: Number(e.target.value) })
                }
                className="w-full accent-[var(--pen-blue)]"
              />
            </div>

            <div className="flex items-center justify-between">
              <div>
                <div className="text-sm font-medium">Quiz Timer</div>
                <div className="text-xs text-[var(--ink-muted)]">
                  Anxiety kam karne ke liye timer band kar sakte hain
                </div>
              </div>
              <input
                type="checkbox"
                checked={settings.timer_enabled}
                onChange={(e) => setSettings({ ...settings, timer_enabled: e.target.checked })}
                className="h-4 w-4 accent-[var(--pen-blue)]"
              />
            </div>

            {savedMsg && <p className="text-sm text-[var(--pass)] font-medium">{savedMsg}</p>}

            <button
              type="button"
              onClick={handleSave}
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--pen-blue)] px-4 py-2.5 text-sm font-medium text-white hover:opacity-90"
            >
              <Save className="h-4 w-4" />
              Save Settings
            </button>
          </div>

          <div className="answer-sheet rounded-2xl p-6 flex flex-wrap gap-3 justify-between">
            <button
              type="button"
              onClick={handleExport}
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--rule)] px-4 py-2 text-sm font-medium hover:border-[var(--pen-blue)]"
            >
              <Download className="h-4 w-4" />
              Export My Data (JSON)
            </button>

            <button
              type="button"
              onClick={handleDelete}
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--pen-red)]/40 text-[var(--pen-red)] px-4 py-2 text-sm font-medium hover:bg-[var(--pen-red)]/10"
            >
              <Trash2 className="h-4 w-4" />
              Delete Account Data
            </button>
          </div>
        </div>
      )}
    </AppShell>
  );
}
