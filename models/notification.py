from extensions import db


class AttendanceFinalization(db.Model):
    __tablename__ = "attendance_finalization"
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True)
    course = db.Column(db.String(100), nullable=False)
    semester = db.Column(db.String(20), nullable=False)
    division = db.Column(db.String(20), nullable=False)
    finalized_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    finalized_at = db.Column(db.DateTime, server_default=db.func.now())
    processed_at = db.Column(db.DateTime, nullable=True)
    __table_args__ = (db.UniqueConstraint("date", "course", "semester", "division", name="uq_finalized_class_day"),)


class CollegeHoliday(db.Model):
    __tablename__ = "college_holiday"
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, unique=True, index=True)
    name = db.Column(db.String(120), nullable=False)


class NotificationLog(db.Model):
    __tablename__ = "notification_log"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False, index=True)
    attendance_date = db.Column(db.Date, nullable=False, index=True)
    alert_type = db.Column(db.String(30), nullable=False)  # daily_absence / seven_day_absence
    channel = db.Column(db.String(20), nullable=False)  # sms / whatsapp
    recipient = db.Column(db.String(40), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="queued")
    provider_message_id = db.Column(db.String(120))
    attempts = db.Column(db.Integer, nullable=False, default=0)
    error = db.Column(db.Text)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, server_default=db.func.now(), onupdate=db.func.now())
    student = db.relationship("Student", backref=db.backref("notification_logs", lazy=True))
    __table_args__ = (db.UniqueConstraint("student_id", "attendance_date", "alert_type", "channel", name="uq_student_alert_channel_day"),)
