from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
import mysql.connector
from functools import  wraps
from datetime import datetime, timedelta, timezone
import logging
# 创建一个蓝图实例
assistant_bp = Blueprint('assistant', __name__)

logging.basicConfig(
    level=logging.DEBUG,  # 设置日志级别
    format='%(asctime)s - %(levelname)s - %(message)s',  # 设置日志格式
    handlers=[
        logging.FileHandler("app.log", encoding='utf-8'),  # 设置编码为UTF-8
    ]
)

# 数据库连接函数
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="liu13579",
        database="sac2024"
    )


# 验证是否为助理用户的装饰器
def assistant_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if 'logged_in' not in session or session.get('role') != 'assistant':
            flash('您需要登录助理用户账号才能访问此页面。')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return wrap


# 助理用户菜单页面
@assistant_bp.route('/menu')
@assistant_required
def menu():
    return render_template('menu.html')


@assistant_bp.route('/duty_records')
@assistant_required
def assistant_duty_records():
    return render_template('assistant_duty_records.html')


@assistant_bp.route('/check_in_out')
@assistant_required
def check_in_out():
    return render_template('check_in_out.html')


@assistant_bp.route('/substitute_requests')
@assistant_required
def substitute_requests():
    return render_template('assistant_substitute_requests.html')


# 获取可值班的班次
@assistant_bp.route('/get_available_shifts')
def get_available_shifts():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # 假设session中存储了当前用户的assistant_id
    assistant_id = session.get('student_id')
    # 查询duty_records表中可值班的班次（备注为null）
    cursor.execute('''
        SELECT id, shift_id,
        DATE_FORMAT(duty_date, '%Y/%m/%d %H:%i') AS duty_date,
        shift_number, shift_window 
        FROM duty_records 
        WHERE assistant_id=%s AND (status IS NULL or check_out_time IS NULL)
    ''', (assistant_id,))
    shifts = cursor.fetchall()
    cursor.close()
    connection.close()
    return jsonify({"shifts": shifts})


@assistant_bp.route('/submit_check_in', methods=['POST'])
def submit_check_in():
    data = request.json
    record_id = data.get('duty_record_id')  # 获取 duty_record 的 id
    check_type = data.get('check_type')
    notes = data.get('notes')

    current_time = datetime.now()
    logging.info('用户提交签到/签退请求: 用户ID=%s, 类型=%s', record_id, check_type)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # 获取班次信息
    cursor.execute(''' 
        SELECT duty_date, shift_number, check_in_time, check_out_time
        FROM duty_records WHERE id=%s AND (status IS NULL or check_in_time IS NOT NULL)
    ''', (record_id,))
    shift = cursor.fetchone()

    if shift is None:
        logging.warning('未找到班次信息，记录ID=%s', record_id)
        return jsonify({"success": False, "message": "未找到班次信息"})

    check_in_time = shift['check_in_time']
    check_out_time = shift['check_out_time']
    duty_date = shift['duty_date']

    # 签到逻辑
    if check_type == 'check_in':
        if check_in_time is None:
            if current_time.date() > duty_date.date():
                cursor.execute(''' 
                    UPDATE duty_records SET 
                    status = CONCAT_WS('-', status, "未在当天签到"), 
                    notes = CONCAT_WS('-', notes, %s),
                    check_in_time = %s
                    WHERE id = %s
                ''', (notes, current_time, record_id))
                connection.commit()
                logging.info('签到失败: 签到需要在当日完成，记录ID=%s', record_id)
                return jsonify({"success": True, "message": "签到需要在当日完成"})
            if current_time < (duty_date - timedelta(minutes=30)):
                logging.warning('签到失败: 不能提前30分钟签到，记录ID=%s', record_id)
                return jsonify({"success": False, "message": "不能提前30分钟签到"})
            elif current_time > (duty_date + timedelta(minutes=30)):
                cursor.execute('''
                    UPDATE duty_records 
                    SET status='迟到', notes=%s, check_in_time=%s WHERE id = %s
                ''', (notes, current_time, record_id))
                connection.commit()
                logging.info('签到成功: 迟到超过30分钟，记录ID=%s', record_id)
                return jsonify({"success": True, "message": "签到成功，你已迟到超过30min"})
            else:
                cursor.execute('''
                    UPDATE duty_records 
                    SET status='正常', notes=%s, check_in_time=%s WHERE id = %s
                ''', (notes, current_time, record_id))
                connection.commit()
                logging.info('签到成功，记录ID=%s', record_id)
                return jsonify({"success": True, "message": "签到成功"})
        else:
            logging.warning('签到失败: 你已签到，请勿重复签到，记录ID=%s', record_id)
            return jsonify({"success": False, "message": "你已签到，请勿重复签到"})

    # 签退逻辑
    elif check_type == 'check_out':
        if check_in_time is None:
            logging.warning('签退失败: 你还未进行签到，记录ID=%s', record_id)
            return jsonify({"success": False, "message": "你还未进行签到，请签到后再进行签退"})
        elif check_out_time is None:
            if current_time.date() != duty_date.date():
                cursor.execute('''
                    UPDATE duty_records SET 
                    status = CONCAT_WS('-', status, "未在当天签退"), 
                    notes = CONCAT_WS('-', notes, %s),
                    check_out_time = %s
                    WHERE id = %s
                ''', (notes, current_time, record_id))
                connection.commit()
                logging.info('签退失败: 签退需要在当日完成，记录ID=%s', record_id)
                return jsonify({"success": True, "message": "签退需要在当日完成"})
            # 处理签退逻辑
            if current_time < (duty_date + timedelta(minutes=60)):
                cursor.execute('''
                    UPDATE duty_records SET 
                    status = CONCAT_WS('-', status, "早退"), 
                    notes = CONCAT_WS('-', notes, %s),
                    check_out_time = %s
                    WHERE id = %s
                ''', (notes, current_time, record_id))
                connection.commit()
                logging.info('签退成功: 提前签退，记录ID=%s', record_id)
                return jsonify({"success": True, "message": "你提前超过20min签退，已备注早退异常"})

            cursor.execute('''
                UPDATE duty_records 
                SET status= CONCAT_WS('-', status, "已值班"), 
                notes= CONCAT_WS('-', notes, %s),
                check_out_time= %s
                WHERE id= %s
            ''', (notes, current_time, record_id))
            connection.commit()
            logging.info('签退成功，记录ID=%s', record_id)
            return jsonify({"success": True, "message": "签退成功"})
        else:
            logging.warning('签退失败: 你已签退，请勿重复签退，记录ID=%s', record_id)
            return jsonify({"success": False, "message": "你已签退，请勿重复签退"})

    cursor.close()
    connection.close()

