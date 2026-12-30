"""Idempotent seed data for Web Development Interview Prep (single-domain MVP focus)."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tables import (
    Chunk,
    Document,
    Lesson,
    NewsItem,
    Profile,
    Question,
    Skill,
    StudyPlan,
    Topic,
    UserSkill,
)
from app.scraping.fetcher import content_hash


async def seed_initial_data(db: AsyncSession) -> None:
    """Populate initial topic, skills, cited documents, verified questions, news, and demo user."""
    existing_topic = (
        await db.execute(select(Topic).where(Topic.slug == "web-dev-interview-prep"))
    ).scalar_one_or_none()
    if existing_topic is not None:
        return

    now = datetime.now(UTC)

    topic = Topic(
        name="Web Development Interview Prep",
        slug="web-dev-interview-prep",
        domain="Web Development",
    )
    db.add(topic)
    await db.flush()

    skills_spec = [
        ("JavaScript Closures & Scope", 1.5, [], 0.86, 7, 3, now + timedelta(days=3)),
        ("Event Loop & Async/Await", 1.5, ["JavaScript Closures & Scope"], 0.30, 2, 2, now - timedelta(hours=2)),
        ("HTTP, REST & Caching", 1.3, [], 0.62, 4, 2, now + timedelta(days=1)),
        ("React Rendering & Hooks", 1.4, ["JavaScript Closures & Scope"], 0.56, 3, 2, now + timedelta(hours=12)),
        ("SQL Indexing & Transactions", 1.2, [], 0.25, 1, 2, now - timedelta(hours=5)),
        ("Web Security (XSS & CSRF)", 1.3, ["HTTP, REST & Caching"], 0.78, 6, 3, now + timedelta(days=4)),
    ]

    skill_objs: list[Skill] = []
    for name, weight, prereqs, _, _, _, _ in skills_spec:
        sk = Skill(topic_id=topic.id, name=name, weight=weight, prerequisites=prereqs)
        db.add(sk)
        skill_objs.append(sk)
    await db.flush()

    docs_spec = [
        (
            "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Closures",
            "Closures - JavaScript | MDN",
            "MDN Web Docs",
            "A closure is the combination of a function bundled together with references to its surrounding lexical environment. In JavaScript, closures are created every time a function is created, at function creation time.",
        ),
        (
            "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Event_loop",
            "The event loop - JavaScript | MDN",
            "MDN Web Docs",
            "JavaScript has a runtime model based on an event loop, which is responsible for executing the code, collecting and processing events, and executing queued sub-tasks. Microtasks (Promises) run before the next macrotask.",
        ),
        (
            "https://developer.mozilla.org/en-US/docs/Web/HTTP/Caching",
            "HTTP caching - HTTP | MDN",
            "MDN Web Docs",
            "The Cache-Control HTTP header holds directives for caching in both requests and responses. ETag enables conditional requests so servers can respond with 304 Not Modified.",
        ),
        (
            "https://react.dev/learn/render-and-commit",
            "Render and Commit - React Docs",
            "React Docs",
            "Before components are displayed on screen, they must be rendered by React. Triggering a render, rendering the component, and committing to the DOM are the three steps. State updates batch per event.",
        ),
        (
            "https://use-the-index-luke.com/sql/anatomy",
            "Anatomy of an SQL Index",
            "Use The Index, Luke",
            "An index is a distinct structure (commonly a B-Tree) that speeds up data retrieval at the cost of extra writes and storage. Composite index column order matters for prefix matching.",
        ),
        (
            "https://owasp.org/www-community/attacks/xss/",
            "Cross Site Scripting (XSS) | OWASP",
            "OWASP",
            "Cross-Site Scripting (XSS) occurs when untrusted data is included in a web page without proper validation or escaping. Context-aware output encoding and Content Security Policy mitigate XSS.",
        ),
    ]

    doc_objs: list[Document] = []
    for url, title, source, body in docs_spec:
        doc = Document(
            url=url,
            title=title,
            source=source,
            published_at=now - timedelta(days=2),
            content_hash=content_hash(body),
            license_note="Public documentation",
        )
        db.add(doc)
        await db.flush()
        db.add(Chunk(document_id=doc.id, text=body, embedding=[]))
        doc_objs.append(doc)

    # Seed verified questions (2 per skill = 12 verified questions)
    questions_spec = [
        (
            0,
            "What does a JavaScript closure capture when an inner function is created?",
            [
                "A snapshot of primitive values only",
                "References to its surrounding lexical environment",
                "Only global window properties",
                "A deep clone of the call stack",
            ],
            1,
            "Closures retain live references to variables in their outer lexical scope, not frozen copies.",
            2,
            [doc_objs[0].id],
        ),
        (
            0,
            "In a `for (var i = 0; i < 3; i++)` loop with `setTimeout`, why does each callback log `3`?",
            [
                "`var` is function-scoped so all callbacks share one `i` binding",
                "`setTimeout` always runs before the loop increments",
                "JavaScript coerces `i` to `3` inside timers",
                "`var` creates a new block scope per iteration",
            ],
            0,
            "`var` is function-scoped rather than block-scoped; using `let` creates a fresh binding per iteration.",
            3,
            [doc_objs[0].id],
        ),
        (
            1,
            "In the browser event loop, when do Promise `.then()` microtasks execute?",
            [
                "After the next `setTimeout(..., 0)` macrotask",
                "Immediately after the current synchronous call stack clears, before the next macrotask",
                "Only when `requestAnimationFrame` fires",
                "In a separate OS thread in parallel",
            ],
            1,
            "The microtask queue is drained completely after the current task finishes and before the next macrotask starts.",
            2,
            [doc_objs[1].id],
        ),
        (
            1,
            "What happens if an `async` function throws an unhandled error?",
            [
                "It returns `undefined` synchronously",
                "It returns a rejected Promise with that error",
                "It blocks the event loop until caught",
                "It automatically retries the awaited expression",
            ],
            1,
            "An `async` function always returns a Promise; throwing inside it rejects the returned Promise.",
            2,
            [doc_objs[1].id],
        ),
        (
            2,
            "Which HTTP status code indicates a cached resource is still valid after an `ETag` revalidation?",
            [
                "200 OK",
                "204 No Content",
                "304 Not Modified",
                "412 Precondition Failed",
            ],
            2,
            "Servers return 304 Not Modified with an empty body when `If-None-Match` matches the current `ETag`.",
            2,
            [doc_objs[2].id],
        ),
        (
            2,
            "Which `Cache-Control` directive allows caching in CDNs/shared caches while still forcing origin revalidation?",
            [
                "no-store",
                "private, max-age=3600",
                "no-cache",
                "immutable",
            ],
            2,
            "`no-cache` allows storing the response but requires revalidation with the origin before reuse; `no-store` forbids storing altogether.",
            3,
            [doc_objs[2].id],
        ),
        (
            3,
            "When does React commit changes to the actual browser DOM?",
            [
                "During the render phase as each JSX element is evaluated",
                "During the commit phase after rendering finishes",
                "Only inside `useEffect` cleanup functions",
                "Before state updates are queued",
            ],
            1,
            "React separates pure rendering from the commit phase, applying minimal DOM mutations after rendering completes.",
            2,
            [doc_objs[3].id],
        ),
        (
            3,
            "Why should you avoid calling `setState` unconditionally inside the body of a React component?",
            [
                "It throws a syntax error in strict mode",
                "It triggers an infinite render loop",
                "React ignores state updates outside `useEffect`",
                "It mutates props directly",
            ],
            1,
            "Calling `setState` during render schedules another render immediately, causing an infinite loop.",
            2,
            [doc_objs[3].id],
        ),
        (
            4,
            "For a composite B-Tree index on `(last_name, first_name)`, which query can use the index efficiently?",
            [
                "WHERE first_name = 'Ali'",
                "WHERE last_name = 'Khan' AND first_name = 'Ali'",
                "WHERE LOWER(first_name) = 'ali'",
                "WHERE first_name LIKE '%ali'",
            ],
            1,
            "B-Tree composite indexes follow the leftmost prefix rule, so filtering on `last_name` (or both) uses the index.",
            2,
            [doc_objs[4].id],
        ),
        (
            4,
            "What is the primary trade-off of adding multiple indexes to a write-heavy SQL table?",
            [
                "SELECT queries become slower",
                "INSERT, UPDATE, and DELETE operations become slower and storage increases",
                "Foreign keys stop working",
                "Transactions lose ACID guarantees",
            ],
            1,
            "Every write must update the table and all associated indexes, trading write throughput and disk space for faster reads.",
            2,
            [doc_objs[4].id],
        ),
        (
            5,
            "Which combination best mitigates Stored XSS in a modern web app?",
            [
                "Using `innerHTML` with regex filtering",
                "Context-aware output encoding plus a strict Content Security Policy (CSP)",
                "Storing tokens in `localStorage`",
                "Enabling CORS `Access-Control-Allow-Origin: *`",
            ],
            1,
            "Context-aware escaping prevents untrusted strings from executing as scripts, while CSP provides defense-in-depth.",
            2,
            [doc_objs[5].id],
        ),
        (
            5,
            "Why does `SameSite=Lax` on session cookies help defend against CSRF?",
            [
                "It encrypts the cookie payload with TLS",
                "It withholds the cookie on most cross-site state-changing POST requests",
                "It blocks JavaScript from reading `document.cookie`",
                "It disables browser caching for authenticated pages",
            ],
            1,
            "`SameSite=Lax` prevents cookies from being sent on cross-site subrequests and POST forms, blocking classic CSRF.",
            3,
            [doc_objs[5].id],
        ),
    ]

    for sk_idx, stem, options, correct_idx, explanation, diff, src_ids in questions_spec:
        db.add(
            Question(
                skill_id=skill_objs[sk_idx].id,
                type="mcq",
                stem=stem,
                options=options,
                correct_index=correct_idx,
                explanation=explanation,
                difficulty=diff,
                status="verified",
                source_ids=src_ids,
            )
        )

    # Seed cited lesson for Event Loop & Async/Await (weak focus skill)
    db.add(
        Lesson(
            skill_id=skill_objs[1].id,
            level="intermediate",
            language="English",
            content_json={
                "title": "Event Loop & Async/Await — How JS Schedules Work",
                "sections": [
                    {
                        "heading": "Call Stack, Macrotasks, and Microtasks",
                        "body": (
                            "JavaScript executes synchronous code on a single call stack. When an async operation "
                            "like fetch or a timer completes, its callback waits in a queue. Crucially, the microtask "
                            "queue (Promise `.then`, `queueMicrotask`) drains completely before the next macrotask (`setTimeout`) runs."
                        ),
                        "source_ids": [doc_objs[1].id],
                    },
                    {
                        "heading": "How `async/await` Desugars",
                        "body": (
                            "`await` pauses the surrounding `async` function without blocking the main thread, "
                            "scheduling the remainder of the function as a microtask once the awaited Promise settles."
                        ),
                        "source_ids": [doc_objs[1].id],
                    },
                ],
                "example": (
                    "console.log('1: sync');\n"
                    "setTimeout(() => console.log('4: macrotask'), 0);\n"
                    "Promise.resolve().then(() => console.log('3: microtask'));\n"
                    "console.log('2: sync');"
                ),
                "common_mistakes": [
                    "Assuming `setTimeout(fn, 0)` runs before resolved Promise `.then()` callbacks",
                    "Using sequential `await` inside a loop when `Promise.all` can run independent requests concurrently",
                ],
            },
        )
    )

    # Seed News Radar items (<= 40 words each)
    news_summaries = [
        (
            doc_objs[1].id,
            "MDN updated its Event Loop guide clarifying microtask checkpoint timing between animation frames and Promise callbacks.",
        ),
        (
            doc_objs[3].id,
            "React documentation highlights how automatic batching reduces unnecessary DOM commits across async event handlers.",
        ),
        (
            doc_objs[5].id,
            "OWASP recommends pairing strict Content Security Policy nonces with framework auto-escaping to eliminate DOM XSS vectors.",
        ),
    ]
    for doc_id, summary in news_summaries:
        db.add(NewsItem(document_id=doc_id, topic_id=topic.id, summary=summary))

    # Seed demo-user profile, skill states, and study plan
    demo_profile = Profile(
        user_id="demo-user",
        role="graduate",
        level="intermediate",
        goal="Crack Frontend & Full-Stack Interviews",
        language="English",
        minutes_per_day=25,
        deadline="14 days",
        active_topic_id=topic.id,
        timer_enabled=True,
    )
    db.add(demo_profile)

    for idx, (_, _, _, mastery, attempts, diff, due_at) in enumerate(skills_spec):
        db.add(
            UserSkill(
                user_id="demo-user",
                skill_id=skill_objs[idx].id,
                mastery=mastery,
                attempts=attempts,
                difficulty=diff,
                due_at=due_at,
                fsrs_state={},
            )
        )

    db.add(
        StudyPlan(
            user_id="demo-user",
            version=1,
            days_json=[
                {"day": 1, "skill": "Event Loop & Async/Await", "activity": "lesson", "minutes": 25},
                {"day": 2, "skill": "SQL Indexing & Transactions", "activity": "quiz", "minutes": 25},
                {"day": 3, "skill": "React Rendering & Hooks", "activity": "review", "minutes": 20},
                {"day": 4, "skill": "HTTP, REST & Caching", "activity": "quiz", "minutes": 25},
                {"day": 5, "skill": "Event Loop & Async/Await", "activity": "review", "minutes": 20},
                {"day": 6, "skill": "Web Security (XSS & CSRF)", "activity": "quiz", "minutes": 25},
                {"day": 7, "skill": "JavaScript Closures & Scope", "activity": "mock", "minutes": 25},
            ],
        )
    )

    await db.commit()
