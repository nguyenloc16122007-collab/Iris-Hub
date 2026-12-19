import os
import sys
import sqlite3
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import QTimer
from ui.ChatBot import Ui_ChatDialogWidget
from modules.cosmeticschatbot import CosmeticsChatbot
from modules.recommendation_engine import RecommendationEngine


class ChatbotEx(QWidget, Ui_ChatDialogWidget):
    def __init__(self, parent=None, user_id=None, user_name=None, username=None, user_email=None):
        super().__init__(parent)

        self.user_id = user_id
        self.user_name = user_name
        self.username = username
        self.user_email = user_email
        self.is_collapsed = False
        self.current_mode = "menu"

        self.setupUi(self)
        self.setMinimumSize(360, 240)

        # SỬA: Dùng get_base_path() để hỗ trợ đóng gói exe
        base_dir = self.get_base_path()
        db_path = os.path.join(base_dir, "data", "database.db")

        current_user = self.load_current_user_from_db(db_path)

        self.rule_bot = CosmeticsChatbot(
            db_path,
            current_user=current_user
        )

        self.recommendation_engine = RecommendationEngine(
            db_path,
            current_user=current_user
        )

        self.setupSignalAndSlot()
        self.setupInitialUI()

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            # Chạy từ file .exe
            return os.path.dirname(sys.executable)
        # Chạy từ source code
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # =========================
    # USER LOAD
    # =========================
    def load_current_user_from_db(self, db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id, name, username, email
                FROM users
                WHERE id = ?
            """, (self.user_id,))

            row = cursor.fetchone()
            conn.close()

            if row:
                return {
                    "id": row[0],
                    "name": row[1],
                    "username": row[2],
                    "email": row[3]
                }

        except Exception as e:
            print("Load user error:", e)

        return {
            "id": self.user_id,
            "name": self.user_name,
            "username": self.username,
            "email": self.user_email
        }

    # =========================
    # Setup
    # =========================
    def setupSignalAndSlot(self):
        self.btnClose.clicked.connect(self.hide)
        self.btnToggle.clicked.connect(self.toggle_menu)

        self.btnSkin.clicked.connect(lambda: self.select_mode("skincare"))
        self.btnProduct.clicked.connect(lambda: self.select_mode("product"))
        self.btnPromo.clicked.connect(lambda: self.select_mode("promo"))
        self.btnCS.clicked.connect(lambda: self.select_mode("cs"))

        self.btnSend.clicked.connect(self.send_message)
        self.inputLine.returnPressed.connect(self.send_message)

    def setupInitialUI(self):
        self.inputLine.setDisabled(True)
        self.btnSend.setDisabled(True)
        self.post_bot(
            "Xin chào, mình là IRIS Assistant 🌸\n"
            "Bạn hãy chọn 1 chức năng bên dưới để mình hỗ trợ nhé."
        )

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(50, self.btnSkin.setFocus)

    # =========================
    # UI helpers
    # =========================
    def post_user(self, text):
        self.chatBox.append(f"<b>Bạn:</b> {text}")

    def post_bot(self, text):
        safe = str(text).replace("\n", "<br>")
        self.chatBox.append(f"<b>IRIS:</b> {safe}")

    def toggle_menu(self):
        self.is_collapsed = not self.is_collapsed

        if self.is_collapsed:
            self.menuWidget.hide()
            self.btnToggle.setText("🔼")
        else:
            self.menuWidget.show()
            self.btnToggle.setText("🔽")

    # =========================
    # Mode
    # =========================
    def select_mode(self, mode):
        self.current_mode = mode
        self.rule_bot.set_mode(mode)

        reply = self.rule_bot.get_mode_welcome(mode)

        self.menuWidget.show()
        self.btnToggle.setText("🔽")
        self.is_collapsed = False

        self.inputLine.setDisabled(False)
        self.btnSend.setDisabled(False)
        self.inputLine.setFocus()

        self.post_bot(reply)

    def handle_message(self, msg: str) -> str:
        text = msg.strip()

        if self.current_mode == "skincare":
            return self.recommendation_engine.skincare_query(text)

        if self.current_mode == "product":
            return self.recommendation_engine.product_query(text)

        if self.current_mode == "promo":
            return self.recommendation_engine.promo_query(text)

        if self.current_mode == "cs":
            return self.recommendation_engine.customer_support_reply(text)

        return self.rule_bot.get_response(text)

    def send_message(self):
        msg = self.inputLine.text().strip()
        if not msg:
            return

        self.post_user(msg)
        self.inputLine.clear()

        reply = self.handle_message(msg)
        self.post_bot(reply)