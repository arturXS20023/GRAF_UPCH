import os
from datetime import datetime
from functools import wraps
from urllib.parse import quote
from flask import Flask, render_template, request, redirect, url_for, flash, abort, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import text

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "CHANGE-ME-before-deployment")
db_url = os.environ.get("DATABASE_URL", "sqlite:///graf_upch.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
elif db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "0") == "1"
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="staff")
    full_name = db.Column(db.String(160), default="")
    position = db.Column(db.String(160), default="")
    phone = db.Column(db.String(60), default="")
    telegram = db.Column(db.String(120), default="")
    active = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(10), nullable=False, index=True)
    kind = db.Column(db.String(20), nullable=False, default="shoot") # shoot / info
    title = db.Column(db.String(240), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="pending")
    departure = db.Column(db.String(10), default="")
    start_time = db.Column(db.String(10), default="")
    return_time = db.Column(db.String(30), default="")
    address = db.Column(db.String(500), default="")
    tasks = db.Column(db.Text, default="")
    people = db.Column(db.Text, default="")
    vehicle = db.Column(db.String(160), default="")
    driver = db.Column(db.String(160), default="")
    responsible = db.Column(db.String(160), default="")
    creator_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(24)
    return session["_csrf"]
app.jinja_env.globals["csrf_token"] = csrf_token

@app.before_request
def csrf_protect():
    if request.method == "POST":
        sent = request.form.get("_csrf", "")
        if not sent or sent != session.get("_csrf"):
            abort(400, "Проверка безопасности не пройдена. Обновите страницу.")

@app.route("/")
def index():
    if not current_user.is_authenticated:
        return redirect(url_for("login"))
    date = request.args.get("date") or datetime.now().strftime("%Y-%m-%d")
    # Main shoots first; informational items always after them.
    entries = Assignment.query.filter_by(date=date, status="approved").order_by(
        Assignment.kind.asc(), Assignment.departure.asc(), Assignment.start_time.asc()
    ).all()
    pending = []
    if current_user.role == "admin":
        pending = Assignment.query.filter_by(status="pending").order_by(Assignment.date.asc()).all()
    return render_template("index.html", entries=entries, pending=pending, date=date)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip()).first()
        if user and user.active and user.check_password(request.form.get("password", "")):
            login_user(user)
            return redirect(url_for("index"))
        flash("Неверный логин или пароль.", "error")
    return render_template("login.html")

@app.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/new", methods=["GET", "POST"])
@login_required
def new_assignment():
    if request.method == "POST":
        kind = request.form.get("kind", "shoot")
        if kind not in ("shoot", "info"):
            abort(400)
        item = Assignment(
            date=request.form.get("date", ""),
            kind=kind,
            title=request.form.get("title", "").strip(),
            status="pending",
            departure=request.form.get("departure", ""),
            start_time=request.form.get("start_time", ""),
            return_time=request.form.get("return_time", ""),
            address=request.form.get("address", "").strip(),
            tasks=request.form.get("tasks", "").strip(),
            people=request.form.get("people", "").strip(),
            vehicle=request.form.get("vehicle", "").strip(),
            driver=request.form.get("driver", "").strip(),
            responsible=request.form.get("responsible", "").strip(),
            creator_id=current_user.id
        )
        if not item.date or not item.title:
            flash("Укажите дату и название.", "error")
            return render_template("assignment_form.html", item=None)
        db.session.add(item)
        db.session.commit()
        flash("Заявка отправлена администратору на подтверждение.", "success")
        return redirect(url_for("index", date=item.date))
    return render_template("assignment_form.html", item=None)

@app.route("/edit/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit_assignment(item_id):
    item = db.session.get_or_404(Assignment, item_id)
    if current_user.role != "admin" and item.creator_id != current_user.id:
        abort(403)
    if current_user.role != "admin" and item.status != "pending":
        abort(403)
    if request.method == "POST":
        for field in ["date","title","departure","start_time","return_time","address","tasks","people","vehicle","driver","responsible"]:
            setattr(item, field, request.form.get(field, "").strip())
        item.kind = request.form.get("kind", item.kind)
        if current_user.role != "admin":
            item.status = "pending"
        db.session.commit()
        flash("Изменения сохранены.", "success")
        return redirect(url_for("index", date=item.date))
    return render_template("assignment_form.html", item=item)

@app.post("/approve/<int:item_id>")
@login_required
@admin_required
def approve(item_id):
    item = db.session.get_or_404(Assignment, item_id)
    item.status = "approved"
    db.session.commit()
    flash("Заявка опубликована в графике.", "success")
    return redirect(url_for("index", date=item.date))

@app.post("/delete/<int:item_id>")
@login_required
@admin_required
def delete(item_id):
    item = db.session.get_or_404(Assignment, item_id)
    date = item.date
    db.session.delete(item)
    db.session.commit()
    flash("Запись удалена.", "success")
    return redirect(url_for("index", date=date))

@app.route("/employees", methods=["GET", "POST"])
@login_required
def employees():
    if request.method == "POST":
        abort(403)
    people = User.query.filter_by(active=True).order_by(User.full_name.asc()).all()
    return render_template("employees.html", people=people)

@app.route("/employees/add", methods=["GET", "POST"])
@login_required
@admin_required
def add_employee():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or len(password) < 12 or User.query.filter_by(username=username).first():
            flash("Укажите уникальный логин и пароль не короче 12 символов.", "error")
        else:
            u = User(username=username, role="staff", full_name=request.form.get("full_name",""),
                     position=request.form.get("position",""), phone=request.form.get("phone",""),
                     telegram=request.form.get("telegram",""))
            u.set_password(password)
            db.session.add(u); db.session.commit()
            flash("Сотрудник добавлен.", "success")
            return redirect(url_for("employees"))
    return render_template("employee_add.html")

@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    if request.method == "POST":
        old = request.form.get("old_password", "")
        new = request.form.get("new_password", "")
        if not current_user.check_password(old):
            flash("Текущий пароль указан неверно.", "error")
        elif len(new) < 12:
            flash("Новый пароль должен содержать не менее 12 символов.", "error")
        else:
            current_user.set_password(new); db.session.commit()
            flash("Пароль изменён.", "success")
            return redirect(url_for("account"))
    return render_template("account.html")

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="Недостаточно прав для этого действия."), 403

@app.errorhandler(400)
def bad_request(e):
    return render_template("error.html", code=400, message=getattr(e, "description", "Некорректный запрос.")), 400

def init_db():
    with app.app_context():
        db.create_all()
        # Optional bootstrap users are created once. Never overwrite existing accounts.
        seed = os.environ.get("SEED_ACCOUNTS", "1") == "1"
        if seed and User.query.count() == 0:
            import json
            raw = os.environ.get("INITIAL_USERS_JSON", "[]")
            try:
                accounts = json.loads(raw)
            except Exception:
                accounts = []
            for row in accounts:
                u = User(username=row["username"], role=row["role"], full_name=row.get("full_name", ""))
                u.set_password(row["password"])
                db.session.add(u)
            db.session.commit()

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
