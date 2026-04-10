# LearnFlow LMS — Backend Core

A production-grade Learning Management System backend written in Python 3.10+,
demonstrating OOP, SOLID principles, and clean layered architecture.

---

## How to run

```bash
# From the learnflow/ directory

# Run the demo
python main.py

# Run all unit tests
pytest
```

No external dependencies — only the Python standard library and `pytest`.

---

## Project structure

```
learnflow/
├── lms/
│   ├── models/
│   │   ├── user.py        # User, Admin, Instructor, Student
│   │   ├── lesson.py      # Lesson (ABC), VideoLesson, QuizLesson, PDFLesson
│   │   ├── course.py      # Course, Module
│   │   └── enrollment.py  # Enrollment, Progress
│   ├── repositories/
│   │   ├── base.py        # Generic Repository ABC
│   │   └── in_memory.py   # In-memory implementations
│   ├── services/
│   │   ├── course_service.py      # Course/Module/Lesson CRUD + auth
│   │   ├── enrollment_service.py  # Student enrollment + access validation
│   │   └── progress_service.py    # Lesson completion + % calculation
│   └── exceptions.py      # Typed custom exceptions
├── tests/
│   ├── test_enrollment.py
│   └── test_progress.py
├── main.py                # End-to-end demo
└── pyproject.toml
```

---

## Design decisions

### Why Abstract Base Classes (not Mixins) for `User` and `Lesson`?

**`User` hierarchy (`Admin`, `Instructor`, `Student`)**

Role is an *intrinsic identity*, not a cross-cutting behaviour. An `Admin` does not
"have" admin powers bolted on — it *is* an Admin. Using ABC:

- Prevents instantiation of a bare `User` with no role.
- Forces `role` to be declared on every concrete subclass — the type checker
  (and `isinstance`) are meaningful at runtime.
- Mixins would allow nonsensical combinations like `class AdminStudent(AdminMixin, StudentMixin)`.

**`Lesson` hierarchy (`VideoLesson`, `QuizLesson`, `PDFLesson`)**

Each lesson type carries type-specific data and behaviour (e.g. `duration_seconds`
for video, `questions` for quiz). ABC lets each subclass own that logic without a
central dispatcher or type enum.

Adding a `LiveWebinarLesson` tomorrow requires **only** a new subclass — zero
changes to `Module`, `Course`, or any service (Open/Closed Principle).

### Layered architecture & Dependency Inversion

```
Services  →  Repository ABCs  ←  In-memory implementations
```

Services depend on the `Repository[T]` abstract interface, not on any concrete
storage. Swapping in-memory storage for SQLite or Postgres means writing a new
`SqliteUserRepository(Repository[User])` and wiring it in — no service code changes.

### Single Responsibility

Each class has one reason to change:
- **Repository** — how data is stored.
- **Service** — business rules.
- **Model** — domain state and invariants.

### Error handling approach

All edge cases raise **typed exceptions** (never bare strings or booleans):

| Scenario | Exception |
|---|---|
| Student enrolling twice | `AlreadyEnrolledError` |
| Accessing a course without enrollment | `NotEnrolledError` |
| Completing the same lesson twice | `LessonAlreadyCompletedError` |
| Deleting a course with active students | `CourseHasActiveEnrollmentsError` |
| Instructor editing another's course | `UnauthorizedError` |

This gives callers fine-grained control — they can catch exactly what they expect,
log the rest, and surface the right HTTP status code in an API layer.

**Deletion with active enrollments** is refused outright (not a silent de-enroll)
because destroying progress data without student knowledge is a data-integrity risk.

---

## System design overview

```
┌─────────────────────────────────────────────┐
│                  Client / API               │
└────────────────────┬────────────────────────┘
                     │
        ┌────────────▼────────────┐
        │      Service Layer      │
        │  CourseService          │
        │  EnrollmentService      │
        │  ProgressService        │
        └────────────┬────────────┘
                     │  depends on
        ┌────────────▼────────────┐
        │   Repository ABCs       │
        │   Repository[User]      │
        │   Repository[Course]    │
        │   Repository[Enrollment]│
        │   Repository[Progress]  │
        └────────────┬────────────┘
                     │  implemented by
        ┌────────────▼────────────┐
        │  InMemory Repositories  │
        │  (swap → SQLite/Postgres│
        │   with zero svc changes)│
        └─────────────────────────┘
```

### Domain model relationships

```
User (ABC)
  ├── Admin
  ├── Instructor ──owns──► Course ──contains──► Module ──contains──► Lesson (ABC)
  └── Student                                                             ├── VideoLesson
         │                                                                ├── QuizLesson
         └──► Enrollment ──references──► Course                          └── PDFLesson
         └──► Progress   ──tracks completed lessons in──► Course
```

---

## Extensibility

| New requirement | Changes needed |
|---|---|
| Add `LiveWebinarLesson` | New subclass of `Lesson` only |
| Add payment validation on enroll | Add check inside `EnrollmentService.enroll()` |
| Persist to SQLite | Write `SqliteXxxRepository` implementations |
| REST API | Add a Flask/FastAPI layer; services are already framework-agnostic |
| Role-based permissions table | Extend `UnauthorizedError` + service guard methods |
