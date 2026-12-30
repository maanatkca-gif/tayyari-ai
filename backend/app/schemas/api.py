"""Pydantic schemas for FastAPI REST endpoints."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class OnboardingRequest(BaseModel):
    role: Literal["student", "graduate", "professional"] = "student"
    level: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    goal: str = Field(min_length=2, max_length=200)
    topic: str = Field(min_length=2, max_length=120)
    minutes_per_day: int = Field(ge=10, le=180, default=25)
    deadline: str | None = None
    language: Literal["English", "Roman Urdu"] = "English"


class SkillStatusOut(BaseModel):
    skill_id: int
    name: str
    topic_name: str
    mastery: float
    bubbles: int = Field(ge=0, le=5)
    label: Literal["weak", "developing", "strong"]
    due_today: bool
    attempts: int
    difficulty: int
    due_at: datetime


class NewsCardOut(BaseModel):
    id: int
    title: str
    summary: str
    source: str
    url: str
    published_at: datetime | None = None
    topic_name: str


class TodayResponse(BaseModel):
    profile: dict[str, Any]
    focus_skill: SkillStatusOut | None = None
    skills: list[SkillStatusOut]
    radar: list[NewsCardOut]
    due_count: int


class PlanResponse(BaseModel):
    version: int
    days: list[dict[str, Any]]


class LessonResponse(BaseModel):
    skill_id: int
    skill_name: str
    level: str
    language: str
    content: dict[str, Any]
    sources: list[dict[str, Any]]


class CreateQuizRequest(BaseModel):
    skill_id: int | None = None
    mode: Literal["diagnostic", "practice", "review"] = "practice"
    count: int = Field(ge=1, le=15, default=5)


class QuizQuestionPublic(BaseModel):
    id: int
    skill_id: int
    type: str
    stem: str
    options: list[str]
    difficulty: int
    # Note: correct_index and explanation are intentionally omitted before submission!


class CreateQuizResponse(BaseModel):
    session_id: int
    mode: str
    questions: list[QuizQuestionPublic]
    timer_enabled: bool = True
    quota_exhausted: bool = False


class SubmitAnswerRequest(BaseModel):
    question_id: int
    answer: str
    seconds: int = Field(ge=0, le=3600, default=15)


class SubmitAnswerResponse(BaseModel):
    question_id: int
    is_correct: bool
    score: float
    correct_index: int
    explanation: str
    feedback: str
    source_urls: list[dict[str, str]]
    updated_skill: SkillStatusOut


class QuizResultResponse(BaseModel):
    session_id: int
    mode: str
    total_questions: int
    answered_count: int
    score_percent: int
    weak_skills: list[SkillStatusOut]
    next_recommendation: str


class ReportQuestionRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


class ProgressResponse(BaseModel):
    skills: list[SkillStatusOut]
    weekly_trend: list[dict[str, Any]]
    total_attempts: int
    average_mastery: float


class SettingsUpdateRequest(BaseModel):
    language: Literal["English", "Roman Urdu"] | None = None
    minutes_per_day: int | None = Field(default=None, ge=10, le=180)
    timer_enabled: bool | None = None
    goal: str | None = Field(default=None, min_length=2, max_length=200)
