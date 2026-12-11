from flask import (
    Blueprint,
    render_template
)

from flask_login import login_required, current_user

from models.student import Student
from models.attendance import Attendance

from datetime import date


dashboard = Blueprint(
    "dashboard",
    __name__,
    url_prefix="/dashboard"
)


@dashboard.route("/")
@login_required
def index():

    today = date.today()

    student_query = Student.query
    attendance_query = Attendance.query.join(Student).filter(Attendance.date == today)
    if not current_user.is_admin:
        section = current_user.class_section
        if section is None:
            student_query = student_query.filter(Student.id == -1)
            attendance_query = attendance_query.filter(Student.id == -1)
        else:
            student_query = student_query.filter(Student.course == section.course, Student.semester == section.semester, Student.division == section.division)
            attendance_query = attendance_query.filter(Student.course == section.course, Student.semester == section.semester, Student.division == section.division)
    total_students = student_query.count()

    present_today = attendance_query.filter(Attendance.status == "Present").count()

    absent_today = max(
        total_students - present_today,
        0
    )

    recent_attendance = attendance_query.order_by(Attendance.time.desc()).limit(10).all()

    return render_template(
        "dashboard.html",
        total_students=total_students,
        present_today=present_today,
        absent_today=absent_today,
        recent_attendance=recent_attendance
    )