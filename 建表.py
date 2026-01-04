import mysql.connector

# 建立数据库连接
conn = mysql.connector.connect(
    host="localhost",   # MySQL服务器地址
    user="your_username",  # MySQL用户名
    password="your_password",  # MySQL密码
    database="sac2024"  # 目标数据库
)

# 创建游标对象
cursor = conn.cursor()

# 建表语句列表
table_statements = [
    """
    CREATE TABLE IF NOT EXISTS users (
        user_id INT NOT NULL AUTO_INCREMENT,
        student_id VARCHAR(50) NOT NULL UNIQUE,
        username VARCHAR(100) NOT NULL,
        password VARCHAR(100) NOT NULL,
        role VARCHAR(50) NOT NULL,
        PRIMARY KEY (user_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS shifts (
        shift_id INT NOT NULL AUTO_INCREMENT,
        shift_day INT NOT NULL,
        shift_number INT NOT NULL,
        shift_window INT NOT NULL,
        shift_status ENUM('待值班', '正常') DEFAULT '正常',
        assistant_id VARCHAR(50),
        assistant_name TEXT,
        start_time TIME,
        end_time TIME,
        PRIMARY KEY (shift_id),
        FOREIGN KEY (assistant_id) REFERENCES users(student_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS duty_records (
        id INT NOT NULL AUTO_INCREMENT,
        shift_id INT NOT NULL,
        duty_date DATETIME,
        shift_number INT NOT NULL,
        shift_window INT NOT NULL,
        check_in_time DATETIME,
        check_out_time DATETIME,
        assistant_id VARCHAR(50) NOT NULL,
        assistant_name TEXT,
        notes TEXT,
        status TEXT,
        PRIMARY KEY (id),
        FOREIGN KEY (shift_id) REFERENCES shifts(shift_id),
        FOREIGN KEY (assistant_id) REFERENCES users(student_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS substitute_requests (
        id INT NOT NULL AUTO_INCREMENT,
        shift_id INT NOT NULL,
        leave_requester_id VARCHAR(50) NOT NULL,
        leave_requester_name TEXT,
        substitute_requester_id VARCHAR(50),
        substitute_requester_name TEXT,
        request_time DATETIME NOT NULL,
        shift_day DATETIME,
        shift_number INT NOT NULL,
        reason VARCHAR(255),
        status ENUM('请假待通过', '请假已通过', '代班待通过', '代班已通过', '请假已拒绝') DEFAULT '请假待通过',
        PRIMARY KEY (id),
        FOREIGN KEY (shift_id) REFERENCES shifts(shift_id),
        FOREIGN KEY (leave_requester_id) REFERENCES users(student_id),
        FOREIGN KEY (substitute_requester_id) REFERENCES users(student_id)
    );
    """
]

# 执行每个建表语句
for statement in table_statements:
    cursor.execute(statement)
    print("Table created successfully.")

# 提交更改
conn.commit()

# 关闭连接
cursor.close()
conn.close()
