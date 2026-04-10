"""Lesson domain models.

New lesson types (e.g. LiveWebinar) only require:
  1. A new subclass of Lesson.
  2. No changes to Module, Course, or any service — Open/Closed Principle.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Lesson(ABC):
    """Abstract base for all lesson types.

    Using ABC here (instead of a plain class with a type enum) lets us:
    - Add type-specific behaviour (e.g. `estimated_duration`) per subclass without
      touching the base or a central dispatcher.
    - Keep isinstance checks meaningful: `isinstance(l, QuizLesson)` conveys intent.
    """

    title: str
    lesson_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    @abstractmethod
    def lesson_type(self) -> str:
        """Human-readable type label."""

    @abstractmethod
    def estimated_duration_minutes(self) -> int:
        """Estimated time to complete this lesson in minutes."""

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"id={self.lesson_id!r}, title={self.title!r})"
        )


@dataclass
class VideoLesson(Lesson):
    video_url: str = ""
    duration_seconds: int = 0

    @property
    def lesson_type(self) -> str:
        return "video"

    def estimated_duration_minutes(self) -> int:
        return max(1, self.duration_seconds // 60)


@dataclass
class QuizLesson(Lesson):
    questions: list[str] = field(default_factory=list)
    passing_score: int = 70  # percentage

    @property
    def lesson_type(self) -> str:
        return "quiz"

    def estimated_duration_minutes(self) -> int:
        # Rule of thumb: ~2 minutes per question
        return max(5, len(self.questions) * 2)


@dataclass
class PDFLesson(Lesson):
    pdf_url: str = ""
    page_count: int = 0

    @property
    def lesson_type(self) -> str:
        return "pdf"

    def estimated_duration_minutes(self) -> int:
        # Rule of thumb: ~2 minutes per page
        return max(5, self.page_count * 2)
