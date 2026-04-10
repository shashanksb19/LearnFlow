"""Course and Module domain models."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from lms.models.lesson import Lesson


@dataclass
class Module:
    """An ordered collection of lessons within a course."""

    title: str
    module_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    lessons: list[Lesson] = field(default_factory=list)

    def add_lesson(self, lesson: Lesson) -> None:
        self.lessons.append(lesson)

    def remove_lesson(self, lesson_id: str) -> bool:
        original_len = len(self.lessons)
        self.lessons = [l for l in self.lessons if l.lesson_id != lesson_id]
        return len(self.lessons) < original_len

    def get_lesson_ids(self) -> list[str]:
        return [l.lesson_id for l in self.lessons]

    def __repr__(self) -> str:
        return (
            f"Module(id={self.module_id!r}, title={self.title!r}, "
            f"lessons={len(self.lessons)})"
        )


@dataclass
class Course:
    """A published learning unit owned by an instructor."""

    title: str
    instructor_id: str
    course_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    modules: list[Module] = field(default_factory=list)

    def add_module(self, module: Module) -> None:
        self.modules.append(module)

    def remove_module(self, module_id: str) -> bool:
        original_len = len(self.modules)
        self.modules = [m for m in self.modules if m.module_id != module_id]
        return len(self.modules) < original_len

    def get_all_lesson_ids(self) -> list[str]:
        return [
            lesson_id
            for module in self.modules
            for lesson_id in module.get_lesson_ids()
        ]

    def total_lessons(self) -> int:
        return sum(len(m.lessons) for m in self.modules)

    def __repr__(self) -> str:
        return (
            f"Course(id={self.course_id!r}, title={self.title!r}, "
            f"modules={len(self.modules)}, lessons={self.total_lessons()})"
        )
