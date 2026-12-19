import os
import sys
from PyQt6.QtWidgets import QMessageBox, QMainWindow
from PyQt6 import QtGui, QtCore

from ui.RegisterWindow import Ui_MainWindow
from modules.users import Users
from modules.user import User


class RegisterWindowEx(QMainWindow, Ui_MainWindow):
    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def __init__(self):
        super().__init__()
        self.setupUi(self)

        # SỬA: Dùng get_base_path() để hỗ trợ đóng gói exe
        base_dir = self.get_base_path()

        # Khởi tạo Users manager
        self.user_manager = Users(os.path.join(base_dir, "data", "users.json"))
        self.users = self.user_manager.users

        # Kết nối sự kiện
        self.btnRegister.clicked.connect(self.process_register)
        self.lblLogin.setCursor(
            QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        )
        self.lblLogin.mousePressEvent = self.process_open_login

        # Mặc định chọn customer cho đỡ trống
        self.radCustomer.setChecked(True)

    def process_register(self):
        username = self.leUsername.text().strip()
        name = self.leName.text().strip()
        email = self.leEmail.text().strip()
        password = self.lePassword.text().strip()
        confirm = self.leXNMK.text().strip()

        if self.radCustomer.isChecked():
            role = "customer"
        elif self.radStaff.isChecked():
            role = "staff"
        else:
            role = ""

        if not username or not name or not email or not password or not confirm:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập đầy đủ thông tin")
            return

        if role == "":
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn vai trò")
            return

        if not self.user_manager.validate_email(email):
            QMessageBox.warning(self, "Lỗi", "Email phải có định dạng @gmail.com")
            return

        if password != confirm:
            QMessageBox.warning(self, "Lỗi", "Mật khẩu xác nhận không khớp")
            return

        self.users = self.user_manager.load_users()

        for user in self.users:
            if user.username == username:
                QMessageBox.warning(self, "Lỗi", "Tên đăng nhập đã tồn tại!")
                return
            if user.email == email:
                QMessageBox.warning(self, "Lỗi", "Email đã tồn tại!")
                return

        new_id = 1
        if self.users:
            new_id = max(user.id for user in self.users) + 1

        new_user = User(
            id=new_id,
            username=username,
            password=password,
            role=role,
            name=name,
            email=email
        )

        self.user_manager.add_user(new_user)

        QMessageBox.information(
            self,
            "Thành công",
            f"Đăng ký thành công!\nTài khoản {username} đã được lưu vào hệ thống."
        )

        self.leUsername.clear()
        self.leName.clear()
        self.leEmail.clear()
        self.lePassword.clear()
        self.leXNMK.clear()
        self.radCustomer.setChecked(True)

    def process_open_login(self, event):
        """Quay lại màn hình đăng nhập"""
        try:
            from ui.LoginWindowEx import LoginWindowEx
            from PyQt6.QtWidgets import QMainWindow

            # Tạo login window
            self.login_window = LoginWindowEx()
            main_window = QMainWindow()
            self.login_window.setupUi(main_window)
            self.login_window.showWindow()
            self.close()

        except Exception as e:
            QMessageBox.warning(self, "Lỗi", f"Không thể mở đăng nhập: {str(e)}")
            import traceback
            traceback.print_exc()