# 自动签退未签退的班次
@assistant_bp.route('/api/auto_check_out', methods=['POST'])
def auto_check_out():
    connection = get_db_connection()
    cursor = connection.cursor()

    # 自动签退当天未完成签退的班次，时间为每天16:30后
    now = datetime.now()
    cutoff_time = datetime(now.year, now.month, now.day, 16, 30)

    cursor.execute('''
        UPDATE duty_records
        SET notes='本日未签退'
        WHERE check_out_time IS NULL AND NOW() > %s
    ''', (cutoff_time,))

    connection.commit()
    cursor.close()
    connection.close()

    return jsonify({"success": True, "message": "未签退的班次已自动签退"})


# 助理查看请假信息表
@assistant_bp.route('/get_substitute_requests')
@assistant_required
def get_substitute_requests():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    assistant_id = session.get('student_id')
    cursor.execute('''
    SELECT id, leave_requester_id,leave_requester_name, substitute_requester_id, substitute_requester_name,
    DATE_FORMAT(request_time, '%Y/%m/%d %H:%i') AS request_time,
    DATE_FORMAT(shift_day, '%Y/%m/%d') as shift_day,
    shift_number,
    reason,
    status
    FROM substitute_requests 
    WHERE leave_requester_id = %s or substitute_requester_id = %s
    ORDER BY request_time ASC;
    ''', (assistant_id, assistant_id, ))
    requests = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify({"requests": requests})


