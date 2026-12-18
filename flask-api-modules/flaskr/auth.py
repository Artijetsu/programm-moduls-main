import functools
import sqlite3
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from .db import get_db

bp = Blueprint('auth', __name__)


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get('user_id')
    g.user = get_db().execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone() if user_id else None


@bp.route('/register', methods=('GET', 'POST'))
def register():
    if request.method == 'POST':
        email = request.form.get('reg_email', '').strip().lower()
        password = request.form.get('reg_pass', '')
        error = None
        if '@' not in email or '.' not in email.rsplit('@', 1)[-1]:
            error = 'Укажите корректную электронную почту.'
        elif len(password) < 6:
            error = 'Пароль должен содержать минимум 6 символов.'
        if error is None:
            try:
                db = get_db()
                cursor = db.execute('INSERT INTO users (email, password) VALUES (?, ?)',
                                    (email, generate_password_hash(password)))
                db.commit()
            except sqlite3.IntegrityError:
                error = 'Этот адрес уже зарегистрирован.'
            else:
                session.clear()
                session['user_id'] = cursor.lastrowid
                return redirect(url_for('blog.index'))
        flash(error, 'error')
    return render_template('auth/register.html')


@bp.route('/login', methods=('GET', 'POST'))
def login():
    if request.method == 'POST':
        email = request.form.get('log_name', '').strip().lower()
        password = request.form.get('log_pass', '')
        user = get_db().execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        if user is None or not check_password_hash(user['password'], password):
            flash('Неверная почта или пароль.', 'error')
        else:
            session.clear()
            session['user_id'] = user['id']
            return redirect(url_for('blog.index'))
    return render_template('auth/login.html')


@bp.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('blog.index'))


def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash('Сначала войдите в аккаунт.', 'error')
            return redirect(url_for('auth.login'))
        return view(**kwargs)
    return wrapped_view
