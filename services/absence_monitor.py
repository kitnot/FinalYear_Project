from datetime import date, datetime, timedelta
from flask import current_app
from sqlalchemy.exc import IntegrityError
from extensions import db
from models.student import Student
from models.attendance import Attendance
from models.notification import AttendanceFinalization, CollegeHoliday, NotificationLog


def _is_weekday(day):
    return day.weekday() < 5 and CollegeHoliday.query.filter_by(date=day).first() is None


def _message(student, alert_type, start_date, end_date):
    college = current_app.config.get("COLLEGE_NAME", "College")
    if alert_type == "daily_absence":
        return (f"Dear Parent/Guardian, {student.name} ({student.student_id}) was marked absent at "
                f"{college} on {end_date.strftime('%d %b %Y')}. Please contact the college if you need clarification.")
    return (f"Dear Parent/Guardian, our records indicate that {student.name} ({student.student_id}) "
            f"has been absent for seven consecutive college working days, from {start_date.strftime('%d %b %Y')} "
            f"to {end_date.strftime('%d %b %Y')}. Please contact {college} to discuss the absence.")


def _queue_and_send(student, attendance_date, alert_type, message):
    """Create an in-app alert and optional WhatsApp click-to-chat action.

    No messages are sent automatically. A staff member must review the message
    and press Send in WhatsApp. In-app alerts exist even when contact details or
    guardian consent are missing, so admins can still see absence events.
    """
    recipient = (student.guardian_whatsapp or student.guardian_phone or "")
    records = [("in_app", "admin", "ready")]
    if student.guardian_notifications_enabled and recipient:
        records.append(("whatsapp_manual", recipient, "ready"))

    for channel, destination, initial_status in records:
        existing = NotificationLog.query.filter_by(
            student_id=student.id, attendance_date=attendance_date,
            alert_type=alert_type, channel=channel,
        ).first()
        if existing:
            continue
        db.session.add(NotificationLog(
            student_id=student.id, attendance_date=attendance_date,
            alert_type=alert_type, channel=channel, recipient=destination,
            message=message, status=initial_status, attempts=0,
        ))
    db.session.commit()


def _absence_streak(student, end_date):
    """Count backwards through finalized working days for this student's class."""
    days = (AttendanceFinalization.query
            .filter_by(course=student.course or "", semester=student.semester or "", division=student.division or "")
            .filter(AttendanceFinalization.date <= end_date)
            .order_by(AttendanceFinalization.date.desc()).all())
    streak_dates = []
    for finalized in days:
        if not _is_weekday(finalized.date):
            continue
        present = Attendance.query.filter_by(student_id=student.id, date=finalized.date).filter(
            Attendance.status.ilike("present")
        ).first()
        if present:
            break
        streak_dates.append(finalized.date)
    return len(streak_dates), (min(streak_dates) if streak_dates else None)


def process_finalized_absences(target_date=None, only_date=None):
    """Process unprocessed finalized class-days; safe to rerun (unique log keys)."""
    target_date = target_date or date.today()
    query = AttendanceFinalization.query.filter(
        AttendanceFinalization.date <= target_date,
        AttendanceFinalization.processed_at.is_(None),
    )
    if only_date is not None:
        query = query.filter(AttendanceFinalization.date == only_date)
    finalizations = query.order_by(AttendanceFinalization.date.asc()).all()
    processed = 0
    for finalization in finalizations:
        if not _is_weekday(finalization.date):
            finalization.processed_at = datetime.now()
            db.session.commit()
            continue
        students = Student.query.filter_by(
            course=finalization.course, semester=finalization.semester,
            division=finalization.division,
        ).all()
        for student in students:
            present = Attendance.query.filter_by(
                student_id=student.id, date=finalization.date
            ).filter(Attendance.status.ilike("present")).first()
            if present:
                continue
            daily_message = _message(student, "daily_absence", finalization.date, finalization.date)
            _queue_and_send(student, finalization.date, "daily_absence", daily_message)
            streak, start = _absence_streak(student, finalization.date)
            if streak == 7 and start:
                seven_message = _message(student, "seven_day_absence", start, finalization.date)
                _queue_and_send(student, finalization.date, "seven_day_absence", seven_message)
        finalization.processed_at = datetime.now()
        db.session.commit()
        processed += 1
    return processed
