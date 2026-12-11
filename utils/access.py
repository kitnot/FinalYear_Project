from flask_login import current_user
from models.student import Student


def scoped_students_query():
    """Admins see all students; staff see only their assigned class."""
    query = Student.query
    if not current_user.is_admin:
        section = current_user.class_section
        if section is None:
            return query.filter(Student.id == -1)
        query = query.filter(
            Student.course == section.course,
            Student.semester == section.semester,
            Student.division == section.division,
        )
    return query


def get_scoped_student_or_404(student_id):
    return scoped_students_query().filter_by(id=student_id).first_or_404()
