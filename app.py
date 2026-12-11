from flask import Flask, redirect, url_for

from flask_login import current_user

from extensions import db, login_manager


def create_app():

    app = Flask(__name__)


    # =========================================================
    # CONFIGURATION
    # =========================================================

    app.config["SECRET_KEY"] = __import__("os").environ.get("SECRET_KEY", "smart-attendance-secret-key-change-later")
    app.config["COLLEGE_NAME"] = __import__("os").environ.get("COLLEGE_NAME", "College")

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///smart_attendance.db"
    )

    app.config[
        "SQLALCHEMY_TRACK_MODIFICATIONS"
    ] = False


    # =========================================================
    # EXTENSIONS
    # =========================================================

    db.init_app(app)

    login_manager.init_app(app)

    login_manager.login_view = "auth.login"


    # =========================================================
    # MODELS
    # =========================================================

    from models.user import User
    from models.student import Student
    from models.attendance import Attendance
    from models.face_embedding import FaceEmbedding
    from models.class_section import ClassSection
    from models.notification import AttendanceFinalization, CollegeHoliday, NotificationLog


    # =========================================================
    # ROUTES
    # =========================================================

    from routes.auth import auth
    from routes.dashboard import dashboard
    from routes.students import students
    from routes.attendance import attendance
    from routes.admin import admin
    from routes.notifications import notifications


    # =========================================================
    # BLUEPRINTS
    # =========================================================

    app.register_blueprint(auth)

    app.register_blueprint(dashboard)

    app.register_blueprint(students)

    app.register_blueprint(attendance)

    app.register_blueprint(admin)
    app.register_blueprint(notifications)


    # =========================================================
    # HOME
    # =========================================================

    @app.route("/")
    def home():

        if current_user.is_authenticated:

            return redirect(
                url_for("dashboard.index")
            )

        return redirect(
            url_for("auth.login")
        )


    # =========================================================
    # DATABASE
    # =========================================================

    with app.app_context():

        db.create_all()
        # Lightweight SQLite migration for existing databases; never alters attendance history.
        from sqlalchemy import inspect, text
        inspector = inspect(db.engine)
        if "student" in inspector.get_table_names():
            columns = {column["name"] for column in inspector.get_columns("student")}
            migrations = {
                "guardian_name": "ALTER TABLE student ADD COLUMN guardian_name VARCHAR(100)",
                "guardian_phone": "ALTER TABLE student ADD COLUMN guardian_phone VARCHAR(20)",
                "guardian_whatsapp": "ALTER TABLE student ADD COLUMN guardian_whatsapp VARCHAR(20)",
                "guardian_notifications_enabled": "ALTER TABLE student ADD COLUMN guardian_notifications_enabled BOOLEAN NOT NULL DEFAULT 0",
            }
            for column, statement in migrations.items():
                if column not in columns:
                    db.session.execute(text(statement))
            db.session.commit()

        # Preserve class-based access assignments in existing SQLite databases.
        inspector = inspect(db.engine)
        if "user" in inspector.get_table_names():
            user_columns = {column["name"] for column in inspector.get_columns("user")}
            if "class_section_id" not in user_columns:
                with db.engine.begin() as connection:
                    connection.execute(text(
                        "ALTER TABLE user ADD COLUMN class_section_id INTEGER REFERENCES class_section(id)"
                    ))

    @app.cli.command("process-parent-alerts")
    def process_parent_alerts_command():
        """Process absence alerts for finalized class-days. Safe to run from Task Scheduler."""
        from services.absence_monitor import process_finalized_absences
        with app.app_context():
            count = process_finalized_absences()
            print(f"Processed {count} finalized class-day record(s).")



    return app


app = create_app()


if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )