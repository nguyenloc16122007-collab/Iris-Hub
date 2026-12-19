import sqlite3
import os
import json
import random


class CosmeticsChatbot:
    def __init__(self, db_path: str, current_user=None):
        self.db_path = db_path
        self.mode = "menu"
        self.current_user = current_user or {}

        self.support_state = {
            "intent": None,
            "issue_type": None,
            "order_candidate": None,
            "awaiting_order_confirm": False
        }

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.data_dir = os.path.join(base_dir, "data")

    # ==========================
    # MODE
    # ==========================
    def set_mode(self, mode: str):
        self.mode = mode

    def get_mode_welcome(self, mode: str) -> str:
        if mode == "skincare":
            return (
                "🧴 Ok! Bạn cho mình biết tình trạng da nhé.\n"
                "Ví dụ:\n"
                "- da dầu mụn\n"
                "- da khô thiếu ẩm\n"
                "- da hỗn hợp thâm"
            )

        elif mode == "product":
            return (
                "🔎 Ok! Bạn có thể tìm sản phẩm theo:\n"
                "- tên sản phẩm\n"
                "- brand / hãng\n"
                "- loại: serum, toner, kem, kem chống nắng...\n"
                "- vấn đề da: mụn, thâm, thiếu ẩm..."
            )

        elif mode == "promo":
            return (
                "🎁 Ok! Bạn có thể hỏi như:\n"
                "- skincare\n"
                "- makeup\n"
                "- dưới 300k\n"
                "- trên 500k"
            )

        elif mode == "cs":
            return (
                "🛎️ Ok! Bạn muốn hỗ trợ gì?\n"
                "- faq\n"
                "- khiếu nại\n"
                "- đổi trả\n"
                "- gặp nhân viên"
            )

        return "Bạn chọn 1 mục ở menu trước nha 🙂"

    # ==========================
    # MAIN ROUTER
    # ==========================
    def get_response(self, msg: str) -> str:
        if self.mode == "cs":
            return self.customer_support_reply(msg)

        return "Mình đang sẵn sàng hỗ trợ bạn 🌸"

    # ==========================
    # DB
    # ==========================
    def get_connection(self):
        return sqlite3.connect(self.db_path)

    # ==========================
    # JSON HELPERS
    # ==========================
    def load_json_file(self, filename: str):
        path = os.path.join(self.data_dir, filename)

        if not os.path.exists(path):
            return []

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception as e:
            print(f"Lỗi đọc {filename}: {e}")
            return []

    def get_random_staff(self):
        users = self.load_json_file("users.json")
        staffs = [u for u in users if str(u.get("role", "")).lower() == "staff"]

        if not staffs:
            return None

        return random.choice(staffs)

    def get_current_user_display(self):
        return (
            self.current_user.get("name")
            or self.current_user.get("username")
            or "Khách hàng"
        )

