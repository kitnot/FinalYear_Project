from extensions import db


class ClassSection(db.Model):
    __tablename__ = "class_section"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    course = db.Column(db.String(100), nullable=False)
    semester = db.Column(db.String(20), nullable=False)
    division = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    @property
    def display_name(self):
        return f"{self.name} ({self.course} - Sem {self.semester} - Div {self.division})"
