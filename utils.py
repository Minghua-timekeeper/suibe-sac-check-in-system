from functools import wraps
from flask import redirect, session, url_for, flash


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session or session.get('role') != 'admin':
            flash("您需要登录系统管理员账号才能访问此页面。")
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function
