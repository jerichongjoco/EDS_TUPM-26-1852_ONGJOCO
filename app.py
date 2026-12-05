import os
from pathlib import Path
from flask import Flask, render_template, redirect, url_for, request, flash, send_from_directory
from flask_login import LoginManager, login_user, login_required, logout_user
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd

from forms import RegisterForm, LoginForm
from models import db, User, Student

BASE_DIR = Path(__file__).resolve().parent
OUTPUTS_DIR = BASE_DIR / "outputs"
SUMMARY_CSV = OUTPUTS_DIR / "tables" / "npk_synergy_rice_vs_maize.csv"
BOXPLOT_HTML = OUTPUTS_DIR / "static" / "nk_ratio_boxplot.html"

app = Flask(__name__, instance_relative_config=True)

app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


def load_analytics_context() -> dict:
    context = {
        "project_code": "AGR-03",
        "project_title": "NPK Synergy Ratios: Rice vs. Maize",
        "filter_desc": "Soil_Type in [Loamy, Clay] & pH_Value between 5.5 and 7.5",
        "summary_rows": [],
        "metrics": {},
        "boxplot_fragment": "",
    }

    if SUMMARY_CSV.exists():
        df = pd.read_csv(SUMMARY_CSV, header=[0, 1], index_col=0)
        rice_np = round(float(df.loc["Rice", ("N_to_P", "mean")]), 2) if "Rice" in df.index else 0.0
        maize_np = round(float(df.loc["Maize", ("N_to_P", "mean")]), 2) if "Maize" in df.index else 0.0
        rice_nk = round(float(df.loc["Rice", ("N_to_K", "mean")]), 2) if "Rice" in df.index else 0.0
        maize_nk = round(float(df.loc["Maize", ("N_to_K", "mean")]), 2) if "Maize" in df.index else 0.0
        rice_n = int(df.loc["Rice", ("Nitrogen", "count")]) if "Rice" in df.index else 0
        maize_n = int(df.loc["Maize", ("Nitrogen", "count")]) if "Maize" in df.index else 0

        context["metrics"] = {
            "rice_count": rice_n,
            "maize_count": maize_n,
            "total_comp": rice_n + maize_n,
            "rice_np_mean": rice_np,
            "maize_np_mean": maize_np,
            "rice_nk_mean": rice_nk,
            "maize_nk_mean": maize_nk,
        }

        for crop in df.index:
            context["summary_rows"].append({
                "crop": crop,
                "count": int(df.loc[crop, ("Nitrogen", "count")]),
                "n_mean": round(float(df.loc[crop, ("Nitrogen", "mean")]), 2),
                "p_mean": round(float(df.loc[crop, ("Phosphorus", "mean")]), 2),
                "k_mean": round(float(df.loc[crop, ("Potassium", "mean")]), 2),
                "np_mean": round(float(df.loc[crop, ("N_to_P", "mean")]), 2),
                "nk_mean": round(float(df.loc[crop, ("N_to_K", "mean")]), 2),
                "pk_mean": round(float(df.loc[crop, ("P_to_K", "mean")]), 2),
            })

    if BOXPLOT_HTML.exists():
        context["boxplot_fragment"] = BOXPLOT_HTML.read_text(encoding="utf-8")

    return context


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.route('/outputs/<path:filename>')
def output_files(filename):
    return send_from_directory(OUTPUTS_DIR, filename)


@app.route('/')
def home():
    ctx = load_analytics_context()
    return render_template('home.html', **ctx)


@app.route('/analytics')
def analytics():
    ctx = load_analytics_context()
    return render_template('analytics.html', **ctx)


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact')
def contact():
    return render_template('contact.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip()
        if User.query.filter_by(email=email).first():
            flash("Email already registered.")
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(form.password.data)
        user = User(email=email, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful! Please log in.")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip()
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('students'))
        flash("Invalid email or password.")
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))


@app.route('/students')
@login_required
def students():
    student_list = Student.query.order_by(Student.full_name).all()
    return render_template('students.html', students=student_list)


@app.route('/add-student', methods=['POST'])
@login_required
def add_student():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()

    if not name or not email:
        flash("Full name and email are required.")
        return redirect(url_for('students'))

    if Student.query.filter_by(email=email).first():
        flash("A student with that email already exists.")
        return redirect(url_for('students'))

    student = Student(full_name=name, email=email)
    db.session.add(student)
    db.session.commit()
    flash("Student added successfully!")
    return redirect(url_for('students'))


@app.route('/delete-student/<int:id>')
@login_required
def delete_student(id):
    student = db.get_or_404(Student, id)
    db.session.delete(student)
    db.session.commit()
    flash("Student deleted.")
    return redirect(url_for('students'))


os.makedirs(app.instance_path, exist_ok=True)
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
