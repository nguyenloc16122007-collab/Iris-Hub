import sqlite3
import os
import json
import random

from modules.mail_service import MailService
from modules.config import EMAIL, APP_PASSWORD


class RecommendationEngine:
    def __init__(self, db_path: str = None, current_user=None):
        if db_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(base_dir, "data", "database.db")

        self.db_path = db_path
        self.current_user = current_user or {}

        self.support_state = {
            "intent": None,
            "issue_type": None,
            "order_candidate": None,
            "awaiting_order_confirm": False
        }

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.data_dir = os.path.join(base_dir, "data")

        self.mail_service = MailService(EMAIL, APP_PASSWORD)

    # ==========================
    # DB
    # ==========================
    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def safe_fetchall(self, cursor, sql, params=()):
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        except Exception as e:
            print("RecommendationEngine SQL error:", e)
            return []

    # ==========================
    # JSON / SUPPORT HELPERS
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
            print(f"Lỗi đọc {filename}:", e)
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

    def is_affirmative(self, text: str) -> bool:
        text = text.lower().strip()
        yes_words = [
            "đúng", "dung", "đúng rồi", "đúng ạ", "đúng nha",
            "phải", "phai", "ok", "oke", "oki", "vâng", "vang",
            "ừ", "uh", "yes", "y"
        ]
        return any(word in text for word in yes_words)

    def is_negative(self, text: str) -> bool:
        text = text.lower().strip()
        no_words = [
            "không", "khong", "không phải", "ko", "k", "sai", "no"
        ]
        return any(word in text for word in no_words)

    def detect_return_issue(self, text: str):
        text = text.lower().strip()

        product_fault_keywords = [
            "lỗi", "loi", "hỏng", "hong", "vỡ", "vo", "đổ vỡ",
            "móp", "móp méo", "méo", "bể", "rị rỉ", "rò rỉ",
            "hết hạn", "het han", "biến chất", "mùi lạ", "hư",
            "hàng lỗi", "sản phẩm lỗi", "đổ bể"
        ]

        wrong_item_keywords = [
            "giao nhầm", "nhầm hàng", "sai hàng", "sai sản phẩm",
            "gửi nhầm", "không đúng hàng", "không đúng mẫu"
        ]

        late_keywords = [
            "giao chậm", "chậm", "trễ", "tre", "lâu quá",
            "chưa nhận được", "giao lâu", "ship lâu"
        ]

        if any(k in text for k in product_fault_keywords):
            return "product_fault"

        if any(k in text for k in wrong_item_keywords):
            return "wrong_item"

        if any(k in text for k in late_keywords):
            return "late_delivery"

        return None

    def find_user_order_candidate(self):
        if not self.current_user:
            return None

        conn = self.get_connection()
        cursor = conn.cursor()

        user_id = self.current_user.get("id")
        user_name = self.current_user.get("name")
        user_email = self.current_user.get("email")

        cursor.execute("""
            SELECT order_id, customer_id, customer_name, customer_phone,
                   customer_email, customer_address, total_price, date, status, note
            FROM orders
            WHERE customer_id = ?
               OR customer_name = ?
               OR customer_email = ?
            ORDER BY rowid DESC
            LIMIT 1
        """, (user_id, user_name, user_email))

        row = cursor.fetchone()

        if not row:
            conn.close()
            return None

        order_data = {
            "order_id": row[0],
            "customer_id": row[1],
            "customer_name": row[2],
            "customer_phone": row[3],
            "customer_email": row[4],
            "customer_address": row[5],
            "total_price": row[6],
            "date": row[7],
            "status": row[8],
            "note": row[9]
        }

        cursor.execute("""
            SELECT product_id, quantity
            FROM order_items
            WHERE order_id = ?
        """, (row[0],))

        items = cursor.fetchall()
        conn.close()

        order_data["list_items"] = [
            {"product_id": pid, "quantity": qty}
            for pid, qty in items
        ]

        return order_data

    def format_order_ref(self, order_data):
        if not order_data:
            return "#không rõ"

        order_code = (
            order_data.get("order_id")
            or order_data.get("order_code")
            or order_data.get("code")
            or "không rõ"
        )
        return f"#{order_code}"

    def get_order_item_summary(self, order_data):
        if not order_data:
            return "không rõ sản phẩm"

        order_id = order_data.get("order_id")
        if not order_id:
            return "không rõ sản phẩm"

        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT p.name, oi.quantity
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = ?
            """, (order_id,))

            rows = cursor.fetchall()
            conn.close()

            if rows:
                return ", ".join([f"{name} x{qty}" for name, qty in rows])

        except Exception as e:
            print("get_order_item_summary error:", e)

        # fallback từ list_items có sẵn trong order_data
        list_items = order_data.get("list_items", [])
        if not list_items:
            return "không rõ sản phẩm"

        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            result = []
            for item in list_items:
                pid = item.get("product_id")
                qty = item.get("quantity", 1)

                cursor.execute("SELECT name FROM products WHERE id = ?", (pid,))
                row = cursor.fetchone()

                if row:
                    result.append(f"{row[0]} x{qty}")
                else:
                    result.append(f"Mã SP {pid} x{qty}")

            conn.close()

            if result:
                return ", ".join(result)

        except Exception as e:
            print("fallback item summary error:", e)

        return "không rõ sản phẩm"

    def send_staff_email(self, subject: str, body: str):
        staff = self.get_random_staff()
        if not staff:
            return None, False

        staff_email = staff.get("email")
        ok = self.mail_service.send_mail(staff_email, subject, body)
        return staff_email, ok
    def send_staff_email(self, subject: str, body: str):
        staff = self.get_random_staff()
        if not staff:
            return None, False

        staff_email = staff.get("email")

        try:
            if self.mail_service is None:
                from modules.mail_service import MailService
                from modules.config import EMAIL, APP_PASSWORD
                self.mail_service = MailService(EMAIL, APP_PASSWORD)

            ok = self.mail_service.send_mail(staff_email, subject, body)
            return staff_email, ok

        except Exception as e:
            print("Mail error:", e)
            return staff_email, False

    def build_staff_contact_reply(self, issue_label: str):
        order = self.support_state.get("order_candidate") or {}

        user_name = (
            self.current_user.get("name")
            or order.get("customer_name")
            or "Khách hàng"
        )
        username = (
            self.current_user.get("username")
            or order.get("customer_username")
            or order.get("username")
            or order.get("customer_name")
            or "không rõ username"
        )
        user_email = (
            self.current_user.get("email")
            or order.get("customer_email")
            or "không có email"
        )

        order_ref = self.format_order_ref(order)
        item_summary = self.get_order_item_summary(order)

        subject = f"IRIS HUB - Hỗ trợ {issue_label} {order_ref}"
        body = (
            f"YÊU CẦU HỖ TRỢ KHÁCH HÀNG\n\n"
            f"Khách hàng: {user_name}\n"
            f"Username: {username}\n"
            f"Email khách: {user_email}\n\n"
            f"Mã đơn hàng: {order_ref}\n"
            f"Sản phẩm: {item_summary}\n\n"
            f"Nội dung yêu cầu:\n"
            f"{issue_label}\n\n"
            f"Hệ thống IRIS tự động ghi nhận yêu cầu này.\n"
            f"Vui lòng liên hệ khách hàng sớm để hỗ trợ."
        )

        staff_email, ok = self.send_staff_email(subject, body)

        if ok:
            return (
                f"💌 IRIS đã gửi yêu cầu hỗ trợ tới nhân viên qua email {staff_email}.\n\n"
                f"Bạn vui lòng chụp:\n"
                f"- hóa đơn / mã đơn hàng\n"
                f"- hình ảnh minh chứng tình trạng sản phẩm\n\n"
                f"và gửi bổ sung vào email đó để bên mình kiểm tra nhanh hơn.\n"
                f"IRIS rất xin lỗi vì sự cố này và sẽ cố gắng hỗ trợ bạn sớm nhất 💗"
            )

        return (
            "IRIS đã ghi nhận yêu cầu của bạn, nhưng hiện chưa gửi mail tự động thành công.\n"
            "Bạn vui lòng liên hệ staff để được hỗ trợ tiếp nhé."
        )

    def build_meet_staff_reply(self):
        user_name = self.get_current_user_display()

        subject = "IRIS HUB - Khách cần gặp nhân viên"
        body = (
            f"Khách hàng {user_name} đang yêu cầu được nhân viên hỗ trợ trực tiếp.\n"
            f"Vui lòng chủ động liên hệ lại sớm."
        )

        staff_email, ok = self.send_staff_email(subject, body)

        if ok:
            return (
                f"👩‍💼 IRIS đã gửi yêu cầu gặp nhân viên cho {user_name} tới email {staff_email}.\n"
                f"Bên mình sẽ phản hồi sớm nhất có thể. Cảm ơn bạn nhé 🌸"
            )

        return "IRIS đã ghi nhận yêu cầu gặp nhân viên, nhưng hiện chưa gửi mail tự động thành công."

    # ==========================
    # NLP HELPERS
    # ==========================
    def detect_skin_and_problem(self, msg: str):
        text = msg.lower().strip()

        skin_keywords = {
            "Da dầu": ["da dầu", "dầu", "nhiều dầu", "đổ dầu"],
            "Da khô": ["da khô", "khô", "khô ráp", "bong tróc"],
            "Da hỗn hợp": ["da hỗn hợp", "hỗn hợp"],
            "Da nhạy cảm": ["nhạy cảm", "da nhạy cảm"]
        }

        problem_keywords = {
            "Mụn": ["mụn", "nổi mụn", "mụn ẩn", "mụn viêm"],
            "Thâm": ["thâm", "vết thâm", "sẹo thâm"],
            "Thiếu ẩm": ["thiếu ẩm", "cấp ẩm", "mất nước", "dưỡng ẩm"],
            "Phục hồi": ["phục hồi", "hư tổn", "da yếu"],
            "Làm dịu": ["kích ứng", "đỏ rát", "làm dịu"],
            "Chống nắng": ["chống nắng", "nắng"],
            "Lão hóa": ["lão hóa", "nếp nhăn"]
        }

        skin_type = None
        problem = None

        for skin, keywords in skin_keywords.items():
            if any(kw in text for kw in keywords):
                skin_type = skin
                break

        for problem_name, keywords in problem_keywords.items():
            if any(kw in text for kw in keywords):
                problem = problem_name
                break

        return skin_type, problem

    # ==========================
    # 1. TƯ VẤN DA
    # ==========================
    def skincare_query(self, msg: str) -> str:
        skin_type, problem = self.detect_skin_and_problem(msg)

        if not skin_type and not problem:
            return (
                "Mình chưa hiểu rõ tình trạng da của bạn 🌸\n"
                "Bạn thử mô tả như:\n"
                "- da dầu mụn\n"
                "- da khô thiếu ẩm\n"
                "- da nhạy cảm kích ứng\n"
            )

        conn = self.get_connection()
        cursor = conn.cursor()

        # ===== QUERY SKINCARE =====
        sql = """
            SELECT name, brand, price, skin_type, target_problem, category
            FROM products
            WHERE 1=1
        """
        params = []

        if skin_type:
            sql += " AND lower(skin_type) LIKE ?"
            params.append(f"%{self.normalize_text(skin_type)}%")

        if problem:
            sql += " AND lower(target_problem) LIKE ?"
            params.append(f"%{problem.lower()}%")

        sql += " ORDER BY price ASC"

        rows = self.safe_fetchall(cursor, sql, tuple(params))

        # ===== fallback nếu ko có =====
        if not rows:
            cursor.execute("""
                SELECT name, brand, price, skin_type, target_problem, category
                FROM products
                ORDER BY RANDOM()
                LIMIT 6
            """)
            rows = cursor.fetchall()

        conn.close()

        if not rows:
            return "Hiện tại IRIS chưa tìm được sản phẩm phù hợp 😢"

        # ===== TÁCH SKINCARE + MAKEUP =====
        skincare_items = []
        makeup_items = []

        for row in rows:
            if "makeup" in str(row[5]).lower():
                makeup_items.append(row)
            else:
                skincare_items.append(row)

        result = "🌸 IRIS gợi ý routine cho bạn:\n\n"

        # =====================
        # SKINCARE
        # =====================
        if skincare_items:
            result += "✨ Skincare phù hợp:\n"
            for i, row in enumerate(skincare_items[:3], start=1):
                name, brand, price, skin, problem_text, _ = row

                result += (
                    f"{i}. {name} - {brand}\n"
                    f"💰 {int(price):,}đ\n"
                    f"👉 Phù hợp: {skin}\n"
                    f"🎯 Công dụng: {problem_text}\n"
                    f"🌿 Gợi ý: giúp da cải thiện rõ rệt nếu dùng đều đặn\n\n"
                )

        # =====================
        # MAKEUP
        # =====================
        if makeup_items:
            result += "💄 Makeup đi kèm (recommend thêm cho bạn):\n"
            for i, row in enumerate(makeup_items[:3], start=1):
                name, brand, price, skin, problem_text, _ = row

                result += (
                    f"{i}. {name} - {brand}\n"
                    f"💰 {int(price):,}đ\n"
                    f"👉 Hợp da: {skin}\n"
                    f"✨ Hiệu ứng: {problem_text}\n"
                    f"💋 Finish đẹp, dễ dùng hằng ngày\n\n"
                )

        # =====================
        # BONUS QUẢNG CÁO NHẸ
        # =====================
        result += "💡 Tip nhỏ từ IRIS:\n"
        result += "Kết hợp skincare + makeup đúng loại da sẽ giúp lớp nền đẹp hơn và giữ lâu hơn đó nha ✨"

        return result

    # ==========================
    # 2. TÌM SẢN PHẨM
    # ==========================
    def product_query(self, msg: str) -> str:
        text = msg.lower().strip()

        conn = self.get_connection()
        cursor = conn.cursor()

        product_types = {
            "serum": ["serum", "tinh chất"],
            "toner": ["toner", "nước hoa hồng"],
            "kem chống nắng": ["chống nắng", "sunscreen", "spf"],
            "kem dưỡng": ["kem", "cream", "dưỡng"],
            "sữa rửa mặt": ["sữa rửa mặt", "cleanser", "rửa mặt"],
        }

        for ptype, keywords in product_types.items():
            if any(k in text for k in keywords):
                cursor.execute("""
                    SELECT name, brand, price, quantity
                    FROM products
                    WHERE lower(name) LIKE ?
                       OR lower(category) LIKE ?
                """, (f"%{ptype}%", f"%{ptype}%"))

                rows = cursor.fetchall()
                conn.close()

                if not rows:
                    return f"Hiện chưa có {ptype} trong hệ thống."

                result = f"🌸 Các sản phẩm {ptype} nổi bật:\n"
                for i, row in enumerate(rows[:6], start=1):
                    name, brand, price, quantity = row
                    result += f"{i}. {name} - {brand} - {int(price):,}đ - còn {quantity}\n"
                return result
        # =====================
        # MAKEUP QUERY (NEW)
        # =====================
        makeup_keywords = [
            "makeup", "trang điểm", "son", "cushion", "kem nền",
            "foundation", "phấn", "mascara", "kẻ mắt", "eyeliner"
        ]

        if any(k in text for k in makeup_keywords):
            cursor.execute("""
                SELECT name, brand, price, quantity, skin_type
                FROM products
                WHERE lower(category) LIKE '%makeup%'
            """)

            rows = cursor.fetchall()
            conn.close()

            if not rows:
                return "Hiện chưa có sản phẩm makeup trong hệ thống."

            result = "💄 Makeup nổi bật cho bạn:\n\n"

            for i, row in enumerate(rows[:6], start=1):
                name, brand, price, quantity, skin = row

                result += (
                    f"{i}. {name} - {brand}\n"
                    f"💰 {int(price):,}đ - còn {quantity}\n"
                    f"👉 Hợp da: {skin}\n"
                    f"✨ Finish đẹp, dễ dùng hằng ngày\n\n"
                )

            result += "💋 Tip: chọn makeup phù hợp loại da sẽ giúp lớp nền mịn và lâu trôi hơn đó nha 😉"

            return result

        problem_keywords = {
            "mụn": ["mụn", "mụn ẩn", "mụn viêm"],
            "thâm": ["thâm", "sẹo thâm"],
            "dưỡng ẩm": ["khô", "thiếu ẩm", "dưỡng ẩm", "mất nước"],
            "phục hồi": ["phục hồi", "da yếu"],
            "làm dịu": ["kích ứng", "đỏ", "nhạy cảm"],
            "chống nắng": ["nắng", "chống nắng"]
        }

        for problem, keywords in problem_keywords.items():
            if any(k in text for k in keywords):
                cursor.execute("""
                    SELECT name, brand, price, quantity
                    FROM products
                    WHERE lower(target_problem) LIKE ?
                """, (f"%{problem}%",))

                rows = cursor.fetchall()
                conn.close()

                if not rows:
                    return f"Hiện chưa có sản phẩm chuyên cho vấn đề {problem}."

                result = f"🌿 Sản phẩm hỗ trợ {problem}:\n"
                for i, row in enumerate(rows[:6], start=1):
                    name, brand, price, quantity = row
                    result += f"{i}. {name} - {brand} - {int(price):,}đ - còn {quantity}\n"
                return result

        sql = """
            SELECT name, brand, price, quantity
            FROM products
            WHERE lower(name) LIKE ?
               OR lower(brand) LIKE ?
        """

        keyword = f"%{text}%"
        cursor.execute(sql, (keyword, keyword))
        rows = cursor.fetchall()

        if rows:
            result = "🔎 Kết quả tìm sản phẩm:\n"
            for i, row in enumerate(rows[:6], start=1):
                name, brand, price, quantity = row
                result += f"{i}. {name} - {brand} - {int(price):,}đ - còn {quantity}\n"

            if len(rows) > 6:
                result += f"... và còn {len(rows) - 6} sản phẩm khác."

            conn.close()
            return result

        cursor.execute("""
            SELECT name, brand, price
            FROM products
            ORDER BY RANDOM()
            LIMIT 5
        """)

        suggestions = cursor.fetchall()
        conn.close()

        result = (
            "Mình chưa tìm thấy đúng sản phẩm bạn cần.\n"
            "Nhưng IRIS gợi ý một vài sản phẩm đang được yêu thích:\n\n"
        )

        for i, row in enumerate(suggestions, start=1):
            name, brand, price = row
            result += f"{i}. {name} - {brand} - {int(price):,}đ\n"

        result += "\nBạn có thể thử tìm theo:\n"
        result += "- serum\n"
        result += "- toner\n"
        result += "- kem chống nắng\n"
        result += "- mụn / thâm / dưỡng ẩm\n"

        return result

    # ==========================
    # 3. KHUYẾN MÃI
    # ==========================
    def promo_query(self, msg: str) -> str:
        text = msg.lower().strip()

        conn = self.get_connection()
        cursor = conn.cursor()

        if "skincare" in text:
            rows = self.safe_fetchall(cursor, """
                SELECT name, brand, price
                FROM products
                WHERE lower(category) LIKE '%skincare%'
                ORDER BY price ASC
                LIMIT 5
            """)
            conn.close()

            if not rows:
                return "Hiện chưa có sản phẩm skincare để gợi ý."

            result = "🎁 Gợi ý ưu đãi skincare:\n"
            for i, row in enumerate(rows, start=1):
                name, brand, price = row
                sale_price = int(price * 0.9)
                result += f"{i}. {name} - {brand} - {int(price):,}đ → {sale_price:,}đ\n"
            return result

        if "makeup" in text:
            rows = self.safe_fetchall(cursor, """
                SELECT name, brand, price
                FROM products
                WHERE lower(category) LIKE '%makeup%'
                ORDER BY price ASC
                LIMIT 5
            """)
            conn.close()

            if not rows:
                return "Hiện chưa có sản phẩm makeup để gợi ý."

            result = "🎁 Gợi ý ưu đãi makeup:\n"
            for i, row in enumerate(rows, start=1):
                name, brand, price = row
                sale_price = int(price * 0.85)
                result += f"{i}. {name} - {brand} - {int(price):,}đ → {sale_price:,}đ\n"
            return result

        if "dưới 300" in text or "duoi 300" in text or "300k" in text:
            rows = self.safe_fetchall(cursor, """
                SELECT name, brand, price
                FROM products
                WHERE price <= 300000
                ORDER BY price ASC
                LIMIT 5
            """)
            conn.close()

            if not rows:
                return "Hiện chưa có sản phẩm trong mức giá này."

            result = "🎁 Sản phẩm nổi bật dưới 300k:\n"
            for i, row in enumerate(rows, start=1):
                name, brand, price = row
                result += f"{i}. {name} - {brand} - {int(price):,}đ\n"
            return result

        if "trên 500" in text or "tren 500" in text or "500k" in text:
            rows = self.safe_fetchall(cursor, """
                SELECT name, brand, price
                FROM products
                WHERE price >= 500000
                ORDER BY price DESC
                LIMIT 5
            """)
            conn.close()

            if not rows:
                return "Hiện chưa có sản phẩm trong mức giá này."

            result = "🎁 Sản phẩm cao cấp trên 500k:\n"
            for i, row in enumerate(rows, start=1):
                name, brand, price = row
                result += f"{i}. {name} - {brand} - {int(price):,}đ\n"
            return result

        conn.close()
        return (
            "Bạn có thể hỏi theo kiểu:\n"
            "- skincare\n"
            "- makeup\n"
            "- dưới 300k\n"
            "- trên 500k"
        )

    # ==========================
    # SUPPORT STATE HELPERS
    # ==========================
    def reset_support_state(self):
        self.support_state = {
            "intent": None,
            "issue_type": None,
            "order_candidate": None,
            "awaiting_order_confirm": False,
            "awaiting_order_id": False
        }

    def is_order_id(self, text: str):
        text = (text or "").strip().upper()
        return text.startswith("ORD")

    def find_order_by_id(self, order_id: str):
        order_id = (order_id or "").strip().upper()
        if not order_id:
            return None

        # ưu tiên DB
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT order_id, customer_id, customer_name, customer_phone,
                       customer_email, customer_address, total_price, date, status, note
                FROM orders
                WHERE upper(order_id) = ?
                LIMIT 1
            """, (order_id,))
            row = cursor.fetchone()

            if row:
                order_data = {
                    "order_id": row[0],
                    "customer_id": row[1],
                    "customer_name": row[2],
                    "customer_phone": row[3],
                    "customer_email": row[4],
                    "customer_address": row[5],
                    "total_price": row[6],
                    "date": row[7],
                    "status": row[8],
                    "note": row[9]
                }

                cursor.execute("""
                    SELECT product_id, quantity
                    FROM order_items
                    WHERE order_id = ?
                """, (row[0],))
                items = cursor.fetchall()
                conn.close()

                order_data["list_items"] = [
                    {"product_id": pid, "quantity": qty}
                    for pid, qty in items
                ]
                return order_data

            conn.close()
        except Exception as e:
            print("DB lookup error:", e)

        # fallback JSON
        orders = self.load_json_file("orders.json")
        for order in orders:
            current_id = str(order.get("order_id", "")).strip().upper()
            if current_id == order_id:
                return order

        return None

    # ==========================
    # 4. CSKH
    # ==========================
    def customer_support_reply(self, msg: str) -> str:
        text = msg.lower().strip()

        # ===== reset / hủy luồng =====
        if text in ["thoát", "hủy", "huy", "reset", "bắt đầu lại", "bat dau lai"]:
            self.reset_support_state()
            return "Ok, IRIS đã làm mới phiên hỗ trợ. Bạn cần mình giúp gì tiếp nha?"

        # ===== user nhập mã đơn ở bất kỳ thời điểm nào =====
        if self.is_order_id(msg):
            order_id = msg.strip().upper()
            order_data = self.find_order_by_id(order_id)

            if not order_data:
                return "❌ IRIS chưa tìm thấy mã đơn này. Bạn kiểm tra lại giúp mình nhé."

            self.support_state["order_candidate"] = order_data
            self.support_state["awaiting_order_id"] = False
            self.support_state["awaiting_order_confirm"] = True

            item_summary = self.get_order_item_summary(order_data)

            # nếu chưa có issue_type thì hỏi vấn đề trước
            if not self.support_state.get("issue_type"):
                return (
                    f"IRIS đã tìm thấy đơn {order_id} 🌸\n"
                    f"Sản phẩm trong đơn: {item_summary}\n\n"
                    f"Bạn đang gặp vấn đề gì với đơn này?\n"
                    f"- lỗi sản phẩm\n"
                    f"- giao nhầm hàng\n"
                    f"- giao chậm"
                )

            return (
                f"IRIS đã tìm thấy đơn {order_id} 🌸\n"
                f"Sản phẩm trong đơn: {item_summary}\n\n"
                f"Đây có đúng là đơn bạn đang cần hỗ trợ không ạ?\n"
                f"Bạn trả lời: đúng / không"
            )

        # ===== đang chờ xác nhận đơn =====
        if self.support_state.get("awaiting_order_confirm"):
            order_data = self.support_state.get("order_candidate")

            if self.is_affirmative(text):
                issue_type = self.support_state.get("issue_type")
                self.support_state["awaiting_order_confirm"] = False

                if issue_type == "product_fault":
                    reply = self.build_staff_contact_reply("sản phẩm lỗi / hư hỏng")
                    self.reset_support_state()
                    return reply

                if issue_type == "wrong_item":
                    reply = (
                            "💌 Cảm ơn bạn đã xác nhận.\n\n"
                            + self.build_staff_contact_reply("giao nhầm hàng")
                            + "\n\nSau khi kiểm tra nếu đúng là shop giao nhầm, IRIS sẽ hỗ trợ đổi trả phù hợp cho bạn."
                    )
                    self.reset_support_state()
                    return reply

                if issue_type == "late_delivery":
                    self.reset_support_state()
                    return (
                        "🚚 IRIS đã ghi nhận đơn bạn đang bị giao chậm.\n"
                        "Bên mình sẽ kiểm tra thêm với bộ phận vận chuyển và hỗ trợ bạn sớm nhé 💗"
                    )

                self.reset_support_state()
                return "IRIS đã ghi nhận thông tin của bạn rồi nhé."

            if self.is_negative(text):
                self.support_state["order_candidate"] = None
                self.support_state["awaiting_order_confirm"] = False
                self.support_state["awaiting_order_id"] = True
                return "Ok, bạn vui lòng gửi lại mã đơn đúng để IRIS kiểm tra tiếp nha."

            if not order_data:
                self.reset_support_state()
                return "IRIS bị mất thông tin đơn tạm thời. Bạn gửi lại mã đơn giúp mình nhé."

            return "Bạn chỉ cần trả lời ngắn gọn: đúng / không để mình xử lý tiếp nha."

        # ===== FAQ =====
        if "faq" in text:
            return (
                "📌 FAQ phổ biến:\n"
                "1. Shop có giao hàng không? → Có.\n"
                "2. Có đổi trả không? → Có, nếu sản phẩm lỗi hoặc giao nhầm.\n"
                "3. Có tư vấn da không? → Có, ngay tại chatbot này.\n"
                "4. Muốn gặp nhân viên? → Bạn chỉ cần nhắn: gặp nhân viên."
            )

        # ===== gặp nhân viên =====
        if "nhân viên" in text or "gặp người" in text or "gap nguoi" in text or "gặp staff" in text:
            self.reset_support_state()
            return self.build_meet_staff_reply()

        # ===== mở luồng khiếu nại =====
        if "khiếu nại" in text or "complain" in text:
            self.support_state["intent"] = "complaint"
            self.support_state["issue_type"] = None
            self.support_state["order_candidate"] = None
            self.support_state["awaiting_order_confirm"] = False
            self.support_state["awaiting_order_id"] = False

            return (
                "IRIS sẵn sàng hỗ trợ khiếu nại cho bạn.\n"
                "Bạn vui lòng chọn hoặc mô tả rõ hơn:\n"
                "- lỗi sản phẩm\n"
                "- giao nhầm hàng\n"
                "- giao chậm"
            )

        # ===== mở luồng đổi trả =====
        if "đổi trả" in text or "doi tra" in text:
            self.support_state["intent"] = "return"
            self.support_state["issue_type"] = None
            self.support_state["order_candidate"] = None
            self.support_state["awaiting_order_confirm"] = False
            self.support_state["awaiting_order_id"] = False

            return (
                "🔄 Chính sách đổi trả của IRIS:\n"
                "- hỗ trợ nếu sản phẩm lỗi / hư hỏng\n"
                "- hỗ trợ nếu shop giao nhầm hàng\n"
                "- nên liên hệ sớm sau khi nhận đơn\n"
                "- giữ lại hóa đơn hoặc mã đơn hàng\n\n"
                "Bạn có thể nói tiếp như:\n"
                "- hàng lỗi\n"
                "- hết hạn\n"
                "- vận chuyển móp méo\n"
                "- giao nhầm hàng"
            )

        # ===== nhận diện vấn đề =====
        issue_type = self.detect_return_issue(text)

        if issue_type == "product_fault":
            self.support_state["intent"] = "return"
            self.support_state["issue_type"] = "product_fault"
            self.support_state["order_candidate"] = None
            self.support_state["awaiting_order_confirm"] = False

            auto_order = self.find_user_order_candidate()
            if auto_order:
                self.support_state["order_candidate"] = auto_order
                self.support_state["awaiting_order_confirm"] = True
                item_summary = self.get_order_item_summary(auto_order)

                return (
                    f"IRIS rất tiếc vì sản phẩm của bạn gặp vấn đề 💔\n"
                    f"Mình thấy đơn gần nhất của bạn là {self.format_order_ref(auto_order)} - {item_summary}.\n"
                    f"Đây có đúng là đơn cần hỗ trợ không ạ?\n"
                    f"Bạn trả lời: đúng / không"
                )

            self.support_state["awaiting_order_id"] = True
            return (
                "IRIS rất tiếc vì sản phẩm của bạn gặp vấn đề 💔\n"
                "Bạn vui lòng gửi mã đơn hàng để mình kiểm tra nhanh hơn nhé."
            )

        if issue_type == "wrong_item":
            self.support_state["intent"] = "complaint"
            self.support_state["issue_type"] = "wrong_item"
            self.support_state["order_candidate"] = None
            self.support_state["awaiting_order_confirm"] = False

            auto_order = self.find_user_order_candidate()
            if auto_order:
                self.support_state["order_candidate"] = auto_order
                self.support_state["awaiting_order_confirm"] = True
                item_summary = self.get_order_item_summary(auto_order)

                return (
                    f"IRIS xin lỗi vì sự bất tiện này 💔\n"
                    f"Mình thấy đơn gần nhất của bạn là {self.format_order_ref(auto_order)} - {item_summary}.\n"
                    f"Đây có phải đơn bị giao nhầm không ạ?\n"
                    f"Bạn trả lời: đúng / không"
                )

            self.support_state["awaiting_order_id"] = True
            return "Bạn vui lòng gửi mã đơn hàng để IRIS kiểm tra trường hợp giao nhầm nhé."

        if issue_type == "late_delivery":
            self.support_state["intent"] = "complaint"
            self.support_state["issue_type"] = "late_delivery"
            self.support_state["order_candidate"] = None
            self.support_state["awaiting_order_confirm"] = False

            auto_order = self.find_user_order_candidate()
            if auto_order:
                self.support_state["order_candidate"] = auto_order
                self.support_state["awaiting_order_confirm"] = True
                item_summary = self.get_order_item_summary(auto_order)

                return (
                    f"IRIS rất xin lỗi vì đơn hàng đến chậm 💗\n"
                    f"Mình thấy đơn gần nhất của bạn là {self.format_order_ref(auto_order)} - {item_summary}.\n"
                    f"Đây có đúng là đơn bạn đang muốn kiểm tra không ạ?\n"
                    f"Bạn trả lời: đúng / không"
                )

            self.support_state["awaiting_order_id"] = True
            return "Bạn vui lòng gửi mã đơn hàng để IRIS kiểm tra tình trạng giao hàng nhé."

        return (
            "IRIS chưa hiểu rõ yêu cầu của bạn.\n"
            "Bạn có thể thử nói theo cách như:\n"
            "- tôi muốn khiếu nại\n"
            "- sản phẩm bị lỗi\n"
            "- tôi muốn đổi trả\n"
            "- gặp nhân viên"
        )



    # ==========================
    # ADD THÊM
    # ==========================
    def normalize_text(self, text: str):
        return text.lower().replace("đ", "d")



