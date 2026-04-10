"""Progress service — lesson completion and course progress calculation."""

from __future__ import annotations

from lms.exceptions import (
    CourseNotFoundError,
    LessonAlreadyCompletedError,
    LessonNotInCourseError,
    NotEnrolledError,
    UserNotFoundError,
)
from lms.models.enrollment import Progress
from lms.repositories.in_memory import (
    InMemoryCourseRepository,
    InMemoryEnrollmentRepository,
    InMemoryProgressRepository,
    InMemoryUserRepository,
)


class ProgressService:
    def __init__(
        self,
        user_repo: InMemoryUserRepository,
        course_repo: InMemoryCourseRepository,
        enrollment_repo: InMemoryEnrollmentRepository,
        progress_repo: InMemoryProgressRepository,
    ) -> None:
        self._users = user_repo
        self._courses = course_repo
        self._enrollments = enrollment_repo
        self._progress = progress_repo

    def mark_lesson_complete(
        self, student_id: str, course_id: str, lesson_id: str
    ) -> Progress:
        """Mark a lesson as completed for a student.

        Edge-case handling:
        - Student not enrolled → NotEnrolledError (access control).
        - Lesson not in course → LessonNotInCourseError (data integrity).
        - Lesson already completed → LessonAlreadyCompletedError (idempotency
          guard; callers should check first if they want silent no-ops).
        """
        self._assert_user_exists(student_id)
        self._assert_enrolled(student_id, course_id)

        course = self._courses.find_by_id(course_id)
        if course is None:
            raise CourseNotFoundError(course_id)

        if lesson_id not in course.get_all_lesson_ids():
            raise LessonNotInCourseError(lesson_id, course_id)

        progress = self._get_or_create_progress(student_id, course_id)

        if progress.is_lesson_complete(lesson_id):
            raise LessonAlreadyCompletedError(student_id, lesson_id)

        progress.mark_complete(lesson_id)
        self._progress.save(progress)
        return progress

    def get_completion_percentage(self, student_id: str, course_id: str) -> float:
        """Return the student's completion percentage (0.0–100.0) for a course."""
        self._assert_enrolled(student_id, course_id)

        course = self._courses.find_by_id(course_id)
        if course is None:
            raise CourseNotFoundError(course_id)

        progress = self._get_or_create_progress(student_id, course_id)
        return progress.completion_percentage(course.total_lessons())

    def get_progress(self, student_id: str, course_id: str) -> Progress:
        """Retrieve raw progress record."""
        self._assert_enrolled(student_id, course_id)
        return self._get_or_create_progress(student_id, course_id)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _assert_user_exists(self, user_id: str) -> None:
        if self._users.find_by_id(user_id) is None:
            raise UserNotFoundError(user_id)

    def _assert_enrolled(self, student_id: str, course_id: str) -> None:
        enrollment = self._enrollments.find_by_student_and_course(
            student_id, course_id
        )
        if enrollment is None or not enrollment.is_active:
            raise NotEnrolledError(student_id, course_id)

    def _get_or_create_progress(
        self, student_id: str, course_id: str
    ) -> Progress:
        progress = self._progress.find_by_student_and_course(student_id, course_id)
        if progress is None:
            progress = Progress(student_id=student_id, course_id=course_id)
            self._progress.save(progress)
        return progress
