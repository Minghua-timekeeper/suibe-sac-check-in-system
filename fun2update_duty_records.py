import schedule
import time
from datetime import datetime, timedelta, time
import mysql.connector

# 获取数据库连接
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password='liu13579',
        database="sac2024"
    )


# 自动更新下一周的值班记录表
def update_duty_records():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # 获取当前日期，并计算下一周的开始日期
    today = datetime.today()
    next_week_start = today + timedelta(days=7 - today.weekday())  # 下周一的日期
    # next_week_start = today  - timedelta(days=1)  # 下周一的日期


    # 从班次表中获取所有班次
    cursor.execute('SELECT * FROM shifts')
    shifts = cursor.fetchall()

    # 遍历班次表，根据 shift_day 计算下一周的实际班次日期，并插入到值班记录表
    for shift in shifts:
        # 根据班次表中的 shift_day 和下周开始的日期，计算出实际的值班日期
        shift_day = shift['shift_day']  # 星期几 (1=星期一, 7=星期日)
        duty_date = next_week_start + timedelta(days=(shift_day - 1))  # 实际值班时间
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
        ''', (duty_datetime,shift_window,))
        result = cursor.fetchone()

        # 如果记录不存在，则插入
        if result['count'] == 0:
            cursor.execute('''
                INSERT INTO duty_records (shift_id, duty_date, shift_number, shift_window, assistant_id, assistant_name)
                VALUES (%s, %s, %s, %s, %s, %s)
            ''', (shift['shift_id'], duty_datetime, shift['shift_number'], shift['shift_window'], shift['assistant_id'], shift['assistant_name']))

    connection.commit()
    cursor.close()
    connection.close()

    print("值班记录表已更新")

