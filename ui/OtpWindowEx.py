from PyQt6.QtWidgets import (
    QDialog, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QMessageBox
)


class OtpWindowEx(QDialog):
    def __init__(self, otp_manager, success_callback=None, parent=None):
        super().__init__(parent)
        self.otp_manager = otp_manager
        self.success_callback = success_callback
        self.failed_attempts = 0
        self.setWindowTitle("Xác thực OTP")
        self.setFixedSize(350, 180)

        self.lblTitle = QLabel("Nhập mã OTP đã gửi tới email")
        self.leOtp = QLineEdit()
        self.leOtp.setPlaceholderText("Nhập OTP")
        self.btnVerify = QPushButton("Xác nhận")

        layout = QVBoxLayout()
        layout.addWidget(self.lblTitle)
        layout.addWidget(self.leOtp)
        layout.addWidget(self.btnVerify)
        self.setLayout(layout)

        self.btnVerify.clicked.connect(self.verify_otp)

    def verify_otp(self):
        otp_input = self.leOtp.text().strip()

        if self.otp_manager.is_expired():
            QMessageBox.warning(self, "Lỗi", "OTP đã hết hạn!")
            self.otp_manager.clear()
            self.reject()
            return

        if otp_input == self.otp_manager.current_otp:
            QMessageBox.information(self, "Thành công", "OTP đúng!")
            self.accept()
            if self.success_callback:
                self.success_callback()
        else:
            self.failed_attempts += 1
            remain = 3 - self.failed_attempts

            if remain <= 0:
                QMessageBox.critical(self, "Thất bại", "Bạn đã nhập sai OTP quá 3 lần!")
                self.otp_manager.clear()
                self.reject()
            else:
                QMessageBox.warning(self, "Sai OTP", f"OTP không đúng! Còn {remain} lần thử.")