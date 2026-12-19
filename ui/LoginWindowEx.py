import os
import random
import time
import smtplib
from email.mime.text import MIMEText
import sys

from PyQt6.QtWidgets import (
    QMessageBox, QDialog, QLabel,
    QLineEdit, QPushButton, QVBoxLayout, QToolButton
)
from PyQt6 import QtCore

from modules.users import Users
from modules.user import User
from ui.LoginWindow import Ui_MainWindow


class PasswordToggleMixin:
    def add_password_toggle_button(self, line_edit):
        """Thêm nút hiển thị mật khẩu"""
        button = QToolButton(line_edit)
        button.setText("👁")
        button.setCheckable(True)
        button.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        button.setStyleSheet("""
            QToolButton {
                border: none;
                background: transparent;
                font-size: 16px;
                padding: 0px;
                margin: 0px;
                color: #ff99bb;
            }
            QToolButton:hover {
                color: #ff6b8b;
            }
        """)
        button.clicked.connect(lambda: self.toggle_password_field(line_edit, button))

        QtCore.QTimer.singleShot(0, lambda: self.position_password_button(line_edit, button))
        return button

    def position_password_button(self, line_edit, button):
        if not line_edit or not button:
            return

        button_width = 28
        button_height = 28
        x = line_edit.width() - button_width - 12
        y = (line_edit.height() - button_height) // 2

        button.setFixedSize(button_width, button_height)
        button.move(x, y)
        button.raise_()
        button.show()

    def toggle_password_field(self, line_edit, button):
        if button.isChecked():
            line_edit.setEchoMode(QLineEdit.EchoMode.Normal)
            button.setText("🙈")
        else:
            line_edit.setEchoMode(QLineEdit.EchoMode.Password)
            button.setText("👁")


