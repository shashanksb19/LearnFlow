"""Custom exceptions for the LearnFlow LMS."""


class LMSError(Exception):
    """Base exception for all LMS errors."""


class UserNotFoundError(LMSError):
    def __init__(self, user_id: str):
        super().__init__(f"User '{user_id}' not found.")


class CourseNotFoundError(LMSError):
    def __init__(self, course_id: str):
        super().__init__(f"Course '{course_id}' not found.")


class ModuleNotFoundError(LMSError):
    def __init__(self, module_id: str):
        super().__init__(f"Module '{module_id}' not found.")


class LessonNotFoundError(LMSError):
    def __init__(self, lesson_id: str):
        super().__init__(f"Lesson '{lesson_id}' not found.")


class AlreadyEnrolledError(LMSError):
    def __init__(self, student_id: str, course_id: str):
        super().__init__(
            f"Student '{student_id}' is already enrolled in course '{course_id}'."
        )


class NotEnrolledError(LMSError):
    def __init__(self, student_id: str, course_id: str):
        super().__init__(
            f"Student '{student_id}' is not enrolled in course '{course_id}'."
        )


class UnauthorizedError(LMSError):
    def __init__(self, user_id: str, action: str):
        super().__init__(f"User '{user_id}' is not authorized to perform: {action}.")


class CourseHasActiveEnrollmentsError(LMSError):
    def __init__(self, course_id: str, count: int):
        super().__init__(
            f"Cannot delete course '{course_id}': {count} active enrollment(s) exist."
        )


class LessonAlreadyCompletedError(LMSError):
    def __init__(self, student_id: str, lesson_id: str):
        super().__init__(
            f"Lesson '{lesson_id}' is already marked complete for student '{student_id}'."
        )


class LessonNotInCourseError(LMSError):
    def __init__(self, lesson_id: str, course_id: str):
        super().__init__(
            f"Lesson '{lesson_id}' does not belong to course '{course_id}'."
        )
