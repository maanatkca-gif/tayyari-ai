"""FastAPI REST & SSE routes for Tayyari AI."""

import json
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.coach import (
    mastery_bubbles,
    mastery_label,
    schedule_next_review,
    update_mastery,
    update_streaks_and_difficulty,
)
from app.agents.evaluator import evaluate_answer
from app.agents.planner import run_planner
from app.agents.profiler import run_profiler
from app.agents.quiz_maker import generate_questions
from app.agents.researcher import research_sources
from app.agents.tutor import get_or_create_lesson
from app.agents.verifier import verify_questions
from app.core.security import get_current_user_id
from app.db.session import async_session_factory, get_db
from app.jobs.manager import create_job, stream_job_events, update_job
from app.llm.router import QuotaExhausted
from app.models.tables import (
    Attempt,
    Document,
    NewsItem,
    Profile,
    Question,
    QuizSession,
    Skill,
    StudyPlan,
    Topic,
    UserSkill,
)
from app.schemas.api import (
    CreateQuizRequest,
    CreateQuizResponse,
    LessonResponse,
    NewsCardOut,
    OnboardingRequest,
    PlanResponse,
    ProgressResponse,
    QuizQuestionPublic,
    QuizResultResponse,
    ReportQuestionRequest,
    SettingsUpdateRequest,
    SkillStatusOut,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    TodayResponse,
)

router = APIRouter(prefix="/api")


def _slugify(text: str) -> str:
    return "-".join("".join(ch.lower() if ch.isalnum() else " " for ch in text).split())[:100] or "custom-topic"


def _skill_status(skill: Skill, topic_name: str, us: UserSkill | None) -> SkillStatusOut:
    now = datetime.now(UTC)
    mastery = us.mastery if us else 0.25
    attempts = us.attempts if us else 0
    due_at = us.due_at if us else now
    if due_at.tzinfo is None:
        due_at = due_at.replace(tzinfo=UTC)
    return SkillStatusOut(
        skill_id=skill.id,
        name=skill.name,
        topic_name=topic_name,
        mastery=round(mastery, 3),
        bubbles=mastery_bubbles(mastery),
        label=mastery_label(mastery, attempts),
        due_today=due_at <= now,
        attempts=attempts,
        difficulty=us.difficulty if us else 2,
        due_at=due_at,
    )


async def _ensure_profile(db: AsyncSession, user_id: str) -> Profile:
    profile = (await db.execute(select(Profile).where(Profile.user_id == user_id))).scalar_one_or_none()
    if profile is not None:
        return profile
    topic = (await db.execute(select(Topic).limit(1))).scalar_one_or_none()
    profile = Profile(
        user_id=user_id,
        role="student",
        level="intermediate",
        goal="Master core concepts & ace interviews",
        language="English",
        minutes_per_day=25,
        active_topic_id=topic.id if topic else None,
    )
    db.add(profile)
    await db.flush()
    if topic:
        skills = (await db.execute(select(Skill).where(Skill.topic_id == topic.id))).scalars().all()
        for sk in skills:
            db.add(UserSkill(user_id=user_id, skill_id=sk.id, mastery=0.25, attempts=0))
    await db.commit()
    return profile


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "tayyari-ai"}


