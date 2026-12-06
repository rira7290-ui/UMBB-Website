
import os
import hmac
import uuid
from datetime import timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, current_app
)
from flask_wtf.csrf import CSRFProtect
from werkzeug.utils import secure_filename
from sqlalchemy import select, func

from models import db, Department, Announcement


# ==================================================
# 1. APPLICATION CONFIGURATION
# ==================================================

app = Flask(__name__)

database_url = os.getenv(
    "DATABASE_URL",
    "sqlite:///umbb_website.db"
)

# Render may provide postgres:// instead of postgresql://
if database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://", "postgresql+psycopg://", 1
    )
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://", "postgresql+psycopg://", 1
    )

app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY", "development-key-change-this"
)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

app.config["UPLOAD_FOLDER"] = os.path.join(
    app.root_path, "static", "uploads"
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("COOKIE_SECURE", "false").lower() == "true"
)

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


# ==================================================
# 2. DATABASE AND CSRF INITIALIZATION
# ==================================================

db.init_app(app)

csrf = CSRFProtect(app)


# ==================================================
# 3. HELPER FUNCTIONS
# ==================================================

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

ALLOWED_CATEGORIES = {
    "Academic",
    "University News",
    "Events",
    "Admissions"
}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def save_uploaded_image(file):
    """Save an uploaded image and return its stored filename."""

    if not file or not file.filename:
        return None

    if not allowed_file(file.filename):
        raise ValueError("Unsupported image format.")

    original_name = secure_filename(file.filename)

    extension = original_name.rsplit(".", 1)[1].lower()

    unique_name = f"{uuid.uuid4().hex}.{extension}"

    file.save(
        os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    )

    return unique_name


def delete_uploaded_image(filename):
    """Delete an image if it exists."""

    if not filename:
        return

    path = os.path.join(
        app.config["UPLOAD_FOLDER"], filename
    )

    if os.path.isfile(path):
        os.remove(path)


