from flask import Blueprint, jsonify, request, session
import mysql.connector

shifts_bp = Blueprint('shifts', __name__)


def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="liu13579",
        database="sac2024"
    )


# 添加班次（仅人事管理员）
@shifts_bp.route('/admin/add_shift', methods=['POST'])
def add_shift():
    # 检查是否为人事管理员
    if session.get('role') != 'hr_manager':
        return jsonify({"success": False, "message": "您没有权限添加班次"})

    data = request.json
    shift_time = data.get('shift_time')
    shift_number = data.get('shift_number')
    shift_window = data.get('shift_window')

    # 插入新班次
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('''
        INSERT INTO shifts (shift_time, shift_number, shift_window, shift_status)
        VALUES (%s, %s, %s, '待值班')
        ''', (shift_time, shift_number, shift_window))
        connection.commit()
        return jsonify({"success": True, "message": "班次添加成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 更新值班人员（仅人事管理员）
@shifts_bp.route('/admin/update_shift_personnel', methods=['POST'])
def update_shift_personnel():
    # 检查是否为人事管理员
    if session.get('role') != 'hr_manager':
        return jsonify({"success": False, "message": "您没有权限更换值班人员"})
    data = request.json
    shift_id = data['shift_id']
    assistant_id = data['assistant_id']
    # 确保输入有效
    if not assistant_id:
        return jsonify({"success": False, "message": "值班人员不能为空"})

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('SELECT COUNT(*) FROM users WHERE student_id=%s', (assistant_id,))
        if cursor.fetchone()[0] == 0:
            return jsonify({"success": False, "message": "无效的学号"})

        cursor.execute('UPDATE shifts SET assistant_id=%s WHERE shift_id=%s', (assistant_id, shift_id))
        connection.commit()
        return jsonify({"success": True, "message": "值班人员更新成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 申请请假
@shifts_bp.route('/assistant/apply_leave', methods=['POST'])
def apply_leave():
    data = request.json
    shift_id = data['shift_id']

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            'UPDATE shifts SET shift_status="待值班", assistant_id=NULL WHERE shift_id=%s AND assistant_id=%s',
            (shift_id, session['user_id']))
        connection.commit()
        return jsonify({"success": True, "message": "请假申请成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 申请代班
@shifts_bp.route('/assistant/apply_substitute', methods=['POST'])
def apply_substitute():
    data = request.json
    shift_id = data['shift_id']

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('UPDATE shifts SET shift_status="正常", assistant_id=%s WHERE shift_id=%s',
                       (session['user_id'], shift_id))
        connection.commit()
        return jsonify({"success": True, "message": "代班申请成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()
