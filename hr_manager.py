from flask import Blueprint, jsonify, request, send_file, render_template, redirect
import mysql.connector
import csv
from fun2update_duty_records import update_duty_records
from datetime import datetime, timedelta, time

hr_manager_bp = Blueprint('hr_manager', __name__)


def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password='liu13579',
        database="sac2024"
    )


@hr_manager_bp.route('/hr/menu')
def menu():
    return render_template('hr_menu.html')


@hr_manager_bp.route('/hr/shifts_schedule')
def shifts_schedule():
    return render_template('shifts_schedule.html')


@hr_manager_bp.route('/hr/substitute_requests')
def substitute_requests():
    return render_template('substitute_requests.html')


@hr_manager_bp.route('/hr/duty_records')
def duty_records():
    return render_template('duty_records.html')


@hr_manager_bp.route('/hr/update_duty')
def update_duty():
    update_duty_records()
    return redirect('/hr/duty_records')


# 获取班次表数据
@hr_manager_bp.route('/hr/get_shifts')
def get_shifts():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute('''
            SELECT shift_id, shift_day, shift_number, shift_window, shift_status, assistant_id, assistant_name,
                   TIME_FORMAT(start_time, '%H:%i:%s') AS start_time, 
                   TIME_FORMAT(end_time, '%H:%i:%s') AS end_time
            FROM shifts 
            ORDER BY shift_day ASC, shift_number ASC, shift_window ASC
        ''')
    shifts = cursor.fetchall()
    cursor.close()
    connection.close()
    return jsonify({"shifts": shifts})


