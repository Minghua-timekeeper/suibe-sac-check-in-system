import pandas as pd
import mysql.connector
from mysql.connector import Error
from auth import hash_password
import math  # 用于检查 NaN


# 配置数据库连接
def connect_to_database():
    try:
        connection = mysql.connector.connect(
            host='localhost',  # 数据库主机地址
            user='root',  # 数据库用户名
            password='liu13579',  # 数据库密码
            database='sac2024'  # 数据库名称
        )
        if connection.is_connected():
            print("成功连接到数据库")
        return connection
    except Error as e:
        print(f"错误: {e}")
        return None


def start_time(shift_number):
    if shift_number == 1:
        return "08:30:00"
    elif shift_number == 2:
        return "09:50:00"
    elif shift_number == 3:
        return "12:30:00"
    elif shift_number == 4:
        return "14:30:00"


def end_time(shift_number):
    if shift_number == 1:
        return "9:50:00"
    elif shift_number == 2:
        return "12:30:00"
    elif shift_number == 3:
        return "14:30:00"
    elif shift_number == 4:
        return "16:30:00"



# 批量插入数据
def insert_data_from_excel(file_path, connection):
    try:
        # 使用 pandas 读取 Excel 文件
        df = pd.read_excel(file_path)

        # 创建游标对象
        cursor = connection.cursor()

        # SQL 插入语句
        insert_query = """
        INSERT INTO  shifts (shift_day, shift_number, shift_window, assistant_id, assistant_name, start_time, end_time)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        # 将数据转换为列表，并逐行插入
        for _, row in df.iterrows():
            # 检查 student_id 是否为 NaN
            if pd.isna(row['student_id']):
                print("发现缺失的 student_id，跳过该记录")
                continue  # 跳过该条记录

            # 检查 duty_time 是否为 NaN（可选，如果需要）
            if pd.isna(row['duty_time']):
                print("发现缺失的 username，跳过该记录")
                continue  # 跳过该条记录

            if pd.isna(row['shift_window']):
                print("发现缺失的 shift_window，跳过该记录")
                continue  # 跳过该条记录

            if pd.isna(row['shift_number']):
                print("发现缺失的 shift_number，跳过该记录")
                continue  # 跳过该条记录

            if pd.isna(row['username']):
                print("发现缺失的 assistant_name，跳过该记录")
                continue  # 跳过该条记录

            try:
                data_tuple = (int(row['duty_time']), int(row['shift_number']),
                              int(row["shift_window"]), int(row['student_id']), row['username'],
                              start_time(int(row['shift_number'])), end_time(int(row['shift_number'])))
                cursor.execute(insert_query, data_tuple)
            except mysql.connector.IntegrityError as err:
                # 捕获学号重复的错误
                if err.errno == 1062:  # 1062 是 MySQL 重复键的错误码
                    print(f"学号 {row['student_id']} 已存在，跳过该记录")
                else:
                    print(f"错误: {err}")
                    raise  # 重新抛出错误以便进一步处理

        # 提交更改
        connection.commit()
        print("数据已成功导入")

    except Error as e:
        print(f"错误: {e}")
        if connection:
            connection.rollback()


# 主程序入口
if __name__ == "__main__":
    # 数据库连接
    connection = connect_to_database()

    if connection:
        # 批量插入数据
        insert_data_from_excel("data.xlsx", connection)

        # 关闭数据库连接
        connection.close()
