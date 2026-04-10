"""In-memory repository implementations.

All business logic remains in the service layer; these classes only handle
storage and retrieval — Single Responsibility Principle.
"""

from __future__ import annotations

from lms.models.course import Course
from lms.models.enrollment import Enrollment, Progress
from lms.models.user import User
from lms.repositories.base import Repository


class InMemoryUserRepository(Repository[User]):
    def __init__(self) -> None:
        self._store: dict[str, User] = {}

    def save(self, entity: User) -> None:
        self._store[entity.user_id] = entity

    def find_by_id(self, entity_id: str) -> User | None:
        return self._store.get(entity_id)

    def find_by_email(self, email: str) -> User | None:
        return next((u for u in self._store.values() if u.email == email), None)

    def delete(self, entity_id: str) -> bool:
        return self._store.pop(entity_id, None) is not None

    def list_all(self) -> list[User]:
        return list(self._store.values())


class InMemoryCourseRepository(Repository[Course]):
    def __init__(self) -> None:
        self._store: dict[str, Course] = {}

    def save(self, entity: Course) -> None:
        self._store[entity.course_id] = entity

    def find_by_id(self, entity_id: str) -> Course | None:
        return self._store.get(entity_id)

    def find_by_instructor(self, instructor_id: str) -> list[Course]:
        return [c for c in self._store.values() if c.instructor_id == instructor_id]

    def delete(self, entity_id: str) -> bool:
        return self._store.pop(entity_id, None) is not None

    def list_all(self) -> list[Course]:
        return list(self._store.values())


class InMemoryEnrollmentRepository(Repository[Enrollment]):
    def __init__(self) -> None:
        self._store: dict[str, Enrollment] = {}

    def save(self, entity: Enrollment) -> None:
        self._store[entity.enrollment_id] = entity

    def find_by_id(self, entity_id: str) -> Enrollment | None:
        return self._store.get(entity_id)

    def find_by_student_and_course(
        self, student_id: str, course_id: str
    ) -> Enrollment | None:
        return next(
            (
                e
                for e in self._store.values()
                if e.student_id == student_id and e.course_id == course_id
            ),
            None,
        )

    def find_by_course(self, course_id: str) -> list[Enrollment]:
        return [e for e in self._store.values() if e.course_id == course_id]

    def find_by_student(self, student_id: str) -> list[Enrollment]:
        return [e for e in self._store.values() if e.student_id == student_id]

    def count_active_by_course(self, course_id: str) -> int:
        return sum(
            1
            for e in self._store.values()
            if e.course_id == course_id and e.is_active
        )

    def delete(self, entity_id: str) -> bool:
        return self._store.pop(entity_id, None) is not None

    def list_all(self) -> list[Enrollment]:
        return list(self._store.values())


class InMemoryProgressRepository(Repository[Progress]):
    def __init__(self) -> None:
        self._store: dict[str, Progress] = {}

    def save(self, entity: Progress) -> None:
        self._store[entity.progress_id] = entity

    def find_by_id(self, entity_id: str) -> Progress | None:
        return self._store.get(entity_id)

    def find_by_student_and_course(
        self, student_id: str, course_id: str
    ) -> Progress | None:
        return next(
            (
                p
                for p in self._store.values()
                if p.student_id == student_id and p.course_id == course_id
            ),
            None,
        )

    def delete(self, entity_id: str) -> bool:
        return self._store.pop(entity_id, None) is not None

    def list_all(self) -> list[Progress]:
        return list(self._store.values())
