"""Pydantic schemas for all LLM agent outputs."""

from typing import Literal

from pydantic import BaseModel, Field


class ProfileSkillOut(BaseModel):
    name: str
    weight: float = Field(ge=0.1, le=5.0, default=1.0)
    prerequisite_names: list[str] = Field(default_factory=list)


class ProfilerOutput(BaseModel):
    skills: list[ProfileSkillOut] = Field(min_length=5, max_length=10)


class StudyPlanDay(BaseModel):
    day: int = Field(ge=1)
    skill: str
    activity: Literal["lesson", "quiz", "review", "mock"]
    minutes: int = Field(ge=5, le=180)


class PlannerOutput(BaseModel):
    days: list[StudyPlanDay]


class SourceExcerpt(BaseModel):
    id: int
    url: str
    title: str
    published_at: str | None = None
    excerpt: str


class LessonSection(BaseModel):
    heading: str
    body: str
    source_ids: list[int] = Field(default_factory=list)


class TutorOutput(BaseModel):
    title: str
    sections: list[LessonSection]
    example: str
    common_mistakes: list[str] = Field(default_factory=list)


class GeneratedQuestion(BaseModel):
    type: Literal["mcq", "short", "scenario"] = "mcq"
    stem: str
    options: list[str] = Field(default_factory=list)
    correct_index: int = 0
    rubric: str | None = None
    explanation: str
    difficulty: int = Field(ge=1, le=5, default=2)
    source_ids: list[int] = Field(default_factory=list)


class QuizMakerOutput(BaseModel):
    questions: list[GeneratedQuestion]


class VerifierResultItem(BaseModel):
    question_no: int
    answer_index: int
    ambiguous: bool = False
    reason: str = ""


class VerifierOutput(BaseModel):
    results: list[VerifierResultItem]


class EvaluatorOutput(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    strengths: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    feedback: str


class NewsSummaryItem(BaseModel):
    document_id: int
    summary: str


class NewsSummaryBatchOutput(BaseModel):
    items: list[NewsSummaryItem]