def admin_required(view):
    """Protect routes that require administrator access."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("admin_logged_in"):
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped_view


# ==================================================
# 4. PUBLIC PAGES
# ==================================================

@app.route("/")
def index():
    announcements = db.session.execute(
        select(Announcement)
        .order_by(Announcement.created_at.desc())
        .limit(3)
    ).scalars().all()

    return render_template(
        "index.html",
        announcements=announcements
    )


@app.route("/departments")
def departments_page():
    departments = db.session.execute(
        select(Department).order_by(Department.name)
    ).scalars().all()

    return render_template(
        "departments.html",
        departments=departments
    )


@app.route("/announcements")
def announcements_page():
    announcements = db.session.execute(
        select(Announcement)
        .order_by(Announcement.created_at.desc())
    ).scalars().all()

    return render_template(
        "announcements.html",
        announcements=announcements
    )


# ==================================================
# 5. ADMIN LOGIN
# ==================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if session.get("admin_logged_in"):
        return redirect(url_for("admin"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin_username = os.getenv("ADMIN_USERNAME", "")
        admin_password = os.getenv("ADMIN_PASSWORD", "")

        if not admin_username or not admin_password:
            flash("Administrator credentials are not configured.", "danger")
            return redirect(url_for("login"))

        username_valid = hmac.compare_digest(
            username, admin_username
        )

        password_valid = hmac.compare_digest(
            password, admin_password
        )

        if username_valid and password_valid:

            session.clear()

            session["admin_logged_in"] = True

            if request.form.get("remember_me"):
                session.permanent = True

            flash("Welcome back, administrator.", "success")

            return redirect(url_for("admin"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


# ==================================================
# 6. ADMIN DASHBOARD
# ==================================================

@app.route("/admin")
@admin_required
def admin():

    announcements = db.session.execute(
        select(Announcement)
        .order_by(Announcement.created_at.desc())
    ).scalars().all()

    return render_template(
        "admin.html",
        announcements=announcements
    )


# ==================================================
# 7. ADD ANNOUNCEMENT
# ==================================================

@app.route("/admin/add", methods=["POST"])
@admin_required
def add_announcement():

    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    content = request.form.get("content", "").strip()

    if not title or not content or category not in ALLOWED_CATEGORIES:
        flash("Please provide valid announcement information.", "danger")
        return redirect(url_for("admin"))

    if len(title) > 200:
        flash("The title is too long.", "danger")
        return redirect(url_for("admin"))

    image = request.files.get("image")

    try:
        image_filename = save_uploaded_image(image)
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("admin"))

    announcement = Announcement(
        title=title,
        category=category,
        content=content,
        image_filename=image_filename
    )

    try:
        db.session.add(announcement)
        db.session.commit()

    except Exception:
        db.session.rollback()
        if image_filename:
            delete_uploaded_image(image_filename)

        current_app.logger.exception("Could not add announcement.")
        flash("An error occurred while publishing the announcement.", "danger")
        return redirect(url_for("admin"))

    flash("Announcement published successfully.", "success")

    return redirect(url_for("admin"))


# ==================================================
# 8. EDIT ANNOUNCEMENT
# ==================================================

@app.route("/admin/edit/<int:id>", methods=["GET", "POST"])
@admin_required
def edit_announcement(id):

    announcement = db.session.get(Announcement, id)

    if announcement is None:
        flash("Announcement not found.", "danger")
        return redirect(url_for("admin"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        content = request.form.get("content", "").strip()

        if (
            not title
            or not content
            or len(title) > 200
            or category not in ALLOWED_CATEGORIES
        ):
            flash("Please provide valid announcement information.", "danger")
            return redirect(
                url_for("edit_announcement", id=id)
            )

        announcement.title = title
        announcement.category = category
        announcement.content = content

        try:
            db.session.commit()

        except Exception:
            db.session.rollback()
            current_app.logger.exception("Could not edit announcement.")
            flash("An error occurred while updating the announcement.", "danger")
            return redirect(
                url_for("edit_announcement", id=id)
            )

        flash("Announcement updated successfully.", "success")
        return redirect(url_for("admin"))

    return render_template(
        "edit_announcement.html",
        announcement=announcement
    )


# ==================================================
# 9. DELETE ANNOUNCEMENT
# ==================================================

@app.route("/admin/delete/<int:id>", methods=["POST"])
@admin_required
def delete_announcement(id):

    announcement = db.session.get(Announcement, id)

    if announcement is None:
        flash("Announcement not found.", "danger")
        return redirect(url_for("admin"))

    image_filename = announcement.image_filename

    try:
        db.session.delete(announcement)
        db.session.commit()

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not delete announcement.")
        flash("An error occurred while deleting the announcement.", "danger")
        return redirect(url_for("admin"))

    if image_filename:
        delete_uploaded_image(image_filename)

    flash("Announcement deleted successfully.", "success")

    return redirect(url_for("admin"))


# ==================================================
# 4.1 ABOUT UNIVERSITY PAGE
# ==================================================

@app.route("/about")
def about_page():
    return render_template("about.html")


# ==================================================
# 4.2 STUDENT SERVICES PAGE
# ==================================================

@app.route("/services")
def services_page():
    return render_template("services.html")



# ==================================================
# 10. ADMIN LOGOUT
# ==================================================

@app.route("/logout", methods=["POST"])
@admin_required
def logout():

    session.clear()

    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# ==================================================
# 11. DATABASE INITIALIZATION COMMAND
# ==================================================

@app.cli.command("init-db")
def init_db():

    db.create_all()

    print("Database tables created successfully.")


# ==================================================
# 12. INITIAL DEPARTMENTS
# ==================================================

@app.cli.command("seed-departments")
def seed_departments():

    departments_data = [
        (
            "Biology",
            "The Biology Department focuses on the study of living organisms, "
            "their structure, functions and interactions."
        ),
        (
            "Mathematics",
            "The Mathematics Department provides education and research "
            "in mathematical sciences."
        ),
        (
            "Computer Science",
            "The Computer Science Department focuses on programming, "
            "software engineering, networks and information systems."
        ),
        (
            "Physics",
            "The Physics Department studies matter, energy and the "
            "fundamental laws of nature."
        ),
        (
            "Chemistry",
            "The Chemistry Department focuses on chemical substances, "
            "their properties and transformations."
        )
    ]

    added = 0

    for name, description in departments_data:

        existing = db.session.execute(
            select(Department).where(Department.name == name)
        ).scalar_one_or_none()

        if existing is None:
            department = Department(
                name=name,
                description=description
            )

            db.session.add(department)
            added += 1

    db.session.commit()

    print(f"{added} departments added successfully.")


# ==================================================
# 13. ERROR HANDLERS
# ==================================================

@app.errorhandler(413)
def file_too_large(error):
    flash("The uploaded file exceeds the 5 MB limit.", "danger")
    return redirect(url_for("admin")), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
