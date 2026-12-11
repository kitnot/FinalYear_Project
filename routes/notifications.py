from datetime import date, datetime
import re
from urllib.parse import quote
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from extensions import db
from models.student import Student
from models.notification import AttendanceFinalization, CollegeHoliday, NotificationLog
from routes.admin_required import admin_required
from services.absence_monitor import process_finalized_absences

notifications = Blueprint("notifications", __name__, url_prefix="/admin/notifications")


@notifications.route("/")
@login_required
@admin_required
def index():
    logs = NotificationLog.query.order_by(NotificationLog.created_at.desc()).limit(250).all()
    finalizations = AttendanceFinalization.query.order_by(AttendanceFinalization.date.desc()).limit(50).all()
    holidays = CollegeHoliday.query.order_by(CollegeHoliday.date.asc()).all()
    classes = db.session.query(Student.course, Student.semester, Student.division).distinct().order_by(
        Student.course, Student.semester, Student.division
    ).all()
    whatsapp_links = {}
    for log in logs:
        if log.channel == "whatsapp_manual" and log.status == "ready" and log.recipient:
            digits = re.sub(r"\D", "", log.recipient)
            if 8 <= len(digits) <= 15:
                whatsapp_links[log.id] = f"https://wa.me/{digits}?text={quote(log.message)}"
    return render_template("notifications.html", logs=logs, finalizations=finalizations, holidays=holidays, classes=classes, today=date.today().isoformat(), config=current_app.config, whatsapp_links=whatsapp_links)


@notifications.route("/finalize", methods=["POST"])
@login_required
@admin_required
def finalize_day():
    raw_date = request.form.get("date", "").strip()
    course = request.form.get("course", "").strip()
    semester = request.form.get("semester", "").strip()
    division = request.form.get("division", "").strip()
    try:
        day = date.fromisoformat(raw_date)
    except ValueError:
        flash("Choose a valid attendance date.")
        return redirect(url_for("notifications.index"))
    if not all([course, semester, division]):
        flash("Course, semester, and division are required.")
        return redirect(url_for("notifications.index"))
    existing = AttendanceFinalization.query.filter_by(date=day, course=course, semester=semester, division=division).first()
    if existing:
        flash("That class and date have already been finalized.")
        return redirect(url_for("notifications.index"))
    record = AttendanceFinalization(date=day, course=course, semester=semester, division=division, finalized_by=current_user.id)
    db.session.add(record)
    db.session.commit()
    # Process this newly finalized class-day immediately; scheduled processing can retry failures later.
    process_finalized_absences(day, only_date=day)
    flash("Attendance finalized and parent alerts processed. Check notification history for delivery status.")
    return redirect(url_for("notifications.index"))


@notifications.route("/process", methods=["POST"])
@login_required
@admin_required
def process_now():
    count = process_finalized_absences()
    flash(f"Processed {count} finalized class-day record(s). Failed sends are visible in notification history and can be retried.")
    return redirect(url_for("notifications.index"))


@notifications.route("/holiday", methods=["POST"])
@login_required
@admin_required
def add_holiday():
    raw_date = request.form.get("date", "").strip()
    name = request.form.get("name", "").strip()
    try:
        day = date.fromisoformat(raw_date)
    except ValueError:
        flash("Choose a valid holiday date.")
        return redirect(url_for("notifications.index"))
    if not name:
        flash("Holiday name is required.")
        return redirect(url_for("notifications.index"))
    if not CollegeHoliday.query.filter_by(date=day).first():
        db.session.add(CollegeHoliday(date=day, name=name))
        db.session.commit()
    flash("Holiday saved.")
    return redirect(url_for("notifications.index"))


@notifications.route("/retry/<int:log_id>", methods=["POST"])
@login_required
@admin_required
def retry(log_id):
    log = NotificationLog.query.get_or_404(log_id)
    if log.status in ("sent", "delivered", "sending"):
        flash("This notification is already sent or currently being processed.")
    elif log.channel in ("in_app", "whatsapp_manual"):
        flash("This is a manual alert. Open the WhatsApp link and press Send, or review the in-app alert; no automatic message is sent.")
    else:
        flash("Automatic provider retry is unavailable in this no-API configuration. Existing historical records have been preserved.")
    return redirect(url_for("notifications.index"))
