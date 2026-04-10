"""Enrollment and Progress domain models."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class Enrollment:
    """Records that a student has access to a course."""

    student_id: str
    course_id: str
    enrollment_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    enrolled_at: datetime = field(default_factory=_utcnow)
    is_active: bool = True

    def __repr__(self) -> str:
        return (
            f"Enrollment(student={self.student_id!r}, "
            f"course={self.course_id!r}, active={self.is_active})"
        )


@dataclass
class Progress:
    """Tracks which lessons a student has completed within a course."""

    student_id: str
    course_id: str
    progress_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    completed_lesson_ids: set[str] = field(default_factory=set)

    def mark_complete(self, lesson_id: str) -> None:
        self.completed_lesson_ids.add(lesson_id)

    def is_lesson_complete(self, lesson_id: str) -> bool:
        return lesson_id in self.completed_lesson_ids

    def completion_percentage(self, total_lessons: int) -> float:
        if total_lessons == 0:
            return 0.0
        return round(len(self.completed_lesson_ids) / total_lessons * 100, 2)

    def __repr__(self) -> str:
        return (
            f"Progress(student={self.student_id!r}, "
            f"course={self.course_id!r}, "
            f"completed={len(self.completed_lesson_ids)})"
        )
