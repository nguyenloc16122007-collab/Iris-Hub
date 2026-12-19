from functools import partial
import os
import sys
from PyQt6.QtWidgets import *
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt

from ui.ShoppingWindow import Ui_Giohang
from modules.products import Products
from modules.cart_manager import CartManager
from modules.users import Users
from ui.DetailWindowEx import DetailWindowEx
from ui.ShoppingBagWindowEx import ShoppingBagWindowEx


class ShoppingWindowEx(QMainWindow, Ui_Giohang):
    def __init__(self):
        super().__init__()
        self.cart_manager = None
        self.products_manager = None
        self.current_user = None
        self.detailWindow = None
        self.cartWindow = None

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setupUi(self, MainWindow, current_user=None):
        super().setupUi(MainWindow)
        self.MainWindow = MainWindow
        self.current_user = current_user

        # SỬA: Dùng get_base_path() để hỗ trợ đóng gói exe
        base_dir = self.get_base_path()

        # Lấy user_id từ current_user
        user_id = None
        if current_user:
            if hasattr(current_user, 'id'):
                user_id = current_user.id
            elif isinstance(current_user, str):
                # Nếu current_user là string (tên), tìm user từ users.json
                user_manager = Users(os.path.join(base_dir, "data", "users.json"))
                # Tìm user theo username hoặc name
                for user in user_manager.users:
                    if user.name == current_user or user.username == current_user:
                        user_id = user.id
                        break

        # Khởi tạo managers với user_id
        self.cart_manager = CartManager(user_id=user_id)
        self.products_manager = Products(os.path.join(base_dir, "data", "products.json"))
        self.products = self.products_manager.products

        # Biến lưu cửa sổ con
        self.detailWindow = None
        self.cartWindow = None

        # Set window title
        self.MainWindow.setWindowTitle("IrisHub - Cửa hàng")

        # Xóa label hello nếu có
        if hasattr(self, 'lblHello'):
            self.lblHello.hide()

        # Tạo layout grid cho sản phẩm
        self.gridLayout = QGridLayout()
        self.gridLayout.setHorizontalSpacing(20)
        self.gridLayout.setVerticalSpacing(20)
        self.gridLayout.setContentsMargins(20, 20, 20, 20)

        # Thêm gridLayout vào verticalLayout
        self.verticalLayout.addLayout(self.gridLayout)

        # Load và hiển thị sản phẩm
        self.loadProducts()
        self.showProducts(self.products)

        # Kết nối sự kiện
        self.setupSignalAndSlot()
        self.txtSearch.setStyleSheet("color: #EC407A;")

    def showWindow(self):
        self.MainWindow.show()

    def setupSignalAndSlot(self):
        # Tìm kiếm
        self.txtSearch.textChanged.connect(self.process_search)

        # Nút quay lại - MỞ HOMEWINDOW
        if hasattr(self, 'btnBack'):
            self.btnBack.clicked.connect(self.process_go_back)
            print("✅ Đã kết nối nút Quay lại")

        # Nút giỏ hàng - MỞ SHOPPINGBAG
        if hasattr(self, 'btnBag'):
            self.btnBag.clicked.connect(self.process_open_cart)
            print("✅ Đã kết nối nút Giỏ hàng")

    def loadProducts(self):
        """Load sản phẩm từ file JSON"""
        self.products = self.products_manager.products

    def showProducts(self, products):
        """Hiển thị danh sách sản phẩm"""
        layout = self.gridLayout

        # Xóa các card cũ
        for i in reversed(range(layout.count())):
            widget = layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()

        row = 0
        col = 0
        max_cols = 4

        for product in products:
            card = self.createProductCard(product)
            layout.addWidget(card, row, col, Qt.AlignmentFlag.AlignCenter)

            col += 1
            if col >= max_cols:
                col = 0
                row += 1

    def createProductCard(self, product):
        """Tạo card sản phẩm"""
        card = QFrame()
        card.setFixedSize(240, 300)
        card.setCursor(Qt.CursorShape.PointingHandCursor)

        card.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 20px;
                border: 2px solid #ffd5e5;
            }
            QFrame:hover {
                border: 2px solid #ff8bb0;
                background-color: #fff9fc;
            }
        """)

        vbox = QVBoxLayout(card)
        vbox.setContentsMargins(12, 12, 12, 12)
        vbox.setSpacing(6)

        # Ảnh sản phẩm
        img_container = QFrame()
        img_container.setFixedHeight(130)
        img_container.setStyleSheet("""
            QFrame {
                background-color: #fce4ec;
                border-radius: 15px;
                border: none;
            }
        """)

        img_layout = QVBoxLayout(img_container)
        img_layout.setContentsMargins(5, 5, 5, 5)

        lblImage = QLabel()
        lblImage.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lblImage.setMinimumHeight(120)

        # SỬA: Dùng get_base_path() cho đường dẫn ảnh
        base_dir = self.get_base_path()
        image_path = os.path.join(base_dir, product.images)

        # Debug: In đường dẫn ảnh
        print(f"📷 [ShoppingWindow] Đang load ảnh: {image_path}")
        print(f"📁 File tồn tại: {os.path.exists(image_path)}")

        if os.path.exists(image_path):
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(
                    110, 110,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                lblImage.setPixmap(pixmap)
                print(f"✅ [ShoppingWindow] Load ảnh thành công: {product.name}")
            else:
                print(f"❌ [ShoppingWindow] Không thể đọc ảnh: {image_path}")
                lblImage.setText("🌸")
                lblImage.setStyleSheet("font-size: 40px; color: #b84b7a;")
        else:
            print(f"❌ [ShoppingWindow] Không tìm thấy file ảnh: {image_path}")
            lblImage.setText("🌸")
            lblImage.setStyleSheet("font-size: 40px; color: #b84b7a;")

        img_layout.addWidget(lblImage)
        vbox.addWidget(img_container)

        # Tên sản phẩm
        lblName = QLabel(product.name)
        lblName.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lblName.setWordWrap(True)
        lblName.setMaximumHeight(40)
        lblName.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #b84b7a;
            padding: 0px 3px;
        """)
        vbox.addWidget(lblName)

        # Thương hiệu
        lblBrand = QLabel(product.brand)
        lblBrand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lblBrand.setMaximumHeight(20)
        lblBrand.setStyleSheet("""
            font-size: 12px;
            color: #d47ca0;
            font-style: italic;
        """)
        vbox.addWidget(lblBrand)

        # Giá
        price_container = QFrame()
        price_container.setFixedHeight(30)
        price_container.setStyleSheet("""
            QFrame {
                background-color: #ffe4f0;
                border-radius: 10px;
            }
        """)

        price_layout = QHBoxLayout(price_container)
        price_layout.setContentsMargins(5, 2, 5, 2)

        lblPrice = QLabel(f"{product.price:,} VNĐ")
        lblPrice.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lblPrice.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #e63e6b;
        """)

        price_layout.addWidget(lblPrice)
        vbox.addWidget(price_container)

        # Nút thêm vào giỏ
        btnCart = QPushButton("🛒 Thêm vào giỏ")
        btnCart.setFixedHeight(35)
        btnCart.setCursor(Qt.CursorShape.PointingHandCursor)
        btnCart.setStyleSheet("""
            QPushButton {
                background-color: #ff8bb0;
                color: white;
                border: none;
                border-radius: 12px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ff6b8b;
            }
            QPushButton:pressed {
                background-color: #e6739f;
            }
        """)

        btnCart.clicked.connect(partial(self.process_add_to_cart, product))
        vbox.addWidget(btnCart)

        # Click vào card mở chi tiết
        def open_detail(event, p=product):
            if event.button() == Qt.MouseButton.LeftButton:
                self.process_open_detail(p)

        card.mousePressEvent = open_detail

        return card

    def process_open_detail(self, product):
        """Mở cửa sổ chi tiết sản phẩm"""
        self.detailWindow = QMainWindow()
        self.detailWindow.setWindowTitle("Chi tiết sản phẩm")

        self.uiDetail = DetailWindowEx()
        self.uiDetail.setupUi(
            self.detailWindow,
            product,
            self.MainWindow,
            self.cart_manager,
            self.current_user
        )

        # Kết nối signal đóng để refresh
        self.detailWindow.destroyed.connect(self.refresh_products)

        self.MainWindow.hide()
        self.detailWindow.show()

    def refresh_products(self):
        """Làm mới danh sách sản phẩm"""
        self.products_manager.products = self.products_manager.load_products()
        self.products = self.products_manager.products
        self.showProducts(self.products)
        print("✅ Đã làm mới danh sách sản phẩm")

    def process_search(self):
        """Tìm kiếm sản phẩm"""
        keyword = self.txtSearch.text().strip().lower()

        if not keyword:
            self.showProducts(self.products)
            return

        filtered = []
        for p in self.products:
            if (keyword in p.name.lower() or keyword in p.brand.lower()):
                filtered.append(p)

        self.showProducts(filtered)

    def process_add_to_cart(self, product):
        """Thêm sản phẩm vào giỏ hàng"""
        if product.quantity <= 0:
            QMessageBox.warning(
                self.MainWindow,
                "Thông báo",
                "Sản phẩm đã hết hàng!"
            )
            return

        success = self.cart_manager.add_product(product, 1)

        if success:
            msg = QMessageBox(self.MainWindow)
            msg.setWindowTitle("Thành công")
            msg.setText(f"✅ Đã thêm {product.name} vào giỏ hàng!")
            msg.setInformativeText(f"Số lượng trong giỏ: {self.cart_manager.get_product_quantity(product)}")
            msg.setStandardButtons(
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No
            )
            msg.button(QMessageBox.StandardButton.Yes).setText("Xem giỏ hàng")
            msg.button(QMessageBox.StandardButton.No).setText("Tiếp tục mua")

            reply = msg.exec()

            if reply == QMessageBox.StandardButton.Yes:
                self.process_open_cart()
        else:
            QMessageBox.warning(
                self.MainWindow,
                "Lỗi",
                "Không thể thêm sản phẩm vào giỏ hàng!"
            )

    def process_open_cart(self):
        """Mở cửa sổ giỏ hàng - ShoppingBagWindow"""
        from ui.ShoppingBagWindowEx import ShoppingBagWindowEx

        self.cartWindow = QMainWindow()
        self.cartWindow.setWindowTitle("Giỏ hàng - IrisHub")

        self.uiCart = ShoppingBagWindowEx()
        self.uiCart.setupUi(
            self.cartWindow,
            self.cart_manager,
            self.products_manager,
            self.current_user
        )

        self.MainWindow.close()
        self.cartWindow.show()

    def process_go_back(self):
        """Quay lại HomeWindow"""
        from ui.HomeWindowEx import HomeWindowEx

        # Xác định role và user_name
        role = "customer"
        user_name = self.current_user
        user_id = None

        if hasattr(self.current_user, 'role'):
            role = self.current_user.role
        if hasattr(self.current_user, 'id'):
            user_id = self.current_user.id
        if hasattr(self.current_user, 'name'):
            user_name = self.current_user.name

        # Mở HomeWindow
        self.home_window = HomeWindowEx(
            role=role,
            user_id=user_id,
            user_name=user_name,
            cart_manager=self.cart_manager,
            products_manager=self.products_manager
        )
        self.home_window.show()
        self.MainWindow.close()