# 助理申请请假
@assistant_bp.route('/leave_request', methods=['POST'])
@assistant_required
def leave_request():
    data = request.get_json()  # 获取前端发送的 JSON 数据
    shift_id = data.get('shift_id')
    reason = data.get('reason')
    if not shift_id or not reason:
        return jsonify({"success": False, "message": "请假理由或班次 ID 缺失"}), 400
    request_time = datetime.strptime(data.get('leave_time'), '%Y/%m/%d %H:%M:%S')
    leave_requester_id = session.get('student_id')
    assistant_name = session.get('username')
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute('''
        SELECT EXISTS (SELECT 1 FROM substitute_requests WHERE shift_id = %s AND status != '请假已拒绝' AND status != '代班已通过');
    ''', (shift_id,))
    shift_results = cursor.fetchone()
    print(shift_results,shift_id)
    if shift_results[0] == 1:
        return jsonify({"success": False, "message": "你已对该班次进行请假，请勿重复请假"})
    cursor.execute('''select duty_date, shift_number, assistant_name 
    from duty_records where shift_id = %s and status is NULL''', (shift_id, ))
    shift = cursor.fetchone()
    if shift:
        shift_day = shift[0]
        shift_number = shift[1]
        cursor.fetchall()
        cursor.execute('''INSERT INTO substitute_requests 
        (shift_id, leave_requester_id, leave_requester_name, request_time, shift_day, shift_number, reason)
        VAlUES
        (%s, %s, %s, %s, %s, %s, %s)''',
        (shift_id, leave_requester_id, assistant_name, request_time, shift_day, shift_number, reason))
        connection.commit()
        cursor.close()
        connection.close()
        return jsonify({"success": True, "message": "你已成功提出请假申请,请等待人事部进行审批"})


# 助理申请代班
@assistant_bp.route('/apply_substitute', methods=['POST'])
@assistant_required
def apply_substitute():
    data = request.get_json()  # 获取前端发送的 JSON 数据
    shift_id = data.get('shift_id')
    shift_window = data.get('shift_window')
    if not shift_id:
        return jsonify({"success": False, "message": "班次 ID 缺失"}), 400
    substitute_requester_id = session.get('student_id')
    assistant_name = session.get('username')
    connection = get_db_connection()
    cursor = connection.cursor()
    # if int(shift_window) == 3:
    #     cursor.execute('''SELECT shift_window FROM shifts WHERE assistant_id = %s''', (substitute_requester_id,))
    #     results = cursor.fetchall()
    #     for result in results:
    #         result = int(result[0])
    #         if result == 3:
    #             cursor.execute('''UPDATE shifts SET shift_status = '正常' where shift_id = %s''', (shift_id,))
    #             cursor.execute('''UPDATE substitute_requests
    #                     SET substitute_requester_id = %s, substitute_requester_name = %s, status = '代班待通过' where shift_id = %s limit 1''',
    #                            (substitute_requester_id, assistant_name, shift_id,))
    #             connection.commit()
    #             cursor.close()
    #             connection.close()
    #             return jsonify({"success": True, "message": "你已经成功申请代班，请等待人事部审核"})
    #         elif result != 3:
    #             continue
    #     return jsonify({"success": False, "message": "抱歉，你非三号窗口助理，不能代班三号窗口"})
    cursor.execute('''UPDATE shifts SET shift_status = '正常' where shift_id = %s''', (shift_id,))
    cursor.execute('''UPDATE substitute_requests 
                            SET substitute_requester_id = %s, substitute_requester_name = %s, status = '代班待通过' where shift_id = %s 
                            order by shift_day DESC limit 1''',
                   (substitute_requester_id, assistant_name, shift_id,))
    connection.commit()
    cursor.close()
    connection.close()
    return jsonify({"success": True, "message": "你已经成功申请代班，请等待人事部审核"})


# 查看助理用户的班次记录
@assistant_bp.route('/shifts')
@assistant_required
def view_shifts():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # 只查询当前登录用户的班次
    cursor.execute('SELECT * FROM shifts')
    shifts = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('shifts.html', shifts=shifts)


# 查看助理用户的值班记录
@assistant_bp.route('/get_duty_records')
@assistant_required
def check_in_out_records():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    assistant_id = session.get('student_id')
    # 只查询当前登录用户的签到签退记录
    cursor.execute('''SELECT id, shift_id, duty_date, shift_number, shift_window, 
                      DATE_FORMAT(check_in_time, '%Y/%m/%d %H:%i') as check_in_time,
                      DATE_FORMAT(check_out_time, '%Y/%m/%d %H:%i') as check_out_time,
                      assistant_id, assistant_name, notes, status 
                      FROM duty_records 
                      WHERE assistant_id = %s
                      ORDER BY duty_date DESC, shift_number DESC, 
                      check_in_time DESC, check_out_time DESC''', (assistant_id,))
    records = cursor.fetchall()
    for record in records:
        record['duty_date'] = record['duty_date'].strftime('%Y/%m/%d %H:%M:%S')

    cursor.close()
    connection.close()

    return jsonify({"records": records})
