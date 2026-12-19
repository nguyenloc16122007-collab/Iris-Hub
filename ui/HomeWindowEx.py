from functools import partial
import os
import json
import traceback
from datetime import datetime
from PyQt6.QtWidgets import QMainWindow, QMessageBox, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QFrame, QLineEdit, \
    QGridLayout, QWidget, QApplication, QSizePolicy
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt

from modules.cart_manager import CartManager
from modules.products import Products
from ui.HomeWindow import Ui_MainWindow
from ui.ShoppingWindowEx import ShoppingWindowEx
from ui.ShoppingBagWindowEx import ShoppingBagWindowEx
from ui.CustomersListWindowsEx import CustomersListWindowsEx
from ui.InventoryWindowEx import InventoryWindowEx
from ui.DashboardWindowEx import DashboardWindowEx
from ui.ChatbotEx import ChatbotEx
from ui.DetailWindowEx import DetailWindowEx


class HomeWindowEx(QMainWindow, Ui_MainWindow):
    def __init__(self, role="customer", user_id=None, user_name="",
                 cart_manager=None, products_manager=None):
        super().__init__()

        try:
            print("🏠 [1] HomeWindowEx __init__ bắt đầu")

            self.role = role
            self.user_id = user_id
            self.user_name = user_name
            self.current_user = None

            # ✅ SỬA DÒNG 22 - Dùng get_base_path()
            from modules.users import Users
            base_dir = self.get_base_path()
            users = Users(os.path.join(base_dir, "data", "users.json"))
            for user in users.users:
                if user.id == self.user_id:
                    self.current_user = user
                    break

            print(f"🏠 [2] role={role}, user_id={user_id}, user_name={user_name}")

            # Khởi tạo managers
            if cart_manager:
                self.cart_manager = cart_manager
            else:
                self.cart_manager = CartManager(user_id=user_id)
            print("🏠 [3] cart_manager OK")

            # ✅ SỬA DÒNG 78 - Dùng get_base_path()
            base_dir = self.get_base_path()
            self.products_manager = products_manager if products_manager else Products(
                os.path.join(base_dir, "data", "products.json"))
            self.products = self.products_manager.products
            print("🏠 [4] products_manager OK")

            # Biến lưu cửa sổ con
            self.shopping_window = None
            self.shopping_ui = None
            self.shopping_bag_window = None
            self.shopping_bag_ui = None
            self.customer_list_window = None
            self.customer_list_ui = None
            self.inventory_window = None
            self.inventory_ui = None
            self.dashboard_window = None
            self.dashboard_ui = None
            self.detail_window = None
            self.detail_ui = None
            self.chatbot_widget = None
            print("🏠 [5] biến cửa sổ con OK")

            # Danh sách các ô sản phẩm tự tạo
            self.product_frames = []
            self.frame_layout = None

            # Đường dẫn file đánh giá - SỬA DÙNG get_base_path()
            base_dir = self.get_base_path()
            self.reviews_file = os.path.join(base_dir, "data", "reviews.json")
            print("🏠 [6] reviews_file =", self.reviews_file)

            # Setup UI
            self.setupUi(self)
            print("🏠 [7] setupUi(self) OK")
            self.create_my_orders_button()
            print("🏠 [7.1] create_my_orders_button OK")

            # Ẩn các ô sản phẩm mặc định
            self.hide_default_products()
            print("🏠 [8] hide_default_products OK")

            # Tạo 3 ô sản phẩm mới
            self.create_product_cards()
            print("🏠 [9] create_product_cards OK")

            # Load 3 sản phẩm đầu tiên
            self.load_three_products()
            print("🏠 [10] load_three_products OK")

            # Load đánh giá
            self.load_reviews()
            print("🏠 [11] load_reviews OK")

            # Thiết lập chatbot
            self.setup_chatbot()
            print("🏠 [12] setup_chatbot OK")

            # Hiển thị thông tin user
            self.show_user_info()
            print("🏠 [13] show_user_info OK")

            # PHÂN QUYỀN
            self.setup_role_based_buttons()
            print("🏠 [14] setup_role_based_buttons OK")

            # Kết nối sự kiện
            self.setupSignalAndSlot()
            print("🏠 [15] setupSignalAndSlot OK")

            self.setWindowTitle("IRIS HUB - Trang chủ")
            print("🏠 [16] HomeWindowEx hoàn tất")

        except Exception as e:
            print("❌ LỖI TRONG HomeWindowEx.__init__")
            traceback.print_exc()
            raise

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        import sys
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def hide_default_products(self):
        """Ẩn các ô sản phẩm mặc định"""
        if hasattr(self, "product1"):
            self.product1.hide()
        if hasattr(self, "product2"):
            self.product2.hide()
        if hasattr(self, "product3"):
            self.product3.hide()
        if hasattr(self, "product4"):
            self.product4.show()

    def create_product_cards(self):
        """Tạo 3 ô sản phẩm mới"""
        if not hasattr(self, "gridProducts"):
            raise AttributeError("UI không có widget 'gridProducts'")

        if not hasattr(self, "product4"):
            raise AttributeError("UI không có widget 'product4'")

        items_to_remove = []
        for i in range(self.gridProducts.count()):
            item = self.gridProducts.itemAt(i)
            if item and item.widget() and item.widget() != self.product4:
                items_to_remove.append(item.widget())

        for widget in items_to_remove:
            widget.deleteLater()

        self.product_frames.clear()

        for i in range(3):
            frame = self.create_product_frame()
            self.gridProducts.addWidget(frame, 0, i, Qt.AlignmentFlag.AlignCenter)
            self.product_frames.append(frame)

        for i in range(self.gridProducts.count()):
            item = self.gridProducts.itemAt(i)
            if item and item.widget() == self.product4:
                self.gridProducts.removeWidget(self.product4)
                break

        self.gridProducts.addWidget(self.product4, 0, 3, Qt.AlignmentFlag.AlignCenter)

    def create_product_frame(self):
        """Tạo frame cho 1 sản phẩm"""
        frame = QFrame()
        frame.setMinimumSize(180, 220)
        frame.setMaximumSize(200, 280)
        frame.setStyleSheet("""
            QFrame {
                background-color: #fdeaf4;
                border-radius: 20px;
                border: 1px solid #ffd5e5;
            }
            QFrame:hover {
                background-color: #fad4e8;
                border: 2px solid #ff8bb0;
            }
        """)
        frame.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(frame)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 12, 12, 12)

        img_label = QLabel()
        img_label.setMinimumSize(120, 120)
        img_label.setMaximumSize(120, 120)
        img_label.setStyleSheet("background-color: #fbc1d9; border-radius: 15px;")
        img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_label.setScaledContents(True)

        name_label = QLabel("Tên sản phẩm")
        name_label.setMaximumHeight(50)
        name_label.setStyleSheet("color: #c83e8a; font-size: 13px; font-weight: bold;")
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)

        price_label = QLabel("0 VNĐ")
        price_label.setStyleSheet("color: #c83e8a; font-size: 14px; font-weight: bold;")
        price_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(name_label)
        layout.addWidget(img_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(price_label)

        frame.img_label = img_label
        frame.name_label = name_label
        frame.price_label = price_label
        frame.product = None

        return frame

    def show_user_info(self):
        """Hiển thị tên người dùng"""
        if hasattr(self, "lblHello"):
            display_name = self.user_name if self.user_name else "Khách"
            self.lblHello.setText(f"Xin chào, {display_name}!")

    def setup_role_based_buttons(self):
        """Ẩn/hiện các nút dựa vào role"""
        print(f"🔐 Phân quyền: role = {self.role}")

        if self.role == "customer":
            if hasattr(self, "btnDashboard"):
                self.btnDashboard.hide()
            if hasattr(self, "btnChiTiet"):
                self.btnChiTiet.hide()
            if hasattr(self, "btnKho"):
                self.btnKho.hide()
            if hasattr(self, "btnGioHang"):
                self.btnGioHang.show()
            if hasattr(self, "btnXemTatCa"):
                self.btnXemTatCa.show()
            print("✅ Khách hàng: ẩn nút staff, hiện giỏ hàng")
        else:
            if hasattr(self, "btnGioHang"):
                self.btnGioHang.hide()
            if hasattr(self, "btnXemTatCa"):
                self.btnXemTatCa.hide()
            if hasattr(self, "btnDashboard"):
                self.btnDashboard.show()
            if hasattr(self, "btnChiTiet"):
                self.btnChiTiet.show()
            if hasattr(self, "btnKho"):
                self.btnKho.show()
            print("✅ Nhân viên: ẩn giỏ hàng, hiện nút staff")

    def load_three_products(self):
        """Load 3 sản phẩm đầu tiên"""
        try:
            products = self.products_manager.products[:3] if self.products_manager.products else []
            # SỬA: Dùng get_base_path()
            base_dir = self.get_base_path()

            for i, frame in enumerate(self.product_frames):
                if i < len(products):
                    product = products[i]
                    frame.name_label.setText(product.name)
                    frame.price_label.setText(f"{product.price:,.0f} VNĐ")
                    frame.product = product

                    if self.role == "staff":
                        frame.mousePressEvent = None
                        frame.setCursor(Qt.CursorShape.ArrowCursor)
                    else:
                        frame.mousePressEvent = lambda event, p=product: self.open_product_detail(event, p)

                    # XỬ LÝ ẢNH - SỬ DỤNG get_base_path() VÀ in ra debug
                    if hasattr(product, 'images') and product.images:
                        image_path = os.path.join(base_dir, product.images)
                        print(f"📷 Đang load ảnh: {image_path}")
                        if os.path.exists(image_path):
                            pixmap = QPixmap(image_path)
                            if not pixmap.isNull():
                                scaled = pixmap.scaled(
                                    120, 120,
                                    Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation
                                )
                                frame.img_label.setPixmap(scaled)
                                frame.img_label.setText("")
                                print(f"✅ Load ảnh thành công: {product.name}")
                            else:
                                print(f"❌ Không thể đọc ảnh: {image_path}")
                                frame.img_label.setText("🌸")
                        else:
                            print(f"❌ Không tìm thấy file ảnh: {image_path}")
                            frame.img_label.setText("🌸")
                    else:
                        frame.img_label.setText("🌸")

                    frame.show()
                else:
                    frame.hide()

        except Exception as e:
            print(f"❌ Lỗi load sản phẩm: {e}")
            traceback.print_exc()
            raise

    def open_product_detail(self, event, product):
        """Mở chi tiết sản phẩm"""
        if self.role == "staff":
            QMessageBox.warning(self, "Thông báo", "🔒 Nhân viên không được xem chi tiết sản phẩm.")
            return

        if event.button() == Qt.MouseButton.LeftButton:
            self.detail_window = QMainWindow()
            self.detail_window.setWindowTitle("Chi tiết sản phẩm")

            self.detail_ui = DetailWindowEx()
            self.detail_ui.setupUi(
                self.detail_window,
                product,
                self,
                self.cart_manager,
                self.user_name
            )

            # Ẩn HomeWindow hiện tại
            self.hide()

            # Khi đóng cửa sổ chi tiết thì hiện lại HomeWindow
            self.detail_window.destroyed.connect(self.show)

            self.detail_window.show()

    def load_reviews(self):
        """Load đánh giá"""
        try:
            if os.path.exists(self.reviews_file):
                with open(self.reviews_file, "r", encoding="utf-8") as f:
                    reviews = json.load(f)
                    if reviews:
                        self.clear_reviews()
                        for review in reviews:
                            self.add_review_to_ui(review)
        except Exception as e:
            print(f"❌ Lỗi load đánh giá: {e}")
            traceback.print_exc()

    def clear_reviews(self):
        """Xóa đánh giá cũ"""
        if not hasattr(self, 'reviewsLayout'):
            return
        for i in range(self.reviewsLayout.count() - 1, 1, -1):
            item = self.reviewsLayout.itemAt(i)
            if item and item.widget():
                item.widget().deleteLater()

    def add_review_to_ui(self, review_data):
        """Thêm đánh giá"""
        if not hasattr(self, 'reviewsLayout'):
            return

        review_frame = QFrame()
        review_frame.setStyleSheet("""
            QFrame {
                background-color: #fff9fc;
                border-radius: 12px;
                border: 1px solid #ffd5e5;
                margin: 5px 0px;
                padding: 8px;
            }
        """)

        frame_layout = QVBoxLayout(review_frame)
        frame_layout.setSpacing(5)

        user_layout = QHBoxLayout()
        avatar = QLabel()
        avatar.setMinimumSize(25, 25)
        avatar.setMaximumSize(25, 25)
        avatar.setStyleSheet("background-color: #EC407A; border-radius: 12px;")

        username = QLabel(review_data.get("user", "Người dùng"))
        username.setStyleSheet("font-weight: bold; color: #5a3e66; font-size: 13px;")

        time_label = QLabel(review_data.get("time", ""))
        time_label.setStyleSheet("color: #a0a0a0; font-size: 11px;")
        time_label.setAlignment(Qt.AlignmentFlag.AlignRight)

        user_layout.addWidget(avatar)
        user_layout.addWidget(username)
        user_layout.addWidget(time_label)

        review_content = QLabel(f'"{review_data.get("review", "")}"')
        review_content.setStyleSheet("""
            color: #7a6b85;
            font-size: 13px;
            background-color: #fff0f7;
            border-radius: 8px;
            padding: 8px;
        """)
        review_content.setWordWrap(True)

        frame_layout.addLayout(user_layout)
        frame_layout.addWidget(review_content)

        insert_pos = self.reviewsLayout.count() - 1
        self.reviewsLayout.insertWidget(insert_pos, review_frame)

    def save_review(self, user_name, review_text):
        """Lưu đánh giá"""
        try:
            reviews = []
            if os.path.exists(self.reviews_file):
                with open(self.reviews_file, "r", encoding="utf-8") as f:
                    reviews = json.load(f)

            new_review = {
                "user": user_name,
                "review": review_text,
                "time": datetime.now().strftime("%d/%m/%Y %H:%M")
            }
            reviews.append(new_review)

            with open(self.reviews_file, "w", encoding="utf-8") as f:
                json.dump(reviews, f, indent=4, ensure_ascii=False)

            self.add_review_to_ui(new_review)
            return True
        except Exception as e:
            print(f"❌ Lỗi lưu đánh giá: {e}")
            traceback.print_exc()
            return False

    def process_send_review(self):
        """Gửi đánh giá"""
        review_text = self.leNhapReview.text().strip()
        if not review_text:
            QMessageBox.warning(self, "Thông báo", "Vui lòng nhập đánh giá!")
            return

        if self.save_review(self.user_name, review_text):
            self.leNhapReview.clear()
            QMessageBox.information(self, "Thành công", "Cảm ơn bạn đã đánh giá!")

    def setup_chatbot(self):
        if not hasattr(self, "frame"):
            return

        self.frame_layout = QVBoxLayout(self.frame)
        self.frame_layout.setContentsMargins(10, 10, 10, 10)
        self.frame_layout.setSpacing(0)

        self.chatbot_launcher = QPushButton("🌸 Chat với IRIS Assistant", self.frame)
        self.chatbot_launcher.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chatbot_launcher.setMinimumHeight(90)
        self.chatbot_launcher.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )
        self.chatbot_launcher.setStyleSheet("""
            QPushButton {
                background-color: #fff0f7;
                color: #c83e8a;
                border: 2px dashed #f3b6d3;
                border-radius: 20px;
                font-size: 16px;
                font-weight: 700;
                padding: 16px;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #ffe3f1;
                border: 2px solid #EC407A;
            }
        """)
        self.chatbot_launcher.clicked.connect(self.show_chatbot)

        self.chatbot_widget = ChatbotEx(
            parent=self.frame,
            user_id=self.user_id,
            user_name=self.user_name
        )
        self.chatbot_widget.hide()
        self.chatbot_widget.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        if hasattr(self.chatbot_widget, "btnClose"):
            try:
                self.chatbot_widget.btnClose.clicked.disconnect()
            except Exception:
                pass
            self.chatbot_widget.btnClose.clicked.connect(self.hide_chatbot)

        self.frame_layout.addWidget(self.chatbot_launcher)
        self.frame_layout.addWidget(self.chatbot_widget)
        self.show_launcher()

    def show_launcher(self):
        if self.chatbot_launcher:
            self.chatbot_launcher.show()
        if self.chatbot_widget:
            self.chatbot_widget.hide()

    def show_chatbot(self):
        if self.chatbot_launcher:
            self.chatbot_launcher.hide()
        if self.chatbot_widget:
            self.chatbot_widget.show()
            self.chatbot_widget.raise_()

    def hide_chatbot(self):
        if self.chatbot_widget:
            self.chatbot_widget.hide()
        if self.chatbot_launcher:
            self.chatbot_launcher.show()
            self.chatbot_launcher.raise_()

    def setupSignalAndSlot(self):
        """Kết nối sự kiện"""
        if hasattr(self, "btnXemTatCa"):
            self.btnXemTatCa.clicked.connect(self.open_shopping_window)
            print("✅ Đã kết nối nút Xem tất cả")

        if hasattr(self, "btnXemChiTiet"):
            self.btnXemChiTiet.clicked.connect(self.show_promo_detail)

        if hasattr(self, "btnGui"):
            self.btnGui.clicked.connect(self.process_send_review)

        if hasattr(self, "leNhapReview"):
            self.leNhapReview.returnPressed.connect(self.process_send_review)

        if hasattr(self, "btnClose"):
            self.btnClose.clicked.connect(self.process_close_app)

        if hasattr(self, "btnTrangChu"):
            self.btnTrangChu.clicked.connect(self.open_home)

        if hasattr(self, "btnGioHang"):
            self.btnGioHang.clicked.connect(self.open_shopping_bag)
            print("✅ Đã kết nối nút Giỏ hàng")

        if hasattr(self, "btnDashboard"):
            self.btnDashboard.clicked.connect(self.open_dashboard)
            print("✅ Đã kết nối nút Dashboard")

        if hasattr(self, "btnChiTiet"):
            self.btnChiTiet.clicked.connect(self.open_customer_list)
            print("✅ Đã kết nối nút Chi tiết đơn hàng")

        if hasattr(self, "btnKho"):
            self.btnKho.clicked.connect(self.open_inventory)
            print("✅ Đã kết nối nút Kho mỹ phẩm")

    def show_promo_detail(self):
        """Hiển thị khuyến mãi"""
        QMessageBox.information(self, "Khuyến mãi", "🎉 Giảm 10% cho đơn hàng đầu tiên!")

    def open_home(self):
        """Trang chủ"""
        print("🏠 Đang ở trang chủ")

    def open_shopping_window(self):
        """Mở cửa sổ mua sắm"""
        if self.role == "staff":
            QMessageBox.warning(self, "Thông báo", "🔒 Nhân viên không được xem sản phẩm.")
            return

        try:
            self.shopping_window = QMainWindow()
            self.shopping_window.setWindowTitle("IrisHub - Cửa hàng")

            self.shopping_ui = ShoppingWindowEx()
            self.shopping_ui.setupUi(
                self.shopping_window,
                current_user=getattr(self, "current_user", None) or self.user_name
            )

            self.hide()
            self.shopping_window.show()
            self.shopping_window.destroyed.connect(self.show)
            print("✅ Đã mở ShoppingWindow")

        except Exception as e:
            print(f"❌ Lỗi mở cửa hàng: {e}")
            traceback.print_exc()
            QMessageBox.critical(self, "Lỗi", f"Không thể mở cửa hàng: {str(e)}")

    def open_dashboard(self):
        if self.role == "customer":
            QMessageBox.warning(self, "Thông báo", "🔒 Tính năng dành cho quản trị viên.")
            return

        try:
            from ui.DashboardWindowEx import DashboardWindowEx

            self.dashboard_window = DashboardWindowEx(
                previous_window=None,
                role=self.role,
                current_user=self.user_name
            )

            self.close()
            self.dashboard_window.show()

            print("✅ Đã mở Dashboard")

        except Exception as e:
            import traceback
            print(f"❌ Lỗi mở Dashboard: {e}")
            traceback.print_exc()
            QMessageBox.critical(self, "Lỗi", f"Không thể mở Dashboard: {str(e)}")

    def open_shopping_bag(self):
        """Mở giỏ hàng"""
        if self.role == "staff":
            QMessageBox.warning(self, "Thông báo", "🔒 Nhân viên không được mua sắm.")
            return

        try:
            self.shopping_bag_window = QMainWindow()
            self.shopping_bag_window.setWindowTitle("IrisHub - Giỏ hàng")

            self.shopping_bag_ui = ShoppingBagWindowEx()
            self.shopping_bag_ui.setupUi(
                self.shopping_bag_window,
                cart_manager=self.cart_manager,
                products_manager=self.products_manager,
                current_user=getattr(self, "current_user", None) or self.user_name
            )

            self.hide()
            self.shopping_bag_window.show()
            self.shopping_bag_window.destroyed.connect(self.show)
            print("✅ Đã mở ShoppingBagWindow")

        except Exception as e:
            print(f"❌ Lỗi mở giỏ hàng: {e}")
            traceback.print_exc()
            QMessageBox.critical(self, "Lỗi", f"Không thể mở giỏ hàng: {str(e)}")

    def open_customer_list(self):
        """Mở danh sách đơn hàng"""
        if self.role == "customer":
            QMessageBox.warning(self, "Thông báo", "🔒 Tính năng dành cho quản trị viên.")
            return

        try:
            self.customer_list_window = QMainWindow()
            self.customer_list_window.setWindowTitle("IrisHub - Danh sách đơn hàng")

            self.customer_list_ui = CustomersListWindowsEx()
            self.customer_list_ui.setupUi(
                self.customer_list_window,
                current_user=self.user_name,
                role=self.role
            )

            self.hide()
            self.customer_list_window.show()
            self.customer_list_window.destroyed.connect(self.show)
            print("✅ Đã mở CustomersListWindow")

        except Exception as e:
            print(f"❌ Lỗi mở danh sách đơn hàng: {e}")
            traceback.print_exc()
            QMessageBox.critical(self, "Lỗi", f"Không thể mở danh sách đơn hàng: {str(e)}")

    def open_inventory(self):
        """Mở kho hàng"""
        if self.role == "customer":
            QMessageBox.warning(self, "Thông báo", "🔒 Tính năng dành cho quản trị viên.")
            return

        try:
            from ui.InventoryWindowEx import InventoryWindowEx

            self.inventory_window = QMainWindow()
            self.inventory_window.setWindowTitle("IrisHub - Kho hàng")

            self.inventory_ui = InventoryWindowEx()
            self.inventory_ui.setupUi(
                self.inventory_window,
                previous_window=None,
                role=self.role,
                user_name=self.user_name,
                user_id=self.user_id
            )

            self.close()
            self.inventory_window.show()

            print("✅ Đã mở InventoryWindow")

        except Exception as e:
            print(f"❌ Lỗi mở kho hàng: {e}")
            traceback.print_exc()
            QMessageBox.critical(self, "Lỗi", f"Không thể mở kho hàng: {str(e)}")

    def process_close_app(self):
        """Thoát ứng dụng"""
        reply = QMessageBox.question(
            self,
            "Xác nhận thoát",
            "Bạn có chắc chắn muốn thoát?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            QApplication.quit()

    def process_open_my_orders(self):
        try:
            from PyQt6.QtWidgets import QInputDialog, QMessageBox, QMainWindow, QApplication
            from modules.orders import OrderManager
            from modules.users import Users
            from ui.OrderWindowEx import OrderWindowEx

            order_manager = OrderManager(
                order_file="data/orders.json",
                product_file="data/products.json",
                user_file="data/users.json"
            )

            users = Users("data/users.json")
            current_user = None
            for user in users.users:
                if user.id == self.user_id:
                    current_user = user
                    break

            if not current_user:
                QMessageBox.warning(self, "Lỗi", "Không tìm thấy thông tin tài khoản hiện tại.")
                return

            user_email = current_user.email
            orders = order_manager.get_orders_by_customer_email(user_email)

            if not orders:
                QMessageBox.information(self, "Thông báo", "Tài khoản này chưa có đơn hàng nào.")
                return

            if len(orders) == 1:
                selected_order = orders[0]
                self.show_order_preview(selected_order, current_user)
                return

            items = [
                f"{o.order_id} | {o.date} | {o.status} | {o.total_price:,.0f} VNĐ"
                for o in orders
            ]

            selected_text, ok = QInputDialog.getItem(
                self,
                "Đơn của tôi",
                "Chọn đơn hàng muốn xem:",
                items,
                0,
                False
            )

            if not ok or not selected_text:
                return

            selected_id = selected_text.split("|")[0].strip()
            selected_order = None

            for o in orders:
                if o.order_id == selected_id:
                    selected_order = o
                    break

            if not selected_order:
                QMessageBox.warning(self, "Lỗi", "Không tìm thấy đơn hàng đã chọn.")
                return

            self.show_order_preview(selected_order, current_user)

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Lỗi", f"Không thể mở đơn hàng: {str(e)}")

    def create_my_orders_button(self):
        from PyQt6.QtWidgets import QPushButton
        from PyQt6.QtGui import QFont
        from PyQt6.QtCore import Qt
        if self.role == "staff":
            return

        self.btnMyOrders = QPushButton("Đơn của tôi", self.frame_sidebar)
        self.btnMyOrders.setObjectName("btnMyOrders")
        self.btnMyOrders.setMinimumSize(200, 0)

        # Lấy font từ nút Trang chủ để đồng bộ
        if hasattr(self, "btnTrangChu"):
            self.btnMyOrders.setFont(self.btnTrangChu.font())

        self.btnMyOrders.setStyleSheet("""
            QPushButton {
                color: pink;
                text-align: center;  
                padding: 10px;
                border: none;
                background-color: transparent;
            }
            QPushButton:hover {
                background-color: rgba(255,255,255,0.2);
            }
        """)

        if hasattr(self, "sidebarLayout"):
            # Thêm nút vào giữa sidebar, căn giữa
            self.sidebarLayout.insertWidget(2, self.btnMyOrders, 0, Qt.AlignmentFlag.AlignHCenter)

        self.btnMyOrders.clicked.connect(self.process_open_my_orders)

    def copy_order_code(self, order_id):
        QApplication.clipboard().setText(str(order_id))
        QMessageBox.information(self, "Đã copy", f"Đã copy mã đơn: {order_id}")

    def show_order_preview(self, selected_order, current_user):
        from PyQt6.QtWidgets import QMessageBox, QMainWindow
        from ui.OrderWindowEx import OrderWindowEx
        msg = QMessageBox(self)
        msg.setWindowTitle("Thông tin đơn hàng")
        msg.setIcon(QMessageBox.Icon.Information)

        tracking_code = getattr(selected_order, "tracking_code", None)
        tracking_text = tracking_code if tracking_code else selected_order.order_id

        msg.setText(
            f"Mã đơn: {selected_order.order_id}\n"
            f"Mã vận đơn: {tracking_text}\n"
            f"Ngày đặt: {selected_order.date}\n"
            f"Trạng thái: {selected_order.status}\n"
            f"Tổng tiền: {selected_order.total_price:,.0f} VNĐ\n"
            f"Người nhận: {selected_order.customer_name}\n"
            f"SĐT: {selected_order.customer_phone}\n"
            f"Email: {selected_order.customer_email}\n"
            f"Địa chỉ: {selected_order.customer_address}"
        )

        btn_copy = msg.addButton("Copy mã đơn", QMessageBox.ButtonRole.ActionRole)
        btn_edit = msg.addButton("Chỉnh sửa đơn", QMessageBox.ButtonRole.AcceptRole)
        btn_close = msg.addButton("Đóng", QMessageBox.ButtonRole.RejectRole)

        msg.exec()

        clicked = msg.clickedButton()

        if clicked == btn_copy:
            self.copy_order_code(selected_order.order_id)
            self.show_order_preview(selected_order, current_user)
            return

        if clicked == btn_edit:
            self.order_window = QMainWindow()
            self.order_ui = OrderWindowEx()
            self.order_ui.setupUi(
                self.order_window,
                current_user=current_user,
                cart_manager=self.cart_manager,
                products_manager=self.products_manager,
                order=selected_order,
                mode="edit",
                home_window=self
            )
            self.order_ui.showWindow()