import json
from PyQt6.QtWidgets import (
    QDialog, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QMessageBox
)


class ResetPasswordWindowEx(QDialog):
    def __init__(self, users, users_file, target_user, parent=None):
        super().__init__(parent)
        self.users = users
        self.users_file = users_file
        self.target_user = target_user

        self.setWindowTitle("Đổi mật khẩu")
        self.setFixedSize(380, 220)

        self.lbl1 = QLabel("Nhập mật khẩu mới")
        self.leNewPassword = QLineEdit()
        self.leNewPassword.setEchoMode(QLineEdit.EchoMode.Password)

        self.lbl2 = QLabel("Nhập lại mật khẩu mới")
        self.leConfirmPassword = QLineEdit()
        self.leConfirmPassword.setEchoMode(QLineEdit.EchoMode.Password)

        self.btnSave = QPushButton("Lưu mật khẩu")

        layout = QVBoxLayout()
        layout.addWidget(self.lbl1)
        layout.addWidget(self.leNewPassword)
        layout.addWidget(self.lbl2)
        layout.addWidget(self.leConfirmPassword)
        layout.addWidget(self.btnSave)
        self.setLayout(layout)

        self.btnSave.clicked.connect(self.change_password)

    def change_password(self):
        new_password = self.leNewPassword.text().strip()
        confirm_password = self.leConfirmPassword.text().strip()

        if not new_password or not confirm_password:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập đầy đủ!")
            return

        if new_password != confirm_password:
            QMessageBox.warning(self, "Lỗi", "Mật khẩu nhập lại không khớp!")
            return

        self.target_user["password"] = new_password

        try:
            with open(self.users_file, "w", encoding="utf-8") as f:
                json.dump(self.users, f, ensure_ascii=False, indent=4)

            QMessageBox.information(self, "Thành công", "Đổi mật khẩu thành công!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không lưu được file JSON!\n{e}")