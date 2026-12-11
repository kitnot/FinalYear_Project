from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from extensions import db
from models.user import User
from models.class_section import ClassSection
from routes.admin_required import admin_required


admin = Blueprint("admin", __name__, url_prefix="/admin")


# ==============================
# ADMIN DASHBOARD
# ==============================
@admin.route("/")
@login_required
@admin_required
def index():
    users = User.query.order_by(User.username.asc()).all()
    classes = ClassSection.query.order_by(ClassSection.name.asc()).all()

    return render_template(
        "admin.html",
        users=users,
        classes=classes
    )


# ==============================
# CREATE NEW USER
# ==============================
@admin.route("/create-user", methods=["POST"])
@login_required
@admin_required
def create_user():

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "staff")
    class_section_id = request.form.get("class_section_id", "").strip()

    if not username or not password:
        flash("Username and password are required.")
        return redirect(url_for("admin.index"))

    if role not in ["admin", "staff"]:
        role = "staff"

    existing_user = User.query.filter_by(
        username=username
    ).first()

    if existing_user:
        flash("Username already exists.")
        return redirect(url_for("admin.index"))

    section_id = int(class_section_id) if class_section_id.isdigit() else None
    if role == "staff" and section_id is None:
        flash("Assign a class/section to every staff user.")
        return redirect(url_for("admin.index"))
    if section_id is not None and not ClassSection.query.get(section_id):
        flash("Selected class/section does not exist.")
        return redirect(url_for("admin.index"))

    new_user = User(
        username=username,
        role=role,
        active=True,
        class_section_id=section_id
    )

    new_user.set_password(password)

    db.session.add(new_user)
    db.session.commit()

    flash(
        f"User '{username}' created successfully."
    )

    return redirect(url_for("admin.index"))


# ==============================
# ENABLE / DISABLE USER
# ==============================
@admin.route("/toggle/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def toggle_user(user_id):

    user = User.query.get_or_404(user_id)

    # Prevent administrator from disabling themselves
    if user.id == current_user.id:
        flash("You cannot disable your own account.")
        return redirect(url_for("admin.index"))

    # Toggle account status
    user.active = not user.active

    db.session.commit()

    if user.active:
        status = "enabled"
    else:
        status = "disabled"

    flash(
        f"User '{user.username}' is now {status}."
    )

    return redirect(url_for("admin.index"))


# ==============================
# CHANGE USER ROLE
# ==============================
@admin.route("/role/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def change_role(user_id):

    user = User.query.get_or_404(user_id)

    # Prevent administrator from changing their own role
    if user.id == current_user.id:
        flash("You cannot change your own role.")
        return redirect(url_for("admin.index"))

    role = request.form.get("role")

    if role not in ["admin", "staff"]:
        flash("Invalid role selected.")
        return redirect(url_for("admin.index"))

    if role == "staff" and user.class_section_id is None:
        flash("Assign a class/section before changing this user to Staff.")
        return redirect(url_for("admin.index"))

    user.role = role

    db.session.commit()

    flash(
        f"User '{user.username}' role updated to {role}."
    )

    return redirect(url_for("admin.index"))

@admin.route("/assign-class/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def assign_class(user_id):
    user = User.query.get_or_404(user_id)
    raw_section_id = request.form.get("class_section_id", "").strip()
    if user.id == current_user.id:
        flash("You cannot change your own class assignment here.")
        return redirect(url_for("admin.index"))
    if raw_section_id == "":
        if user.role == "staff":
            flash("Staff users must have an assigned class/section.")
            return redirect(url_for("admin.index"))
        user.class_section_id = None
    else:
        if not raw_section_id.isdigit():
            flash("Invalid class/section selected.")
            return redirect(url_for("admin.index"))
        section = ClassSection.query.get(int(raw_section_id))
        if section is None:
            flash("Selected class/section does not exist.")
            return redirect(url_for("admin.index"))
        user.class_section_id = section.id
    db.session.commit()
    flash(f"Class assignment updated for '{user.username}'.")
    return redirect(url_for("admin.index"))


@admin.route("/create-class", methods=["POST"])
@login_required
@admin_required
def create_class():
    name = request.form.get("name", "").strip()
    course = request.form.get("course", "").strip()
    semester = request.form.get("semester", "").strip()
    division = request.form.get("division", "").strip()
    if not all([name, course, semester, division]):
        flash("Class name, course, semester, and division are required.")
        return redirect(url_for("admin.index"))
    if ClassSection.query.filter_by(name=name).first():
        flash("A class/section with that name already exists.")
        return redirect(url_for("admin.index"))
    db.session.add(ClassSection(name=name, course=course, semester=semester, division=division))
    db.session.commit()
    flash(f"Class/section '{name}' created.")
    return redirect(url_for("admin.index"))


@admin.route("/delete-class/<int:section_id>", methods=["POST"])
@login_required
@admin_required
def delete_class(section_id):
    section = ClassSection.query.get_or_404(section_id)
    if section.assigned_users:
        flash("This class is assigned to users. Reassign those users before deleting it.")
        return redirect(url_for("admin.index"))
    db.session.delete(section)
    db.session.commit()
    flash(f"Class/section '{section.name}' deleted.")
    return redirect(url_for("admin.index"))


@admin.route("/delete-user/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot delete your own account.")
        return redirect(url_for("admin.index"))
    if user.role == "admin":
        remaining_admins = User.query.filter_by(role="admin", active=True).count()
        if user.active and remaining_admins <= 1:
            flash("Cannot remove the last active administrator.")
            return redirect(url_for("admin.index"))
    username = user.username
    # Preserve audit/history safety: remove access by deactivating rather than hard-deleting.
    user.active = False
    user.username = f"removed_{user.id}_{user.username}"[:80]
    user.class_section_id = None
    db.session.commit()
    flash(f"User '{username}' was removed and deactivated. Historical records are preserved.")
    return redirect(url_for("admin.index"))
