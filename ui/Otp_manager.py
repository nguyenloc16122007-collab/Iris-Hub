import random
import time
import smtplib
from email.mime.text import MIMEText


class OTPManager:
    def __init__(self):
        self.current_otp = None
        self.expire_time = None
        self.target_username = None

    def generate_otp(self):
        self.current_otp = str(random.randint(100000, 999999))
        self.expire_time = time.time() + 120
        return self.current_otp

    def is_expired(self):
        if self.expire_time is None:
            return True
        return time.time() > self.expire_time

    def clear(self):
        self.current_otp = None
        self.expire_time = None
        self.target_username = None

    def send_email_otp(self, receiver_email, otp):
        from modules.config import EMAIL, APP_PASSWORD
        sender_email = EMAIL
        app_password = APP_PASSWORD

        subject = "Ma OTP dat lai mat khau"
        body = f"Ma OTP cua ban la: {otp}. Ma co hieu luc trong 2 phut."

        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = receiver_email

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(sender_email, app_password)
            server.sendmail(sender_email, receiver_email, msg.as_string())