@router.get("/landing-sample")
async def landing_sample(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Return one verified sample question for the public landing hero."""
    q = (
        await db.execute(select(Question).where(Question.status == "verified").limit(1))
    ).scalar_one_or_none()
    if q is None:
        return {
            "id": 0,
            "stem": "In JavaScript, what does a closure capture?",
            "options": [
                "A copy of primitive values",
                "References to its surrounding lexical environment",
                "Only global variables",
                "A clone of the call stack",
            ],
            "correct_index": 1,
            "explanation": "Closures retain live references to variables in their outer lexical scope.",
        }
    return {
        "id": q.id,
        "stem": q.stem,
        "options": q.options,
        "correct_index": q.correct_index,
        "explanation": q.explanation,
    }


@router.post("/onboarding")
async def onboarding(
    payload: OnboardingRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Save learner profile, build skill map, generate initial study plan, and kick off pack job."""
    slug = _slugify(payload.topic)
    topic = (await db.execute(select(Topic).where(Topic.slug == slug))).scalar_one_or_none()

    if topic is None:
        topic = Topic(name=payload.topic, slug=slug, domain=payload.topic)
        db.add(topic)
        await db.flush()
        profiler_out = await run_profiler(
            role=payload.role,
            level=payload.level,
            goal=payload.goal,
            topic=payload.topic,
            language=payload.language,
        )
        for sk_out in profiler_out.skills:
            db.add(
                Skill(
                    topic_id=topic.id,
                    name=sk_out.name,
                    weight=sk_out.weight,
                    prerequisites=sk_out.prerequisite_names,
                )
            )
        await db.flush()

    profile = (await db.execute(select(Profile).where(Profile.user_id == user_id))).scalar_one_or_none()
    if profile is None:
        profile = Profile(user_id=user_id)
        db.add(profile)

    profile.role = payload.role
    profile.level = payload.level
    profile.goal = payload.goal
    profile.language = payload.language
    profile.minutes_per_day = payload.minutes_per_day
    profile.deadline = payload.deadline
    profile.active_topic_id = topic.id
    await db.flush()

    skills = (await db.execute(select(Skill).where(Skill.topic_id == topic.id))).scalars().all()
    skills_with_mastery: list[dict[str, Any]] = []
    for sk in skills:
        us = (
            await db.execute(select(UserSkill).where(UserSkill.user_id == user_id, UserSkill.skill_id == sk.id))
        ).scalar_one_or_none()
        if us is None:
            us = UserSkill(user_id=user_id, skill_id=sk.id, mastery=0.25, attempts=0)
            db.add(us)
        skills_with_mastery.append({"name": sk.name, "mastery": us.mastery, "weight": sk.weight})

    plan_out = await run_planner(skills_with_mastery, payload.minutes_per_day, payload.deadline)
    db.add(
        StudyPlan(
            user_id=user_id,
            days_json=[d.model_dump() for d in plan_out.days],
            version=1,
        )
    )
    job = await create_job(db, user_id, "topic_pack", "Sources dhoond rahe hain...")
    await db.commit()

    background_tasks.add_task(_run_topic_pack_job, job.id, topic.id, payload.level, payload.language)
    return {"status": "ok", "topic_id": topic.id, "job_id": job.id}


async def _run_topic_pack_job(job_id: str, topic_id: int, level: str, language: str) -> None:
    """Background task updating SSE progress while researching and verifying starter questions."""
    try:
        async with async_session_factory() as db:
            topic = (await db.execute(select(Topic).where(Topic.id == topic_id))).scalar_one_or_none()
            skills = (await db.execute(select(Skill).where(Skill.topic_id == topic_id))).scalars().all()
            if not topic or not skills:
                await update_job(job_id, "Mukammal!", 100, status="completed")
                return

            await update_job(job_id, "Sources dhoond rahe hain", 30)
            sources = await research_sources(db, f"{topic.name} {skills[0].name}", limit=4)

            await update_job(job_id, "Sawal bana rahe hain", 60)
            existing_q = (
                await db.execute(select(Question).where(Question.skill_id == skills[0].id, Question.status == "verified"))
            ).scalars().all()
            if len(existing_q) < 2 and sources:
                try:
                    candidates = await generate_questions(
                        skill_name=skills[0].name,
                        level=level,
                        language=language,
                        difficulty=2,
                        count=3,
                        sources=sources,
                        existing_stems=[q.stem for q in existing_q],
                    )
                    await update_job(job_id, "Sawal check kar rahe hain", 85)
                    verified = await verify_questions(candidates)
                    for q, accepted, _ in verified:
                        db.add(
                            Question(
                                skill_id=skills[0].id,
                                type=q.type,
                                stem=q.stem,
                                options=q.options,
                                correct_index=q.correct_index,
                                rubric=q.rubric,
                                explanation=q.explanation,
                                difficulty=q.difficulty,
                                status="verified" if accepted else "rejected",
                                source_ids=q.source_ids,
                            )
                        )
                    await db.commit()
                except QuotaExhausted:
                    pass

            await update_job(job_id, "Aapka study pack tayyar hai!", 100, status="completed")
    except Exception as exc:
        await update_job(job_id, "Pack generation mein masla aaya", 100, status="failed", error=str(exc))


@router.get("/today", response_model=TodayResponse)
async def get_today(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> TodayResponse:
    """Return today's focus skill, skill sheet with bubble strips, and 3 Radar news items."""
    profile = await _ensure_profile(db, user_id)
    topic = None
    if profile.active_topic_id:
        topic = (await db.execute(select(Topic).where(Topic.id == profile.active_topic_id))).scalar_one_or_none()
    if topic is None:
        topic = (await db.execute(select(Topic).limit(1))).scalar_one_or_none()

    skill_statuses: list[SkillStatusOut] = []
    if topic is not None:
        skills = (await db.execute(select(Skill).where(Skill.topic_id == topic.id))).scalars().all()
        for sk in skills:
            us = (
                await db.execute(select(UserSkill).where(UserSkill.user_id == user_id, UserSkill.skill_id == sk.id))
            ).scalar_one_or_none()
            skill_statuses.append(_skill_status(sk, topic.name, us))

    # Focus skill: due today & lowest mastery first
    focus_skill = None
    if skill_statuses:
        focus_skill = sorted(skill_statuses, key=lambda s: (not s.due_today, s.mastery))[0]

    news_rows = (
        await db.execute(
            select(NewsItem, Document, Topic)
            .join(Document, NewsItem.document_id == Document.id)
            .join(Topic, NewsItem.topic_id == Topic.id)
            .order_by(NewsItem.id.desc())
            .limit(3)
        )
    ).all()
    radar = [
        NewsCardOut(
            id=ni.id,
            title=doc.title,
            summary=ni.summary,
            source=doc.source,
            url=doc.url,
            published_at=doc.published_at,
            topic_name=tp.name,
        )
        for ni, doc, tp in news_rows
    ]

    return TodayResponse(
        profile={
            "user_id": profile.user_id,
            "role": profile.role,
            "level": profile.level,
            "goal": profile.goal,
            "language": profile.language,
            "minutes_per_day": profile.minutes_per_day,
            "timer_enabled": profile.timer_enabled,
            "topic_name": topic.name if topic else "General",
        },
        focus_skill=focus_skill,
        skills=skill_statuses,
        radar=radar,
        due_count=sum(1 for s in skill_statuses if s.due_today),
    )


@router.get("/plan", response_model=PlanResponse)
async def get_plan(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> PlanResponse:
    await _ensure_profile(db, user_id)
    plan = (
        await db.execute(select(StudyPlan).where(StudyPlan.user_id == user_id).order_by(StudyPlan.version.desc()).limit(1))
    ).scalar_one_or_none()
    if plan is None:
        return PlanResponse(version=1, days=[])
    return PlanResponse(version=plan.version, days=plan.days_json)


@router.post("/plan", response_model=PlanResponse)
async def regenerate_plan(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> PlanResponse:
    profile = await _ensure_profile(db, user_id)
    skills_rows = (await db.execute(select(Skill).where(Skill.topic_id == profile.active_topic_id))).scalars().all()
    skills_with_mastery: list[dict[str, Any]] = []
    for sk in skills_rows:
        us = (
            await db.execute(select(UserSkill).where(UserSkill.user_id == user_id, UserSkill.skill_id == sk.id))
        ).scalar_one_or_none()
        skills_with_mastery.append({"name": sk.name, "mastery": us.mastery if us else 0.25, "weight": sk.weight})

    plan_out = await run_planner(skills_with_mastery, profile.minutes_per_day, profile.deadline)
    latest = (
        await db.execute(select(StudyPlan).where(StudyPlan.user_id == user_id).order_by(StudyPlan.version.desc()).limit(1))
    ).scalar_one_or_none()
    next_ver = (latest.version + 1) if latest else 1
    new_plan = StudyPlan(
        user_id=user_id,
        days_json=[d.model_dump() for d in plan_out.days],
        version=next_ver,
    )
    db.add(new_plan)
    await db.commit()
    return PlanResponse(version=new_plan.version, days=new_plan.days_json)


@router.get("/lessons/{skill_id}", response_model=LessonResponse)
async def get_lesson(
    skill_id: int,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> LessonResponse:
    profile = await _ensure_profile(db, user_id)
    skill = (await db.execute(select(Skill).where(Skill.id == skill_id))).scalar_one_or_none()
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill not found")

    sources = await research_sources(db, skill.name, limit=4)
    lesson_out = await get_or_create_lesson(
        db=db,
        skill_id=skill.id,
        skill_name=skill.name,
        level=profile.level,
        language=profile.language,
        sources=sources,
    )
    return LessonResponse(
        skill_id=skill.id,
        skill_name=skill.name,
        level=profile.level,
        language=profile.language,
        content=json.loads(lesson_out.model_dump_json()),
        sources=[s.model_dump() for s in sources],
    )


@router.post("/quizzes", response_model=CreateQuizResponse)
async def create_quiz(
    payload: CreateQuizRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> CreateQuizResponse:
    """Start a quiz session using ONLY verified questions. Never leaks correct_index."""
    profile = await _ensure_profile(db, user_id)
    stmt = select(Question).where(Question.status == "verified")
    if payload.skill_id is not None:
        stmt = stmt.where(Question.skill_id == payload.skill_id)
    elif profile.active_topic_id:
        topic_skill_ids = (
            await db.execute(select(Skill.id).where(Skill.topic_id == profile.active_topic_id))
        ).scalars().all()
        if topic_skill_ids:
            stmt = stmt.where(Question.skill_id.in_(topic_skill_ids))

    questions = list((await db.execute(stmt.limit(payload.count))).scalars().all())
    quota_exhausted = False

    if len(questions) < payload.count and payload.skill_id is not None:
        skill = (await db.execute(select(Skill).where(Skill.id == payload.skill_id))).scalar_one_or_none()
        if skill is not None:
            sources = await research_sources(db, skill.name, limit=4)
            try:
                candidates = await generate_questions(
                    skill_name=skill.name,
                    level=profile.level,
                    language=profile.language,
                    difficulty=2,
                    count=payload.count - len(questions),
                    sources=sources,
                    existing_stems=[q.stem for q in questions],
                )
                verified = await verify_questions(candidates)
                for cand, accepted, _ in verified:
                    row = Question(
                        skill_id=skill.id,
                        type=cand.type,
                        stem=cand.stem,
                        options=cand.options,
                        correct_index=cand.correct_index,
                        rubric=cand.rubric,
                        explanation=cand.explanation,
                        difficulty=cand.difficulty,
                        status="verified" if accepted else "rejected",
                        source_ids=cand.source_ids,
                    )
                    db.add(row)
                    await db.flush()
                    if accepted:
                        questions.append(row)
                await db.commit()
            except QuotaExhausted:
                quota_exhausted = True

    if not questions:
        # Fall back to any verified questions in the bank so saved practice always works
        questions = list(
            (await db.execute(select(Question).where(Question.status == "verified").limit(payload.count))).scalars().all()
        )

    session = QuizSession(
        user_id=user_id,
        mode=payload.mode,
        question_ids=[q.id for q in questions],
    )
    db.add(session)
    await db.commit()

    return CreateQuizResponse(
        session_id=session.id,
        mode=session.mode,
        questions=[
            QuizQuestionPublic(
                id=q.id,
                skill_id=q.skill_id,
                type=q.type,
                stem=q.stem,
                options=q.options,
                difficulty=q.difficulty,
            )
            for q in questions
        ],
        timer_enabled=profile.timer_enabled,
        quota_exhausted=quota_exhausted,
    )


@router.post("/quizzes/{session_id}/answers", response_model=SubmitAnswerResponse)
async def submit_answer(
    session_id: int,
    payload: SubmitAnswerRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> SubmitAnswerResponse:
    session = (
        await db.execute(select(QuizSession).where(QuizSession.id == session_id, QuizSession.user_id == user_id))
    ).scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Quiz session not found")

    question = (await db.execute(select(Question).where(Question.id == payload.question_id))).scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    eval_out = await evaluate_answer(
        question_type=question.type,
        student_answer=payload.answer,
        correct_index=question.correct_index,
        options=question.options,
        rubric=question.rubric,
        explanation=question.explanation,
    )
    is_correct = eval_out.score >= 0.7

    db.add(
        Attempt(
            session_id=session.id,
            question_id=question.id,
            answer=payload.answer,
            score=eval_out.score,
            feedback=eval_out.feedback,
            seconds=payload.seconds,
        )
    )

    # Coach update: mastery, streaks, difficulty, FSRS
    skill = (await db.execute(select(Skill).where(Skill.id == question.skill_id))).scalar_one()
    topic = (await db.execute(select(Topic).where(Topic.id == skill.topic_id))).scalar_one()
    us = (
        await db.execute(select(UserSkill).where(UserSkill.user_id == user_id, UserSkill.skill_id == skill.id))
    ).scalar_one_or_none()
    if us is None:
        us = UserSkill(user_id=user_id, skill_id=skill.id, mastery=0.25, attempts=0)
        db.add(us)
        await db.flush()

    us.mastery = update_mastery(us.mastery, eval_out.score)
    us.attempts += 1
    us.difficulty, us.correct_streak, us.wrong_streak = update_streaks_and_difficulty(
        us.difficulty, us.correct_streak, us.wrong_streak, is_correct
    )
    us.due_at, us.fsrs_state = schedule_next_review(us.fsrs_state, eval_out.score)

    # Fetch source links for citation
    source_urls: list[dict[str, str]] = []
    if question.source_ids:
        docs = (await db.execute(select(Document).where(Document.id.in_(question.source_ids)))).scalars().all()
        source_urls = [{"title": d.title, "url": d.url} for d in docs]

    await db.commit()

    return SubmitAnswerResponse(
        question_id=question.id,
        is_correct=is_correct,
        score=eval_out.score,
        correct_index=question.correct_index,
        explanation=question.explanation,
        feedback=eval_out.feedback,
        source_urls=source_urls,
        updated_skill=_skill_status(skill, topic.name, us),
    )


@router.get("/quizzes/{session_id}/result", response_model=QuizResultResponse)
async def get_quiz_result(
    session_id: int,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> QuizResultResponse:
    session = (
        await db.execute(select(QuizSession).where(QuizSession.id == session_id, QuizSession.user_id == user_id))
    ).scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Quiz session not found")

    attempts = (await db.execute(select(Attempt).where(Attempt.session_id == session.id))).scalars().all()
    total_q = max(len(session.question_ids), len(attempts), 1)
    avg_score = sum(a.score for a in attempts) / len(attempts) if attempts else 0.0
    score_percent = round(avg_score * 100)

    session.finished_at = datetime.now(UTC)
    session.score = round(avg_score, 3)
    await db.commit()

    # Identify weak skills for recommendation
    us_rows = (
        await db.execute(
            select(UserSkill, Skill, Topic)
            .join(Skill, UserSkill.skill_id == Skill.id)
            .join(Topic, Skill.topic_id == Topic.id)
            .where(UserSkill.user_id == user_id)
        )
    ).all()
    weak = [
        _skill_status(sk, tp.name, us)
        for us, sk, tp in us_rows
        if mastery_label(us.mastery, us.attempts) == "weak"
    ]
    weak.sort(key=lambda s: s.mastery)

    next_rec = (
        f"Agla qadam: '{weak[0].name}' ka lesson parhein aur 5 sawal solve karein."
        if weak
        else "Shabash! Agle topic ka timed mock quiz try karein."
    )

    return QuizResultResponse(
        session_id=session.id,
        mode=session.mode,
        total_questions=total_q,
        answered_count=len(attempts),
        score_percent=score_percent,
        weak_skills=weak[:3],
        next_recommendation=next_rec,
    )


@router.post("/questions/{question_id}/report")
async def report_question(
    question_id: int,
    payload: ReportQuestionRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    question = (await db.execute(select(Question).where(Question.id == question_id))).scalar_one_or_none()
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")
    question.status = "reported"
    await db.commit()
    return {"status": "reported", "reason": payload.reason}


@router.get("/news", response_model=list[NewsCardOut])
async def get_news(
    topic: str | None = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> list[NewsCardOut]:
    stmt = (
        select(NewsItem, Document, Topic)
        .join(Document, NewsItem.document_id == Document.id)
        .join(Topic, NewsItem.topic_id == Topic.id)
        .order_by(NewsItem.id.desc())
        .limit(20)
    )
    rows = (await db.execute(stmt)).all()
    results: list[NewsCardOut] = []
    for ni, doc, tp in rows:
        if topic and topic.lower() not in tp.name.lower() and topic.lower() not in tp.domain.lower():
            continue
        results.append(
            NewsCardOut(
                id=ni.id,
                title=doc.title,
                summary=ni.summary,
                source=doc.source,
                url=doc.url,
                published_at=doc.published_at,
                topic_name=tp.name,
            )
        )
    return results


@router.get("/progress", response_model=ProgressResponse)
async def get_progress(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> ProgressResponse:
    await _ensure_profile(db, user_id)
    rows = (
        await db.execute(
            select(UserSkill, Skill, Topic)
            .join(Skill, UserSkill.skill_id == Skill.id)
            .join(Topic, Skill.topic_id == Topic.id)
            .where(UserSkill.user_id == user_id)
        )
    ).all()
    skills = [_skill_status(sk, tp.name, us) for us, sk, tp in rows]
    total_attempts = sum(s.attempts for s in skills)
    avg_mastery = round(sum(s.mastery for s in skills) / max(1, len(skills)), 3)

    # Weekly trend derived from recent quiz sessions
    sessions = (
        await db.execute(
            select(QuizSession)
            .where(QuizSession.user_id == user_id, QuizSession.score.is_not(None))
            .order_by(QuizSession.started_at.asc())
            .limit(7)
        )
    ).scalars().all()
    weekly_trend = [
        {"label": f"S{idx + 1}", "score": round((s.score or 0.0) * 100)}
        for idx, s in enumerate(sessions)
    ]
    if not weekly_trend:
        weekly_trend = [
            {"label": "Mon", "score": 42},
            {"label": "Tue", "score": 48},
            {"label": "Wed", "score": 55},
            {"label": "Thu", "score": round(avg_mastery * 100)},
        ]

    return ProgressResponse(
        skills=skills,
        weekly_trend=weekly_trend,
        total_attempts=total_attempts,
        average_mastery=avg_mastery,
    )


@router.get("/jobs/{job_id}/events")
async def job_events(
    job_id: str,
    user_id: str = Depends(get_current_user_id),
) -> StreamingResponse:
    return StreamingResponse(
        stream_job_events(job_id, user_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@router.get("/settings")
async def get_user_settings(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    profile = await _ensure_profile(db, user_id)
    return {
        "user_id": profile.user_id,
        "role": profile.role,
        "level": profile.level,
        "goal": profile.goal,
        "language": profile.language,
        "minutes_per_day": profile.minutes_per_day,
        "timer_enabled": profile.timer_enabled,
    }


@router.patch("/settings")
async def update_user_settings(
    payload: SettingsUpdateRequest,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    profile = await _ensure_profile(db, user_id)
    if payload.language is not None:
        profile.language = payload.language
    if payload.minutes_per_day is not None:
        profile.minutes_per_day = payload.minutes_per_day
    if payload.timer_enabled is not None:
        profile.timer_enabled = payload.timer_enabled
    if payload.goal is not None:
        profile.goal = payload.goal
    await db.commit()
    return {"status": "updated"}


@router.get("/settings/export")
async def export_user_data(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    profile = await _ensure_profile(db, user_id)
    us_rows = (await db.execute(select(UserSkill).where(UserSkill.user_id == user_id))).scalars().all()
    sessions = (await db.execute(select(QuizSession).where(QuizSession.user_id == user_id))).scalars().all()
    return {
        "exported_at": datetime.now(UTC).isoformat(),
        "profile": {
            "role": profile.role,
            "level": profile.level,
            "goal": profile.goal,
            "language": profile.language,
            "minutes_per_day": profile.minutes_per_day,
        },
        "skills": [{"skill_id": u.skill_id, "mastery": u.mastery, "attempts": u.attempts} for u in us_rows],
        "quiz_sessions": [{"id": s.id, "mode": s.mode, "score": s.score} for s in sessions],
    }


@router.delete("/settings/account")
async def delete_user_account(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    await db.execute(delete(QuizSession).where(QuizSession.user_id == user_id))
    await db.execute(delete(StudyPlan).where(StudyPlan.user_id == user_id))
    await db.execute(delete(UserSkill).where(UserSkill.user_id == user_id))
    await db.execute(delete(Profile).where(Profile.user_id == user_id))
    await db.commit()
    return {"status": "deleted"}
