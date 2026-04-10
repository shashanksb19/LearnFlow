"""Course management service — handles CRUD for courses, modules, and lessons."""

from __future__ import annotations

from lms.exceptions import (
    CourseHasActiveEnrollmentsError,
    CourseNotFoundError,
    LessonNotFoundError,
    ModuleNotFoundError,
    UnauthorizedError,
    UserNotFoundError,
)
from lms.models.course import Course, Module
from lms.models.lesson import Lesson
from lms.models.user import Role
from lms.repositories.in_memory import (
    InMemoryCourseRepository,
    InMemoryEnrollmentRepository,
    InMemoryUserRepository,
)


class CourseService:
    def __init__(
        self,
        user_repo: InMemoryUserRepository,
        course_repo: InMemoryCourseRepository,
        enrollment_repo: InMemoryEnrollmentRepository,
    ) -> None:
        self._users = user_repo
        self._courses = course_repo
        self._enrollments = enrollment_repo

    # ------------------------------------------------------------------
    # Course CRUD
    # ------------------------------------------------------------------

    def create_course(
        self, actor_id: str, title: str, description: str = ""
    ) -> Course:
        """Only Instructors and Admins can create courses."""
        actor = self._get_user_or_raise(actor_id)
        if actor.role not in (Role.INSTRUCTOR, Role.ADMIN):
            raise UnauthorizedError(actor_id, "create_course")

        course = Course(
            title=title,
            instructor_id=actor_id,
            description=description,
        )
        self._courses.save(course)
        return course

    def delete_course(self, actor_id: str, course_id: str) -> None:
        """Delete a course only if no active enrollments exist.

        Design decision: we refuse deletion outright rather than silently
        de-enrolling students, because that would destroy progress data
        without the students' knowledge — a data-integrity risk.
        """
        actor = self._get_user_or_raise(actor_id)
        course = self._get_course_or_raise(course_id)

        if actor.role == Role.INSTRUCTOR and course.instructor_id != actor_id:
            raise UnauthorizedError(actor_id, f"delete course '{course_id}'")
        if actor.role == Role.STUDENT:
            raise UnauthorizedError(actor_id, "delete_course")

        active_count = self._enrollments.count_active_by_course(course_id)
        if active_count > 0:
            raise CourseHasActiveEnrollmentsError(course_id, active_count)

        self._courses.delete(course_id)

    def get_course(self, course_id: str) -> Course:
        return self._get_course_or_raise(course_id)

    def list_courses(self) -> list[Course]:
        return self._courses.list_all()

    # ------------------------------------------------------------------
    # Module management
    # ------------------------------------------------------------------

    def add_module(self, actor_id: str, course_id: str, title: str) -> Module:
        self._assert_can_edit_course(actor_id, course_id)
        module = Module(title=title)
        course = self._get_course_or_raise(course_id)
        course.add_module(module)
        self._courses.save(course)
        return module

    def remove_module(self, actor_id: str, course_id: str, module_id: str) -> None:
        self._assert_can_edit_course(actor_id, course_id)
        course = self._get_course_or_raise(course_id)
        if not course.remove_module(module_id):
            raise ModuleNotFoundError(module_id)
        self._courses.save(course)

    # ------------------------------------------------------------------
    # Lesson management
    # ------------------------------------------------------------------

    def add_lesson(
        self, actor_id: str, course_id: str, module_id: str, lesson: Lesson
    ) -> Lesson:
        self._assert_can_edit_course(actor_id, course_id)
        course = self._get_course_or_raise(course_id)
        module = self._get_module_or_raise(course, module_id)
        module.add_lesson(lesson)
        self._courses.save(course)
        return lesson

    def remove_lesson(
        self, actor_id: str, course_id: str, module_id: str, lesson_id: str
    ) -> None:
        self._assert_can_edit_course(actor_id, course_id)
        course = self._get_course_or_raise(course_id)
        module = self._get_module_or_raise(course, module_id)
        if not module.remove_lesson(lesson_id):
            raise LessonNotFoundError(lesson_id)
        self._courses.save(course)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_user_or_raise(self, user_id: str):  # type: ignore[return]
        user = self._users.find_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return user

    def _get_course_or_raise(self, course_id: str) -> Course:
        course = self._courses.find_by_id(course_id)
        if course is None:
            raise CourseNotFoundError(course_id)
        return course

    def _get_module_or_raise(self, course: Course, module_id: str) -> Module:
        module = next(
            (m for m in course.modules if m.module_id == module_id), None
        )
        if module is None:
            raise ModuleNotFoundError(module_id)
        return module

    def _assert_can_edit_course(self, actor_id: str, course_id: str) -> None:
        actor = self._get_user_or_raise(actor_id)
        course = self._get_course_or_raise(course_id)
        if actor.role == Role.STUDENT:
            raise UnauthorizedError(actor_id, "edit_course")
        if actor.role == Role.INSTRUCTOR and course.instructor_id != actor_id:
            raise UnauthorizedError(actor_id, f"edit course '{course_id}'")