# 添加班次
@hr_manager_bp.route('/hr/add_shift', methods=['POST'])
def add_shift():
    data = request.json
    shift_day = data.get('shift_day')
    shift_number = data.get('shift_number')
    shift_window = data.get('shift_window')
    assistant_id = data.get('assistant_id')
    connection = get_db_connection()
    cursor = connection.cursor()
    if assistant_id:
        cursor.execute('select username from users where student_id = %s', (assistant_id,))
        assistant_name = cursor.fetchone()
    else:
        assistant_name = [None]
    try:
        cursor.execute('''
            INSERT INTO shifts (shift_day, shift_number, shift_window, shift_status, assistant_id, assistant_name) 
            VALUES (%s, %s, %s, "正常", %s, %s)
        ''', (shift_day, shift_number, shift_window, assistant_id, assistant_name[0]))
        connection.commit()
        return jsonify({"success": True, "message": "班次添加成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()

# 删除班次
@hr_manager_bp.route('/hr/delete_shift/<int:shift_id>', methods=['DELETE'])
def delete_shift(shift_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('DELETE FROM shifts WHERE shift_id=%s', (shift_id,))
        connection.commit()
        return jsonify({"success": True, "message": "班次删除成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()

# 编辑班次
@hr_manager_bp.route('/hr/edit_shift/<int:shift_id>', methods=['PUT'])
def edit_shift(shift_id):
    data = request.json
    shift_day = data.get('shift_day')
    shift_number = data.get('shift_number')
    shift_window = data.get('shift_window')
    assistant_id = data.get('assistant_id')

    connection = get_db_connection()
    cursor = connection.cursor()
    if assistant_id:
        cursor.execute('select username from users where student_id = %s', (assistant_id,))
        assistant_name = cursor.fetchone()
    else:
        assistant_name = [None]
    try:
        cursor.execute('''
            UPDATE shifts SET shift_day=%s, shift_number=%s, shift_window=%s, assistant_id=%s , assistant_name=%s
            WHERE shift_id=%s
        ''', (shift_day, shift_number, shift_window, assistant_id, assistant_name[0], shift_id))
        connection.commit()
        return jsonify({"success": True, "message": "班次更新成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 更新班次的开始时间和结束时间
@hr_manager_bp.route('/hr/update_shift_times/<int:shift_id>', methods=['PUT'])
def update_shift_times(shift_id):
    data = request.json
    start_time = data.get('start_time')
    end_time = data.get('end_time')

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('''
            UPDATE shifts
            SET start_time=%s, end_time=%s
            WHERE shift_id=%s
        ''', (start_time, end_time, shift_id))
        connection.commit()
        return jsonify({"success": True, "message": "班次时间更新成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 获取值班记录表（支持分页）
@hr_manager_bp.route('/hr/get_duty_records')
def get_duty_records():
    # 获取分页参数
    page = request.args.get('page', default=1, type=int)  # 当前页码，默认为 1
    per_page = request.args.get('per_page', default=10, type=int)  # 每页记录数，默认为 10

    # 计算偏移量
    offset = (page - 1) * per_page

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        # 查询分页数据
        cursor.execute('''
            SELECT id, shift_id,
                   DATE_FORMAT(duty_date, '%Y/%m/%d %H:%i') AS duty_date,
                   shift_number, shift_window, 
                   DATE_FORMAT(check_in_time, '%Y/%m/%d %H:%i') as check_in_time,
                   DATE_FORMAT(check_out_time, '%Y/%m/%d %H:%i') as check_out_time,
                   assistant_id, assistant_name, notes, status
            FROM duty_records
            ORDER BY duty_date DESC, shift_number DESC, shift_window,
                     check_in_time DESC, check_out_time DESC
            LIMIT %s OFFSET %s
        ''', (per_page, offset))
        records = cursor.fetchall()

        # 查询总记录数
        cursor.execute('SELECT COUNT(*) AS total_records FROM duty_records')
        total_records = cursor.fetchone()['total_records']

        cursor.close()
        connection.close()

        # 返回分页数据和总记录数
        return jsonify({
            "records": records,
            "total_records": total_records,
            "page": page,
            "per_page": per_page
        })
    except Exception as e:
        # 发生错误时关闭连接并返回错误信息
        cursor.close()
        connection.close()
        return jsonify({"success": False, "message": str(e)}), 500


# 导出值班记录为 Excel（CSV 格式）
@hr_manager_bp.route('/hr/export_duty_records')
def export_duty_records():
    connection = get_db_connection()
    cursor = connection.cursor()

    # 获取数据
    cursor.execute('SELECT duty_date, shift_number, shift_window, check_in_time, '
                   'check_out_time, assistant_id, assistant_name, notes, '
                   'status FROM duty_records')
    records = cursor.fetchall()

    # 写入 CSV 文件
    output_path = 'duty_records.csv'
    with open(output_path, 'w', newline='') as csvfile:
        csvwriter = csv.writer(csvfile)
        csvwriter.writerow(['班次时间', '班次节数', '班次窗口', '签到时间', '签退时间', '值班人员学号', '值班人员姓名', '备注', '状态'])
        for record in records:
            csvwriter.writerow(record)

    cursor.close()
    connection.close()

    # 返回文件
    return send_file(output_path, as_attachment=True)


# 修改值班记录
@hr_manager_bp.route('/hr/edit_duty_record/<int:record_id>', methods=['PUT'])
def edit_duty_record(record_id):
    data = request.json

    # 如果请求体为空，直接返回错误
    if not data:
        return jsonify({"success": False, "message": "没有提供任何更新字段"})

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # 构建 SQL 更新语句
        update_fields = []
        update_values = []

        if 'check_in_time' in data:
            update_fields.append("check_in_time=%s")
            update_values.append(data['check_in_time'])
        if 'check_out_time' in data:
            update_fields.append("check_out_time=%s")
            update_values.append(data['check_out_time'])
        if 'status' in data:
            update_fields.append("status=%s")
            update_values.append(data['status'])
        if 'assistant_id' in data:
            update_fields.append("assistant_id=%s")
            update_values.append(data['assistant_id'])
        if 'assistant_name' in data:
            update_fields.append("assistant_name=%s")
            update_values.append(data['assistant_name'])

        # 如果没有需要更新的字段，直接返回
        if not update_fields:
            return jsonify({"success": False, "message": "没有提供任何更新字段"})

        # 构建完整的 SQL 语句
        sql = f'''
            UPDATE duty_records 
            SET {', '.join(update_fields)}
            WHERE id=%s
        '''
        update_values.append(record_id)

        # 执行 SQL 语句
        cursor.execute(sql, tuple(update_values))
        connection.commit()
        return jsonify({"success": True, "message": "值班记录更新成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)}), 500
    finally:
        cursor.close()
        connection.close()


# 删除值班记录
@hr_manager_bp.route('/hr/delete_duty_record/<int:record_id>', methods=['DELETE'])
def delete_duty_record(record_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('DELETE FROM duty_records WHERE id=%s', (record_id,))
        connection.commit()
        return jsonify({"success": True, "message": "值班记录删除成功"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)}), 500
    finally:
        cursor.close()
        connection.close()


# 获取代班申请表
@hr_manager_bp.route('/hr/get_substitute_requests')
def get_substitute_requests():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute('''
    SELECT id, leave_requester_id, leave_requester_name, substitute_requester_id, substitute_requester_name,
    DATE_FORMAT(request_time, '%Y/%m/%d %H:%i:%s') AS request_time,
    DATE_FORMAT(shift_day, '%Y/%m/%d') as shift_day,
    shift_number,
    reason,
    status
    FROM substitute_requests 
    ORDER BY request_time DESC;
    ''')
    requests = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify({"requests": requests})


# 处理请假通过
@hr_manager_bp.route('/hr/approve_leave/<int:request_id>', methods=['POST'])
def approve_leave(request_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # 更新代班申请表状态
        cursor.execute('''
            UPDATE substitute_requests SET status="请假已通过" WHERE id=%s
        ''', (request_id,))

        # 更新班次表状态为待值班
        cursor.execute('''
            UPDATE shifts SET shift_status="待值班"
            WHERE shift_id=(SELECT shift_id FROM substitute_requests WHERE id=%s)
        ''', (request_id,))

        connection.commit()
        return jsonify({"success": True, "message": "请假已通过"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 处理请假拒绝
@hr_manager_bp.route('/hr/reject_leave/<int:request_id>', methods=['POST'])
def reject_leave(request_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # 更新代班申请表状态
        cursor.execute('''
            UPDATE shifts SET shift_status = "正常" WHERE shift_id =
            (SELECT shift_id FROM substitute_requests WHERE id=%s)''', (request_id,))
        cursor.execute('''
            UPDATE substitute_requests SET status="请假已拒绝" WHERE id=%s''', (request_id,))
        connection.commit()
        return jsonify({"success": True, "message": "请假已拒绝"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 处理代班通过
@hr_manager_bp.route('/hr/approve_substitute/<int:request_id>', methods=['POST'])
def approve_substitute(request_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # 更新代班申请表状态
        cursor.execute('''
            UPDATE substitute_requests SET status="代班已通过" WHERE id=%s
        ''', (request_id,))

        # 更新值班人员为代班人员
        cursor.execute('''
            UPDATE duty_records SET
            assistant_id= (SELECT substitute_requester_id FROM substitute_requests WHERE id=%s),
            assistant_name=(SELECT substitute_requester_name FROM substitute_requests WHERE id=%s)
            WHERE shift_id=(SELECT shift_id FROM substitute_requests WHERE id=%s)
            and duty_date = (SELECT shift_day FROM substitute_requests WHERE id= %s)
        ''', (request_id, request_id, request_id, request_id))

        connection.commit()
        return jsonify({"success": True, "message": "代班已通过"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 处理代班拒绝
@hr_manager_bp.route('/hr/reject_substitute/<int:request_id>', methods=['POST'])
def reject_substitute(request_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # 更新代班申请表状态
        cursor.execute('''
            UPDATE substitute_requests SET status="请假已通过", 
            substitute_requester_id=NULL, substitute_requester_name=NULL
            WHERE id=%s
        ''', (request_id,))

        # 更新班次状态为待值班
        cursor.execute('''
            UPDATE shifts SET shift_status="待值班"
            WHERE shift_id=(SELECT shift_id FROM substitute_requests WHERE id=%s)
        ''', (request_id,))

        connection.commit()
        return jsonify({"success": True, "message": "代班已拒绝"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


# 删除申请
@hr_manager_bp.route('/hr/delete_request/<int:request_id>', methods=['DELETE'])
def delete_request(request_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute('DELETE FROM substitute_requests WHERE id=%s', (request_id,))
        connection.commit()
        return jsonify({"success": True, "message": "申请已删除"})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


@hr_manager_bp.route('/hr/get_available_up_days')
def select_up_days():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT distinct shift_day from shifts")
        shifts = cursor.fetchall()
        return jsonify({"shifts": shifts})
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": str(err)})
    finally:
        cursor.close()
        connection.close()


@hr_manager_bp.route('/hr/day_update', methods=['POST'])
def day_update():
    data = request.json
    day = data.get('up_day')
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    today = datetime.today()
    tomorrow = today + timedelta(days=1)  # 明天的日期
    cursor.execute('SELECT * FROM shifts WHERE shift_day = %s', (day, ))
    shifts = cursor.fetchall()

    # 遍历班次表，根据 shift_day 计算下一周的实际班次日期，并插入到值班记录表
    for shift in shifts:
        # 根据班次表中的 shift_day 和下周开始的日期，计算出实际的值班日期
        shift_day = shift['shift_day']  # 星期几 (1=星期一, 7=星期日)
        duty_date = tomorrow  # 实际值班时间
        start_time = shift['start_time']
        shift_window = shift['shift_window']
        if isinstance(start_time, timedelta):
            # 转换 timedelta 为 time
            total_seconds = start_time.total_seconds()
            hours = int(total_seconds // 3600)
            minutes = int((total_seconds % 3600) // 60)
            seconds = int(total_seconds % 60)
            start_time = time(hours, minutes, seconds)  # 使用 time() 函数构造时间

        if start_time:
            duty_datetime = datetime.combine(duty_date, start_time)
        else:
            duty_datetime = duty_date

        # 检查是否已存在相同的值班日期和窗口
        cursor.execute('''
                SELECT COUNT(*) AS count FROM duty_records
                WHERE duty_date = %s and shift_window = %s
            ''', (duty_datetime, shift_window,))
        result = cursor.fetchone()

        # 如果记录不存在，则插入
        if result['count'] == 0:
            cursor.execute('''
                    INSERT INTO duty_records (shift_id, duty_date, shift_number, shift_window, assistant_id, assistant_name)
                    VALUES (%s, %s, %s, %s, %s, %s)
                ''', (
            shift['shift_id'], duty_datetime, shift['shift_number'], shift['shift_window'], shift['assistant_id'],
            shift['assistant_name']))

    connection.commit()
    cursor.close()
    connection.close()
    return jsonify({"success": True, "message": '更新成功'})
