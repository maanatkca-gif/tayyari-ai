export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface SkillStatus {
  skill_id: number;
  name: string;
  topic_name: string;
  mastery: number;
  bubbles: number;
  label: "weak" | "developing" | "strong";
  due_today: boolean;
  attempts: number;
  difficulty: number;
  due_at: string;
}

export interface NewsCard {
  id: number;
  title: string;
  summary: string;
  source: string;
  url: string;
  published_at: string | null;
  topic_name: string;
}

export interface TodayData {
  profile: {
    user_id: string;
    role: string;
    level: string;
    goal: string;
    language: string;
    minutes_per_day: number;
    timer_enabled: boolean;
    topic_name: string;
  };
  focus_skill: SkillStatus | null;
  skills: SkillStatus[];
  radar: NewsCard[];
  due_count: number;
}

export interface QuizQuestion {
  id: number;
  skill_id: number;
  type: string;
  stem: string;
  options: string[];
  difficulty: number;
}

export interface CreateQuizResponse {
  session_id: number;
  mode: string;
  questions: QuizQuestion[];
  timer_enabled: boolean;
  quota_exhausted: boolean;
}

export interface SubmitAnswerResponse {
  question_id: number;
  is_correct: boolean;
  score: number;
  correct_index: number;
  explanation: string;
  feedback: string;
  source_urls: { title: string; url: string }[];
  updated_skill: SkillStatus;
}

export interface QuizResult {
  session_id: number;
  mode: string;
  total_questions: number;
  answered_count: number;
  score_percent: number;
  weak_skills: SkillStatus[];
  next_recommendation: string;
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Demo-User": "demo-user",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}
