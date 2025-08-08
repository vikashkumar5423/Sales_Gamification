from flask import Flask, render_template, jsonify, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os, datetime as dt
from functools import wraps

app = Flask(__name__)

# SECRET KEY for sessions (change this)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")

# Force DB to project root
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "app.db")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# --- Models ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(32), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    role = db.Column(db.String(50), nullable=False, default="User")
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, plain_password: str):
        self.password_hash = generate_password_hash(plain_password)

    def check_password(self, plain_password: str) -> bool:
        return check_password_hash(self.password_hash, plain_password)

    def to_dict(self):
        return {
            "id": self.id,
            "employee_code": self.employee_code,
            "name": self.name,
            "email": self.email,
            "role": self.role,
        }

class KpiSummary(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(32), nullable=False, index=True)
    points_earned = db.Column(db.Integer, nullable=False, default=0)
    target_points = db.Column(db.Integer, nullable=False, default=2000)
    leading_total = db.Column(db.Integer, nullable=False, default=0)
    lagging_total = db.Column(db.Integer, nullable=False, default=0)
    bq_total = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(db.DateTime, nullable=False, default=dt.datetime.utcnow)

# --- Helpers ---
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "employee_code" not in session:
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return wrapper

# --- Pages ---
@app.route("/")
@login_required
def home():
    return render_template("index.html", employee_code=session.get("employee_code"))

@app.route("/login", methods=["GET"])
def login_page():
    # If already logged in, go home
    if "employee_code" in session:
        return redirect(url_for("home"))
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login():
    emp = (request.form.get("employee_code") or "").strip()
    pwd = request.form.get("password") or ""
    u = User.query.filter_by(employee_code=emp).first()
    if not u or not u.check_password(pwd):
        # simple error flow
        return render_template("login.html", error="Invalid credentials", last_emp=emp), 401
    session["employee_code"] = u.employee_code
    session["name"] = u.name
    return redirect(url_for("home"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login_page"))

# --- APIs ---
@app.route("/api/summary")
@login_required
def summary_for_session_user():
    emp = session.get("employee_code")
    row = KpiSummary.query.filter_by(employee_code=emp).first()
    if not row:
        return jsonify({"error": f"No KPI found for {emp}"}), 404
    target = max(row.target_points, 1)
    pct = round((row.points_earned / target) * 100)
    return jsonify({
        "employee_code": emp,
        "points_earned": row.points_earned,
        "target_points": row.target_points,
        "progress_pct": pct,
        "leading_total": row.leading_total,
        "lagging_total": row.lagging_total,
        "bq_total": row.bq_total,
        "updated_at": row.updated_at.isoformat(),
    })

@app.route("/api/users", methods=["GET"])
@login_required
def list_users():
    users = User.query.order_by(User.id).all()
    return jsonify([u.to_dict() for u in users])

@app.route("/api/summary/<employee_code>")
@login_required
def summary_for_user(employee_code):
    row = KpiSummary.query.filter_by(employee_code=employee_code).first()
    if not row:
        return jsonify({"error": "No KPI found for employee", "employee_code": employee_code}), 404
    target = max(row.target_points, 1)
    pct = round((row.points_earned / target) * 100)
    return jsonify({
        "employee_code": employee_code,
        "points_earned": row.points_earned,
        "target_points": row.target_points,
        "progress_pct": pct,
        "leading_total": row.leading_total,
        "lagging_total": row.lagging_total,
        "bq_total": row.bq_total,
        "updated_at": row.updated_at.isoformat(),
    })

# --- Main ---
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
