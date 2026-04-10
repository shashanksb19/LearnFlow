"""Unit tests for EnrollmentService."""

import pytest

from lms.exceptions import (
    AlreadyEnrolledError,
    NotEnrolledError,
    UnauthorizedError,
    UserNotFoundError,
    CourseNotFoundError,
)
from lms.models.course import Course, Module
from lms.models.lesson import VideoLesson
from lms.models.user import Admin, Instructor, Student
from lms.repositories.in_memory import (
    InMemoryCourseRepository,
    InMemoryEnrollmentRepository,
    InMemoryProgressRepository,
    InMemoryUserRepository,
)
from lms.services.enrollment_service import EnrollmentService


@pytest.fixture
def repos():
    return (
        InMemoryUserRepository(),
        InMemoryCourseRepository(),
        InMemoryEnrollmentRepository(),
        InMemoryProgressRepository(),
    )


@pytest.fixture
def service(repos):
    user_repo, course_repo, enrollment_repo, progress_repo = repos
    return EnrollmentService(user_repo, course_repo, enrollment_repo, progress_repo)


@pytest.fixture
def populated(repos):
    user_repo, course_repo, enrollment_repo, progress_repo = repos
    student = Student(name="Alice", email="alice@example.com")
    instructor = Instructor(name="Bob", email="bob@example.com")
    course = Course(title="Python 101", instructor_id=instructor.user_id)
    user_repo.save(student)
    user_repo.save(instructor)
    course_repo.save(course)
    svc = EnrollmentService(user_repo, course_repo, enrollment_repo, progress_repo)
    return svc, student, instructor, course


class TestEnroll:
    def test_student_can_enroll(self, populated):
        svc, student, _, course = populated
        enrollment = svc.enroll(student.user_id, course.course_id)
        assert enrollment.student_id == student.user_id
        assert enrollment.course_id == course.course_id
        assert enrollment.is_active is True

    def test_duplicate_enrollment_raises(self, populated):
        svc, student, _, course = populated
        svc.enroll(student.user_id, course.course_id)
        with pytest.raises(AlreadyEnrolledError):
            svc.enroll(student.user_id, course.course_id)

    def test_instructor_cannot_enroll(self, populated):
        svc, _, instructor, course = populated
        with pytest.raises(UnauthorizedError):
            svc.enroll(instructor.user_id, course.course_id)

    def test_nonexistent_user_raises(self, populated):
        svc, _, _, course = populated
        with pytest.raises(UserNotFoundError):
            svc.enroll("ghost-id", course.course_id)

    def test_nonexistent_course_raises(self, populated):
        svc, student, _, _ = populated
        with pytest.raises(CourseNotFoundError):
            svc.enroll(student.user_id, "ghost-course")


class TestUnenroll:
    def test_unenroll_deactivates_enrollment(self, populated):
        svc, student, _, course = populated
        svc.enroll(student.user_id, course.course_id)
        svc.unenroll(student.user_id, course.course_id)
        with pytest.raises(NotEnrolledError):
            svc.assert_enrolled(student.user_id, course.course_id)

    def test_unenroll_without_enrollment_raises(self, populated):
        svc, student, _, course = populated
        with pytest.raises(NotEnrolledError):
            svc.unenroll(student.user_id, course.course_id)


class TestAssertEnrolled:
    def test_passes_for_active_enrollment(self, populated):
        svc, student, _, course = populated
        svc.enroll(student.user_id, course.course_id)
        svc.assert_enrolled(student.user_id, course.course_id)  # no exception

    def test_fails_when_not_enrolled(self, populated):
        svc, student, _, course = populated
        with pytest.raises(NotEnrolledError):
            svc.assert_enrolled(student.user_id, course.course_id)


class TestGetStudentCourses:
    def test_returns_active_course_ids(self, populated):
        svc, student, _, course = populated
        svc.enroll(student.user_id, course.course_id)
        result = svc.get_student_courses(student.user_id)
        assert course.course_id in result

    def test_excludes_inactive_enrollments(self, populated):
        svc, student, _, course = populated
        svc.enroll(student.user_id, course.course_id)
        svc.unenroll(student.user_id, course.course_id)
        result = svc.get_student_courses(student.user_id)
        assert course.course_id not in result
