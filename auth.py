from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session
import mysql.connector
import hashlib

# 创建蓝图实例
auth_bp = Blueprint('auth', __name__)


# 数据库连接函数
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password='liu13579',
        database="sac2024"
    )


# 密码加密函数
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# 登录页面和登录功能
# 登录路由
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    elif request.method == 'POST':
        data = request.json
        student_id = data['student_id'].strip()  # 去除学号前后的空格
        password = data['password'].strip()      # 去除密码前后的空格

        # 加密密码
        hashed_password = hash_password(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute('''
        SELECT username, role FROM users WHERE student_id=%s AND password=%s
        ''', (student_id, hashed_password))
        result = cursor.fetchone()

        if result:
            username, role = result
            session['student_id'] = student_id
            session['logged_in'] = True
            session['username'] = username
            session['role'] = role
            return jsonify({"success": True, "message": f"欢迎 {username}，角色为 {role}", "role": role})
        else:
            return jsonify({"success": False, "message": "学号或密码错误"})


# 登出路由
@auth_bp.route('/logout')
def logout():
    session.clear()  # 清除会话
    return redirect(url_for('auth.login'))


# 注册页面和注册功能
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        # 渲染注册页面
        return render_template('register.html')
    elif request.method == 'POST':
        # 处理注册表单的POST请求
        data = request.json
        student_id = data['student_id'].strip()  # 去除学号前后的空格
        username = data['username'].strip()      # 去除用户名前后的空格
        password = data['password'].strip()      # 去除密码前后的空格
        role = data['role']          # 去除角色前后的空格

        # 加密密码
        hashed_password = hash_password(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute('''
            INSERT INTO users (student_id, username, password, role)
            VALUES (%s, %s, %s, %s)
            ''', (student_id, username, hashed_password, role))
            connection.commit()
            return jsonify({"success": True, "message": "注册成功"})
        except mysql.connector.Error as err:
            return jsonify({"success": False, "message": str(err)})
        finally:
            cursor.close()
            connection.close()
