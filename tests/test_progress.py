"""Unit tests for ProgressService."""

import pytest

from lms.exceptions import (
    LessonAlreadyCompletedError,
    LessonNotInCourseError,
    NotEnrolledError,
)
from lms.models.course import Course, Module
from lms.models.enrollment import Enrollment, Progress
from lms.models.lesson import PDFLesson, QuizLesson, VideoLesson
from lms.models.user import Instructor, Student
from lms.repositories.in_memory import (
    InMemoryCourseRepository,
    InMemoryEnrollmentRepository,
    InMemoryProgressRepository,
    InMemoryUserRepository,
)
from lms.services.progress_service import ProgressService


@pytest.fixture
def setup():
    """Build a course with two lessons and an enrolled student."""
    user_repo = InMemoryUserRepository()
    course_repo = InMemoryCourseRepository()
    enrollment_repo = InMemoryEnrollmentRepository()
    progress_repo = InMemoryProgressRepository()

    instructor = Instructor(name="Carol", email="carol@example.com")
    student = Student(name="Dave", email="dave@example.com")
    user_repo.save(instructor)
    user_repo.save(student)

    video = VideoLesson(title="Intro", video_url="http://example.com/v1", duration_seconds=600)
    quiz = QuizLesson(title="Chapter Quiz", questions=["Q1", "Q2"], passing_score=80)
    pdf = PDFLesson(title="Reference PDF", pdf_url="http://example.com/p1", page_count=10)

    module = Module(title="Module 1")
    module.add_lesson(video)
    module.add_lesson(quiz)
    module.add_lesson(pdf)

    course = Course(title="Python 101", instructor_id=instructor.user_id)
    course.add_module(module)
    course_repo.save(course)

    # Enroll student and create progress record
    enrollment = Enrollment(student_id=student.user_id, course_id=course.course_id)
    enrollment_repo.save(enrollment)
    progress = Progress(student_id=student.user_id, course_id=course.course_id)
    progress_repo.save(progress)

    svc = ProgressService(user_repo, course_repo, enrollment_repo, progress_repo)

    return svc, student, course, video, quiz, pdf


class TestMarkLessonComplete:
    def test_marks_a_lesson_complete(self, setup):
        svc, student, course, video, quiz, pdf = setup
        progress = svc.mark_lesson_complete(
            student.user_id, course.course_id, video.lesson_id
        )
        assert progress.is_lesson_complete(video.lesson_id)

    def test_completing_same_lesson_twice_raises(self, setup):
        svc, student, course, video, quiz, pdf = setup
        svc.mark_lesson_complete(student.user_id, course.course_id, video.lesson_id)
        with pytest.raises(LessonAlreadyCompletedError):
            svc.mark_lesson_complete(
                student.user_id, course.course_id, video.lesson_id
            )

    def test_lesson_not_in_course_raises(self, setup):
        svc, student, course, video, quiz, pdf = setup
        with pytest.raises(LessonNotInCourseError):
            svc.mark_lesson_complete(student.user_id, course.course_id, "fake-lesson")

    def test_unenrolled_student_cannot_mark_complete(self, setup):
        svc, student, course, video, quiz, pdf = setup
        another_student = Student(name="Eve", email="eve@example.com")
        # Save the user so the user-existence check passes; only enrollment is missing
        svc._users.save(another_student)
        with pytest.raises(NotEnrolledError):
            svc.mark_lesson_complete(
                another_student.user_id, course.course_id, video.lesson_id
            )


class TestCompletionPercentage:
    def test_zero_percent_at_start(self, setup):
        svc, student, course, video, quiz, pdf = setup
        pct = svc.get_completion_percentage(student.user_id, course.course_id)
        assert pct == 0.0

    def test_partial_completion(self, setup):
        svc, student, course, video, quiz, pdf = setup
        svc.mark_lesson_complete(student.user_id, course.course_id, video.lesson_id)
        pct = svc.get_completion_percentage(student.user_id, course.course_id)
        # 1 out of 3 lessons = 33.33%
        assert pct == pytest.approx(33.33, rel=1e-2)

    def test_full_completion(self, setup):
        svc, student, course, video, quiz, pdf = setup
        svc.mark_lesson_complete(student.user_id, course.course_id, video.lesson_id)
        svc.mark_lesson_complete(student.user_id, course.course_id, quiz.lesson_id)
        svc.mark_lesson_complete(student.user_id, course.course_id, pdf.lesson_id)
        pct = svc.get_completion_percentage(student.user_id, course.course_id)
        assert pct == 100.0

    def test_unenrolled_student_cannot_get_progress(self, setup):
        svc, student, course, video, quiz, pdf = setup
        another = Student(name="Frank", email="frank@example.com")
        with pytest.raises(NotEnrolledError):
            svc.get_completion_percentage(another.user_id, course.course_id)


class TestLessonDurations:
    """Verify the estimated_duration_minutes behaviour per lesson type."""

    def test_video_duration(self):
        v = VideoLesson(title="v", duration_seconds=3600)
        assert v.estimated_duration_minutes() == 60

    def test_quiz_duration(self):
        q = QuizLesson(title="q", questions=["Q1", "Q2", "Q3"])
        assert q.estimated_duration_minutes() == 6  # 3 * 2

    def test_pdf_duration(self):
        p = PDFLesson(title="p", page_count=5)
        assert p.estimated_duration_minutes() == 10  # 5 * 2
