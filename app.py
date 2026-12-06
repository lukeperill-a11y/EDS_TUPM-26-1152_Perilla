"""Flask entry point: AGR-04 Micro-Climate Volatility dashboard (extension of Laboratory Activity 10)."""
import os
import secrets
import threading

from flask import (Flask, render_template, redirect, url_for, request, flash,
                   abort, send_from_directory, jsonify)
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_wtf.csrf import CSRFProtect, CSRFError
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

try:  # optional: load SECRET_KEY from a local, uncommitted .env file
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from analysis import config as C
from analysis.pipeline import run_pipeline, load_cached, FILES
from analysis.loader import PipelineError
from forms import RegisterForm, LoginForm
from models import db, User

csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message = 'Please sign in to access the research dashboard.'
_run_lock = threading.Lock()

OUTPUT_DIRS = {"static": C.OUT_STATIC, "animations": C.OUT_ANIM, "tables": C.OUT_TABLES}
ALLOWED_OUTPUTS = {
    "static": set(FILES["static"]),
    "animations": set(FILES["animations"]),
    "tables": {"cleaned_data.csv", "descriptive_statistics.csv", "daily_volatility.csv",
               "cleaning_summary.json", "results.json"},
}


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)
    key = os.environ.get('SECRET_KEY')
    if not key:
        key = secrets.token_hex(32)
        print("WARNING: SECRET_KEY is not set; using a temporary key (sessions reset on restart). See README.")
    app.config.update(
        SECRET_KEY=key,
        SQLALCHEMY_DATABASE_URI='sqlite:///' + os.path.join(app.instance_path, 'app.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    @app.cli.command('init-db')
    def init_db():
        """Create an empty account database."""
        db.create_all()
        print('Empty account database initialised.')

    @app.template_filter('f')
    def fmt(v, d=2):
        try:
            return f'{float(v):,.{d}f}'
        except (TypeError, ValueError):
            return 'n/a'

    # ---------------- public pages ----------------
    @app.route('/')
    def home():
        return render_template('home.html', C=C)

    @app.route('/methodology')
    def methodology():
        return render_template('methodology.html', C=C)

    # ---------------- authentication ----------------
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        form = RegisterForm()
        if form.validate_on_submit():
            email = form.email.data.strip().lower()
            if User.query.filter_by(email=email).first():
                flash('That email is already registered. Try signing in.', 'error')
                return render_template('register.html', form=form)
            try:
                db.session.add(User(email=email, password=generate_password_hash(form.password.data)))
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash('That email is already registered. Try signing in.', 'error')
                return render_template('register.html', form=form)
            flash('Registration successful! You can now sign in.', 'success')
            return redirect(url_for('login'))
        if request.method == 'POST':
            flash('Please fix the highlighted fields.', 'error')
        return render_template('register.html', form=form)

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard'))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data.strip().lower()).first()
            if user and check_password_hash(user.password, form.password.data):
                login_user(user)
                flash('Signed in successfully.', 'success')
                return redirect(url_for('dashboard'))
            flash('Invalid email or password.', 'error')
        elif request.method == 'POST':
            flash('Please enter a valid email and password.', 'error')
        return render_template('login.html', form=form)

    @app.route('/logout', methods=['POST'])
    def logout():
        logout_user()               # session ends BEFORE the confirmation page is shown
        return redirect(url_for('signed_out'))

    @app.route('/signed-out')
    def signed_out():
        return render_template('signed_out.html')

    # ---------------- protected research views ----------------
    @app.route('/dashboard')
    @login_required
    def dashboard():
        return render_template('dashboard.html', data=load_cached(), C=C, FILES=FILES)

    @app.route('/dataset')
    @login_required
    def dataset():
        return render_template('dataset.html', data=load_cached(), C=C)

    @app.route('/run-analysis', methods=['POST'])
    @login_required
    def run_analysis():
        if not _run_lock.acquire(blocking=False):
            flash('An analysis is already running. Please wait a moment.', 'error')
            return redirect(url_for('dashboard'))
        try:
            out = run_pipeline()
            flash(f"Analysis regenerated in {out['timings']['total_seconds']} s "
                  f"({out['cleaning']['final_rows']} observations analysed).", 'success')
        except PipelineError as e:
            flash(f'Analysis could not run: {e}', 'error')
        except Exception as e:  # unexpected: readable message, details to server log
            app.logger.exception('Unexpected pipeline failure')
            flash('Unexpected error while running the analysis. Check the server log.', 'error')
        finally:
            _run_lock.release()
        return redirect(url_for('dashboard'))

    @app.route('/outputs/<kind>/<path:filename>')
    @login_required
    def outputs(kind, filename):
        if kind not in OUTPUT_DIRS or filename not in ALLOWED_OUTPUTS[kind]:
            abort(404)
        return send_from_directory(OUTPUT_DIRS[kind], filename)

    @app.route('/api/summary')
    @login_required
    def api_summary():
        data = load_cached()
        if not data:
            return jsonify(error='No results yet. Run the analysis first.'), 404
        return jsonify(meta=data['meta'], cleaning=data['cleaning'], results=data['results'])

    # ---------------- errors ----------------
    @app.errorhandler(CSRFError)
    def csrf_error(e):
        flash('Your form or session expired. Please try again.', 'error')
        return redirect(url_for('login'))

    @app.errorhandler(404)
    def not_found(e):
        return render_template('error.html', code=404, msg='Page not found.'), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template('error.html', code=500, msg='Something went wrong on our side.'), 500

    with app.app_context():
        db.create_all()
    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
