from flask import Blueprint, request, jsonify, render_template
import mysql.connector
from utils import admin_required
from auth import hash_password


user_management_bp = Blueprint('user_management', __name__)


def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="liu13579",
        database="sac2024"
    )


# 用户管理页面：读取所有用户
@user_management_bp.route('/manage_users', methods=['GET'])
@admin_required
def manage_users():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute('SELECT * FROM users')
    users = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('manage_users.html', users=users)


# 添加新用户
@user_management_bp.route('/users', methods=['POST'])
@admin_required
def add_user():
    data = request.json
    student_id = data['student_id']
    username = data['username']
    password = hash_password(data['password'])
    role = data['role']

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('''
        INSERT INTO users (student_id, username, password, role)
        VALUES (%s, %s, %s, %s)
        ''', (student_id, username, password, role))
        connection.commit()
        return jsonify({"success": True, "message": "用户添加成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 更新用户信息
@user_management_bp.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    data = request.json
    role = data.get('role')

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('UPDATE users SET role=%s WHERE user_id=%s', (role, user_id))
        connection.commit()
        return jsonify({"success": True, "message": "用户信息更新成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 删除用户
@user_management_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('DELETE FROM users WHERE user_id=%s', (user_id,))
        connection.commit()
        return jsonify({"success": True, "message": "用户删除成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()