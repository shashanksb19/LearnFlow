"""LearnFlow LMS — end-to-end demo script.

Run with:  python main.py
"""

from lms.models.lesson import PDFLesson, QuizLesson, VideoLesson
from lms.models.user import Admin, Instructor, Student
from lms.repositories.in_memory import (
    InMemoryCourseRepository,
    InMemoryEnrollmentRepository,
    InMemoryProgressRepository,
    InMemoryUserRepository,
)
from lms.services.course_service import CourseService
from lms.services.enrollment_service import EnrollmentService
from lms.services.progress_service import ProgressService


def build_container():
    """Wire up repositories and services (poor-man's DI container)."""
    user_repo = InMemoryUserRepository()
    course_repo = InMemoryCourseRepository()
    enrollment_repo = InMemoryEnrollmentRepository()
    progress_repo = InMemoryProgressRepository()

    course_svc = CourseService(user_repo, course_repo, enrollment_repo)
    enrollment_svc = EnrollmentService(
        user_repo, course_repo, enrollment_repo, progress_repo
    )
    progress_svc = ProgressService(
        user_repo, course_repo, enrollment_repo, progress_repo
    )
    return user_repo, course_svc, enrollment_svc, progress_svc


def main():
    user_repo, course_svc, enrollment_svc, progress_svc = build_container()

    # --- Create users ---
    admin = Admin(name="Admin Alice", email="admin@learnflow.io")
    instructor = Instructor(name="Instructor Bob", email="bob@learnflow.io")
    student = Student(name="Student Carol", email="carol@learnflow.io")
    for u in (admin, instructor, student):
        user_repo.save(u)

    print(f"Users created: {admin}, {instructor}, {student}")

    # --- Build a course ---
    course = course_svc.create_course(
        actor_id=instructor.user_id,
        title="Python for Data Science",
        description="A comprehensive introduction to Python for DS workflows.",
    )
    print(f"\nCourse created: {course}")

    module1 = course_svc.add_module(instructor.user_id, course.course_id, "Getting Started")
    module2 = course_svc.add_module(instructor.user_id, course.course_id, "Data Wrangling")

    # Add lessons to module 1
    course_svc.add_lesson(
        instructor.user_id,
        course.course_id,
        module1.module_id,
        VideoLesson(title="Welcome Video", video_url="http://cdn/welcome.mp4", duration_seconds=300),
    )
    course_svc.add_lesson(
        instructor.user_id,
        course.course_id,
        module1.module_id,
        PDFLesson(title="Setup Guide", pdf_url="http://cdn/setup.pdf", page_count=8),
    )

    # Add lessons to module 2
    quiz_lesson = QuizLesson(
        title="Pandas Quiz",
        questions=["What is a DataFrame?", "Explain groupby.", "What is merge?"],
        passing_score=80,
    )
    course_svc.add_lesson(
        instructor.user_id,
        course.course_id,
        module2.module_id,
        quiz_lesson,
    )

    refreshed = course_svc.get_course(course.course_id)
    print(f"Course after setup: {refreshed}")

    # --- Enroll student ---
    enrollment = enrollment_svc.enroll(student.user_id, course.course_id)
    print(f"\nEnrollment: {enrollment}")

    # --- Track progress ---
    all_ids = refreshed.get_all_lesson_ids()
    print(f"\nAll lesson IDs in course: {all_ids}")

    pct = progress_svc.get_completion_percentage(student.user_id, course.course_id)
    print(f"Completion before any lessons: {pct}%")

    progress_svc.mark_lesson_complete(student.user_id, course.course_id, all_ids[0])
    pct = progress_svc.get_completion_percentage(student.user_id, course.course_id)
    print(f"After completing lesson 1: {pct}%")

    progress_svc.mark_lesson_complete(student.user_id, course.course_id, all_ids[1])
    progress_svc.mark_lesson_complete(student.user_id, course.course_id, all_ids[2])
    pct = progress_svc.get_completion_percentage(student.user_id, course.course_id)
    print(f"After completing all lessons: {pct}%")

    # --- Demo: duplicate completion guard ---
    from lms.exceptions import LessonAlreadyCompletedError
    try:
        progress_svc.mark_lesson_complete(student.user_id, course.course_id, all_ids[0])
    except LessonAlreadyCompletedError as exc:
        print(f"\nEdge-case caught: {exc}")

    # --- Demo: deletion guard ---
    from lms.exceptions import CourseHasActiveEnrollmentsError
    try:
        course_svc.delete_course(instructor.user_id, course.course_id)
    except CourseHasActiveEnrollmentsError as exc:
        print(f"Edge-case caught: {exc}")

    print("\nDemo complete.")


if __name__ == "__main__":
    main()
