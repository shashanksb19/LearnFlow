"""Enrollment service — handles student enrollment and access validation."""

from __future__ import annotations

from lms.exceptions import (
    AlreadyEnrolledError,
    CourseNotFoundError,
    NotEnrolledError,
    UnauthorizedError,
    UserNotFoundError,
)
from lms.models.enrollment import Enrollment
from lms.models.user import Role
from lms.repositories.in_memory import (
    InMemoryCourseRepository,
    InMemoryEnrollmentRepository,
    InMemoryProgressRepository,
    InMemoryUserRepository,
)
from lms.models.enrollment import Progress


class EnrollmentService:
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

    def enroll(self, student_id: str, course_id: str) -> Enrollment:
        """Enroll a student in a course.

        Access model: any authenticated student can enroll — in a real system
        this is where payment validation / invite codes would be checked.
        Raises AlreadyEnrolledError on duplicate enrollment rather than silently
        ignoring it, so the caller always knows the true state.
        """
        student = self._get_user_or_raise(student_id)
        if student.role != Role.STUDENT:
            raise UnauthorizedError(student_id, "enroll (only students can enroll)")

        if not self._courses.find_by_id(course_id):
            raise CourseNotFoundError(course_id)

        existing = self._enrollments.find_by_student_and_course(student_id, course_id)
        if existing is not None:
            raise AlreadyEnrolledError(student_id, course_id)

        enrollment = Enrollment(student_id=student_id, course_id=course_id)
        self._enrollments.save(enrollment)

        # Eagerly create a Progress record so the service layer always finds one.
        progress = Progress(student_id=student_id, course_id=course_id)
        self._progress.save(progress)

        return enrollment

    def unenroll(self, student_id: str, course_id: str) -> None:
        """Soft-deactivate an enrollment (preserves progress history)."""
        enrollment = self._get_enrollment_or_raise(student_id, course_id)
        enrollment.is_active = False
        self._enrollments.save(enrollment)

    def assert_enrolled(self, student_id: str, course_id: str) -> None:
        """Raise NotEnrolledError if the student has no active enrollment."""
        enrollment = self._enrollments.find_by_student_and_course(
            student_id, course_id
        )
        if enrollment is None or not enrollment.is_active:
            raise NotEnrolledError(student_id, course_id)

    def get_student_courses(self, student_id: str) -> list[str]:
        """Return list of course_ids the student is actively enrolled in."""
        return [
            e.course_id
            for e in self._enrollments.find_by_student(student_id)
            if e.is_active
        ]

    def get_course_students(self, course_id: str) -> list[str]:
        """Return list of student_ids actively enrolled in a course."""
        return [
            e.student_id
            for e in self._enrollments.find_by_course(course_id)
            if e.is_active
        ]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_user_or_raise(self, user_id: str):  # type: ignore[return]
        user = self._users.find_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return user

    def _get_enrollment_or_raise(
        self, student_id: str, course_id: str
    ) -> Enrollment:
        enrollment = self._enrollments.find_by_student_and_course(
            student_id, course_id
        )
        if enrollment is None:
            raise NotEnrolledError(student_id, course_id)
        return enrollment
