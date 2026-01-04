from flask import Flask, render_template, send_file
import qrcode
import os
from auth import auth_bp
from user_management import user_management_bp
from assistant import assistant_bp
from hr_manager import hr_manager_bp
import secrets
import socket
import waitress
import webbrowser

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # 生成一个 32 字符的十六进制字符串

current_file_path = os.path.abspath(__file__)
current_directory = os.path.dirname(current_file_path)
STATIC_FOLDER = os.path.join(current_directory, 'static')
ABSOLUTE_STATIC_PATH = STATIC_FOLDER


def generate_qr_code():
    # 获取本机 IP 地址
    host_ip = socket.gethostbyname(socket.gethostname())
    # 使用获取到的 IP 地址拼接 QR 码生成的 URL
    data_to_encode = f"http://{host_ip}:5000/auth/login"
    file_name = 'qrcode.png'
    try:
        os.makedirs(ABSOLUTE_STATIC_PATH, exist_ok=True)
    except Exception as e:
        print("Error creating directory:", e)
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data_to_encode)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    file_path = os.path.join(ABSOLUTE_STATIC_PATH, file_name)
    try:
        img.save(file_path)
    except Exception as e:
        print("Error saving image:", e)
    return file_name


@app.route('/')
def index():
    qr_code = generate_qr_code()
    return render_template('index.html', qr_code=qr_code)

# 注册蓝图
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(user_management_bp, url_prefix='/admin')
app.register_blueprint(assistant_bp, url_prefix='/assistant')
app.register_blueprint(hr_manager_bp)

if __name__ == '__main__':
    # 获取本机 IP 地址
    host_ip = socket.gethostbyname(socket.gethostname())
    webbrowser.open(f'http://{host_ip}:5000/')  # 自动打开浏览器访问根路由
    # 启动 Waitress 服务
    waitress.serve(app, host='0.0.0.0', port=5000)