class OtpDialog(QDialog):
    def __init__(self, otp_code, expire_time, parent=None):
        super().__init__(parent)

        self.otp_code = otp_code
        self.expire_time = expire_time
        self.failed_attempts = 0

        self.setWindowTitle("Xác thực OTP")
        self.setFixedSize(380, 190)

        self.lblTitle = QLabel("Nhập mã OTP đã được gửi tới email")
        self.leOtp = QLineEdit()
        self.leOtp.setPlaceholderText("Nhập mã OTP gồm 6 số")
        self.btnVerify = QPushButton("Xác nhận OTP")

        self.setStyleSheet("""
            QDialog {
                background-color: #1f1f1f;
                color: white;
            }
            QLabel {
                color: white;
                font-size: 13px;
                margin-top: 6px;
            }
            QLineEdit {
                background-color: #2b2b2b;
                color: white;
                border: 1px solid #555;
                border-radius: 10px;
                padding: 8px;
                min-height: 20px;
            }
            QLineEdit:focus {
                border: 1px solid #EC407A;
            }
            QPushButton {
                background-color: #EC407A;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 8px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #D81B60;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.addWidget(self.lblTitle)
        layout.addWidget(self.leOtp)
        layout.addWidget(self.btnVerify)
        self.setLayout(layout)

        self.btnVerify.clicked.connect(self.verify_otp)

    def verify_otp(self):
        otp_input = self.leOtp.text().strip()

        if time.time() > self.expire_time:
            QMessageBox.warning(self, "Hết hạn", "Mã OTP đã hết hạn!")
            self.reject()
            return

        if otp_input == self.otp_code:
            QMessageBox.information(self, "Thành công", "OTP đúng!")
            self.accept()
            return

        self.failed_attempts += 1
        remain = 3 - self.failed_attempts

        if remain <= 0:
            QMessageBox.critical(self, "Thất bại", "Bạn đã nhập sai OTP quá 3 lần!")
            self.reject()
        else:
            QMessageBox.warning(self, "Sai OTP", f"OTP không đúng! Còn {remain} lần thử.")


class ResetPasswordDialog(QDialog, PasswordToggleMixin):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.btnNewToggle = None
        self.btnConfirmToggle = None

        self.setWindowTitle("Đổi mật khẩu")
        self.setFixedSize(400, 220)

        self.lblNew = QLabel("Nhập mật khẩu mới")
        self.leNewPassword = QLineEdit()
        self.leNewPassword.setEchoMode(QLineEdit.EchoMode.Password)
        self.leNewPassword.setPlaceholderText("Nhập mật khẩu mới")
        self.leNewPassword.setStyleSheet("""
            QLineEdit {
                background-color: #2b2b2b;
                color: white;
                border: 1px solid #555;
                border-radius: 10px;
                padding: 8px 40px 8px 8px;
                min-height: 20px;
            }
            QLineEdit:focus {
                border: 1px solid #EC407A;
            }
        """)

        self.lblConfirm = QLabel("Nhập lại mật khẩu mới")
        self.leConfirmPassword = QLineEdit()
        self.leConfirmPassword.setEchoMode(QLineEdit.EchoMode.Password)
        self.leConfirmPassword.setPlaceholderText("Nhập lại mật khẩu mới")
        self.leConfirmPassword.setStyleSheet("""
            QLineEdit {
                background-color: #2b2b2b;
                color: white;
                border: 1px solid #555;
                border-radius: 10px;
                padding: 8px 40px 8px 8px;
                min-height: 20px;
            }
            QLineEdit:focus {
                border: 1px solid #EC407A;
            }
        """)

        self.btnSave = QPushButton("Lưu mật khẩu")

        self.setStyleSheet("""
            QDialog {
                background-color: #1f1f1f;
                color: white;
            }
            QLabel {
                color: white;
                font-size: 13px;
                margin-top: 6px;
            }
            QPushButton {
                background-color: #EC407A;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 8px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #D81B60;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.addWidget(self.lblNew)
        layout.addWidget(self.leNewPassword)
        layout.addWidget(self.lblConfirm)
        layout.addWidget(self.leConfirmPassword)
        layout.addWidget(self.btnSave)
        self.setLayout(layout)

        self.btnNewToggle = self.add_password_toggle_button(self.leNewPassword)
        self.btnConfirmToggle = self.add_password_toggle_button(self.leConfirmPassword)

        self.btnSave.clicked.connect(self.accept_if_valid)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.btnNewToggle:
            self.position_password_button(self.leNewPassword, self.btnNewToggle)
        if self.btnConfirmToggle:
            self.position_password_button(self.leConfirmPassword, self.btnConfirmToggle)

    def accept_if_valid(self):
        new_password = self.leNewPassword.text().strip()
        confirm_password = self.leConfirmPassword.text().strip()

        if not new_password or not confirm_password:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập đầy đủ mật khẩu!")
            return

        if new_password != confirm_password:
            QMessageBox.warning(self, "Lỗi", "Mật khẩu nhập lại không khớp!")
            return

        self.accept()

    def get_new_password(self):
        return self.leNewPassword.text().strip()


class LoginWindowEx(PasswordToggleMixin):
    """Class điều khiển login"""

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def __init__(self):
        super().__init__()

        base_dir = self.get_base_path()
        users_path = os.path.join(base_dir, "data", "users.json")
        remember_path = os.path.join(base_dir, "data", "remember.json")

        self.user_manager = Users(users_path)
        self.remember_manager = Users(remember_path)

        self.home_window = None
        self.register_window = None
        self.btnPasswordToggle = None

        self.leUsername = None
        self.lePassword = None
        self.radKH = None
        self.radNV = None
        self.cbGNDN = None
        self.btnDangnhap = None
        self.btnDangky = None
        self.btnQuenMK = None

        self.main_window = None
        self._old_resize_event = None

    def setupUi(self, MainWindow):
        """Gắn UI vào MainWindow"""
        self.main_window = MainWindow
        ui = Ui_MainWindow()
        ui.setupUi(MainWindow)

        self.leUsername = ui.leUsername
        self.lePassword = ui.lePassword
        self.radKH = ui.radKH
        self.radNV = ui.radNV
        self.cbGNDN = ui.cbGNDN
        self.btnDangnhap = ui.btnDangnhap
        self.btnDangky = ui.btnDangky
        self.btnQuenMK = ui.btnQuenMK

        self.leUsername.setStyleSheet("""
            QLineEdit {
                color: #C2185B;
            }
        """)

        self.lePassword.setEchoMode(QLineEdit.EchoMode.Password)
        self.lePassword.setStyleSheet("""
            QLineEdit {
                border: 2px solid #ffb6d1;
                border-radius: 15px;
                padding: 10px 45px 10px 15px;
                background-color: white;
                font-size: 14px;
                color: #C2185B;
            }
            QLineEdit:focus {
                border: 2px solid #ff6b8b;
                background-color: #fff9fc;
            }
            QLineEdit:hover {
                border: 2px solid #ff8bb0;
            }
        """)

        self.btnPasswordToggle = self.add_password_toggle_button(self.lePassword)

        self._old_resize_event = MainWindow.resizeEvent

        def custom_resize_event(event):
            if callable(self._old_resize_event):
                self._old_resize_event(event)
            self.reposition_password_button()

        MainWindow.resizeEvent = custom_resize_event

        QtCore.QTimer.singleShot(0, self.reposition_password_button)
        QtCore.QTimer.singleShot(100, self.reposition_password_button)

        self.load_remembered_user()
        self.setupSignalAndSlot()

    def showWindow(self):
        if self.main_window:
            self.main_window.show()

    def setupSignalAndSlot(self):
        self.btnDangnhap.clicked.connect(self.process_login)
        self.btnDangky.clicked.connect(self.process_open_register)
        self.cbGNDN.stateChanged.connect(self.process_remember_password)
        self.btnQuenMK.clicked.connect(self.process_forgot_password)

    def process_open_register(self):
        try:
            from ui.RegisterWindowEx import RegisterWindowEx

            self.register_window = RegisterWindowEx()
            self.register_window.show()
            if self.main_window:
                self.main_window.close()

        except Exception as e:
            QMessageBox.warning(self.main_window, "Lỗi", f"Không thể mở cửa sổ đăng ký: {str(e)}")
            import traceback
            traceback.print_exc()

    def normalize_role(self, role_value):
        role = str(role_value).strip().lower()
        if role in ["admin", "seller", "employee"]:
            return "staff"
        if role in ["customer", "khachhang", "khách hàng"]:
            return "customer"
        return role

    def find_user_by_username(self, username):
        username = username.strip().lower()
        users = self.user_manager.load_users()
        for user in users:
            if user.username.lower() == username:
                return user
        return None

    def get_selected_role(self):
        if self.radKH.isChecked():
            return "customer"
        if self.radNV.isChecked():
            return "staff"
        return ""

    def process_login(self):
        uid = self.leUsername.text().strip()
        pwd = self.lePassword.text().strip()
        role = self.get_selected_role()

        if not uid or not pwd:
            QMessageBox.warning(self.main_window, "Thông báo", "Vui lòng nhập đầy đủ thông tin đăng nhập!")
            return

        if not role:
            QMessageBox.warning(self.main_window, "Thông báo", "Vui lòng chọn loại tài khoản!")
            return

        try:
            user_found = self.find_user_by_username(uid)

            if user_found is None:
                QMessageBox.warning(self.main_window, "Lỗi", "❌ Đăng nhập sai thông tin!")
                return

            actual_role = self.normalize_role(user_found.role)

            if user_found.password != pwd:
                QMessageBox.warning(self.main_window, "Lỗi", "❌ Đăng nhập sai thông tin!")
                return

            if actual_role != role:
                QMessageBox.warning(
                    self.main_window,
                    "Lỗi",
                    "❌ Đăng nhập sai thông tin!"
                )
                return

            if self.cbGNDN.isChecked():
                self.remember_manager.users = []
                remember_user = User(
                    id=1,
                    username=uid,
                    password=pwd,
                    role=role,
                    name=user_found.name,
                    email=user_found.email
                )
                self.remember_manager.add_user(remember_user)
            else:
                self.remember_manager.users = []
                self.remember_manager.save_users()

            if self.main_window:
                self.main_window.close()

            from ui.HomeWindowEx import HomeWindowEx
            self.home_window = HomeWindowEx(
                role=actual_role,
                user_id=user_found.id,
                user_name=user_found.name
            )
            self.home_window.show()

        except Exception as e:
            import traceback
            print("Lỗi đăng nhập:")
            traceback.print_exc()
            QMessageBox.critical(
                self.main_window,
                "Lỗi",
                "Có lỗi xảy ra, vui lòng thử lại sau!"
            )

    def load_remembered_user(self):
        try:
            remember_users = self.remember_manager.load_users()
            if remember_users and len(remember_users) > 0:
                user = remember_users[0]
                if user and hasattr(user, "username"):
                    self.leUsername.setText(user.username if user.username else "")
                    self.lePassword.setText(user.password if user.password else "")
                    self.cbGNDN.setChecked(True)

                    remembered_role = self.normalize_role(user.role)
                    if remembered_role == "customer":
                        self.radKH.setChecked(True)
                    elif remembered_role == "staff":
                        self.radNV.setChecked(True)

            self.reposition_password_button()

        except Exception as e:
            print(f"Lỗi load remember: {e}")
            self.remember_manager.users = []
            self.remember_manager.save_users()

    def process_remember_password(self, state):
        if state != QtCore.Qt.CheckState.Checked.value:
            self.remember_manager.users = []
            self.remember_manager.save_users()

    def generate_otp(self):
        return str(random.randint(100000, 999999))

    def send_email_otp(self, receiver_email, otp):
        from modules.config import EMAIL, APP_PASSWORD
        sender_email = EMAIL
        app_password = APP_PASSWORD

        subject = "Mã OTP đặt lại mật khẩu"
        body = f"Mã OTP của bạn là: {otp}. Mã có hiệu lực trong 2 phút."

        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = receiver_email

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, app_password)
            server.sendmail(sender_email, receiver_email, msg.as_string())

    def process_forgot_password(self):
        username = self.leUsername.text().strip()

        if not username:
            QMessageBox.warning(self.main_window, "Thông báo", "Vui lòng nhập tên đăng nhập!")
            return

        user = self.find_user_by_username(username)

        if not user:
            QMessageBox.warning(self.main_window, "Thông báo", "Không tìm thấy tài khoản!")
            return

        selected_role = self.get_selected_role()
        actual_role = self.normalize_role(user.role)

        role_display = {
            "customer": "Khách hàng",
            "staff": "Nhân viên"
        }

        if not selected_role:
            QMessageBox.warning(
                self.main_window,
                "Thông báo",
                "Vui lòng chọn loại tài khoản trước khi quên mật khẩu!"
            )
            return

        if actual_role != selected_role:
            expected_role_text = role_display.get(actual_role, actual_role)
            selected_role_text = role_display.get(selected_role, selected_role)

            QMessageBox.warning(
                self.main_window,
                "Sai loại tài khoản",
                f"Tài khoản này thuộc loại '{expected_role_text}', "
                f"không phải '{selected_role_text}'.\n"
                f"Vui lòng chọn đúng loại tài khoản."
            )
            return

        email = user.email

        if not email:
            QMessageBox.warning(self.main_window, "Thông báo", "Tài khoản chưa có email!")
            return

        otp = self.generate_otp()
        expire_time = time.time() + 120

        try:
            self.send_email_otp(email, otp)
            QMessageBox.information(self.main_window, "Thông báo", f"OTP đã gửi tới: {email}")
        except Exception as e:
            print(f"Lỗi gửi mail: {e}")
            print("OTP DEMO:", otp)
            QMessageBox.warning(
                self.main_window,
                "Thông báo",
                f"Không thể gửi email.\nOTP demo: {otp}"
            )

        otp_dialog = OtpDialog(otp, expire_time, self.main_window)

        if otp_dialog.exec() == QDialog.DialogCode.Accepted:
            reset_dialog = ResetPasswordDialog(self.main_window)

            if reset_dialog.exec() == QDialog.DialogCode.Accepted:
                new_password = reset_dialog.get_new_password()
                user.password = new_password
                self.user_manager.save_users()

                QMessageBox.information(
                    self.main_window,
                    "Thành công",
                    "Đổi mật khẩu thành công!"
                )

    def reposition_password_button(self):
        if self.btnPasswordToggle and self.lePassword:
            self.position_password_button(self.lePassword, self.btnPasswordToggle)