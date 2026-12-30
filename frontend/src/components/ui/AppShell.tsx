"use client";

import {
  BarChart3,
  BookCheck,
  CalendarCheck,
  Moon,
  Newspaper,
  Settings,
  Sun,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

const NAV_ITEMS = [
  { href: "/today", label: "Today", icon: CalendarCheck },
  { href: "/practice", label: "Practice", icon: BookCheck },
  { href: "/radar", label: "Radar", icon: Newspaper },
  { href: "/progress", label: "Progress", icon: BarChart3 },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [dark, setDark] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem("tayyari-theme");
    const isDark = saved === "dark";
    setDark(isDark);
    document.documentElement.classList.toggle("dark", isDark);
  }, []);

  const toggleTheme = () => {
    const next = !dark;
    setDark(next);
    document.documentElement.classList.toggle("dark", next);
    localStorage.setItem("tayyari-theme", next ? "dark" : "light");
  };

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-[var(--paper)] text-[var(--ink)]">
      {/* Desktop Side Navigation */}
      <aside className="hidden md:flex md:w-60 md:flex-col md:justify-between border-r border-[var(--rule)] bg-[var(--sheet)] p-5 shrink-0 sticky top-0 h-screen">
        <div>
          <Link href="/" className="flex items-center gap-2.5 mb-8">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--pen-blue)] text-white font-heading font-bold text-sm">
              T
            </span>
            <div>
              <div className="font-heading font-bold text-base leading-none">Tayyari AI</div>
              <div className="text-[11px] text-[var(--ink-muted)] mt-0.5">Answer Sheet Tutor</div>
            </div>
          </Link>

          <nav className="space-y-1" aria-label="Primary">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    active
                      ? "bg-[var(--paper)] text-[var(--pen-blue)] border-l-2 border-l-[var(--pen-blue)]"
                      : "text-[var(--ink-muted)] hover:text-[var(--ink)] hover:bg-[var(--paper)]/60"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="space-y-1.5 pt-4 border-t border-[var(--rule)]">
          <Link
            href="/settings"
            className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
              pathname.startsWith("/settings")
                ? "bg-[var(--paper)] text-[var(--pen-blue)]"
                : "text-[var(--ink-muted)] hover:text-[var(--ink)]"
            }`}
          >
            <Settings className="h-4 w-4" />
            Settings
          </Link>
          <button
            onClick={toggleTheme}
            className="w-full flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-[var(--ink-muted)] hover:text-[var(--ink)] hover:bg-[var(--paper)]/60 transition-colors"
            aria-label="Toggle color theme"
          >
            {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            {dark ? "Light Paper" : "Dark Sheet"}
          </button>
        </div>
      </aside>

      {/* Main Content (left-aligned per Design.md) */}
      <main className="flex-1 pb-24 md:pb-12 px-4 sm:px-8 lg:px-12 py-8 max-w-5xl">
        {children}
      </main>

      {/* Mobile Bottom Bar */}
      <nav
        aria-label="Mobile Navigation"
        className="md:hidden fixed bottom-0 inset-x-0 border-t border-[var(--rule)] bg-[var(--sheet)]/95 backdrop-blur flex justify-around py-2 z-40"
      >
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex flex-col items-center gap-0.5 px-3 py-1 text-xs font-medium ${
                active ? "text-[var(--pen-blue)]" : "text-[var(--ink-muted)]"
              }`}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
