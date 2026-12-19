from functools import partial
import os
import sys
from PyQt6.QtWidgets import QMainWindow, QMessageBox, QPushButton
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt

from ui.DetailWindow import Ui_MainWindow
from ui.OrderWindowEx import OrderWindowEx
from modules.products import Products


class DetailWindowEx(QMainWindow, Ui_MainWindow):
    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setupUi(self, MainWindow, product, parent_window, cart_manager, current_user=None):
        super().setupUi(MainWindow)
        self.MainWindow = MainWindow
        self.product = product
        self.parent_window = parent_window
        self.cart_manager = cart_manager
        self.current_user = current_user

        # SỬA: Dùng get_base_path() để hỗ trợ đóng gói exe
        base_dir = self.get_base_path()
        self.products_manager = Products(os.path.join(base_dir, "data", "products.json"))

        self.showProductDetails()
        self.checkAndDisableButtons()
        self.setupSignalAndSlot()
        self.lblQuantity.setStyleSheet("color: #EC407A;")

    def showWindow(self):
        self.MainWindow.show()

    def setupSignalAndSlot(self):
        self.btnBack.clicked.connect(self.process_go_back)
        self.btnAdd.clicked.connect(self.process_add_to_cart)
        self.btnBuy.clicked.connect(self.process_buy_now)

    def checkAndDisableButtons(self):
        if self.product.quantity <= 0:
            self.btnAdd.setEnabled(False)
            self.btnBuy.setEnabled(False)

            self.btnAdd.setStyleSheet("""
                QPushButton{
                    background-color: #cccccc;
                    color: #666666;
                    border: none;
                    border-radius: 12px;
                    padding: 12px;
                    font-size: 15px;
                    font-weight: bold;
                }
            """)
            self.btnBuy.setStyleSheet("""
                QPushButton{
                    background-color: #cccccc;
                    color: #666666;
                    border: none;
                    border-radius: 12px;
                    padding: 12px;
                    font-size: 15px;
                    font-weight: bold;
                }
            """)

    def showProductDetails(self):
        if self.product is None:
            return

        self.lblTitle.setText(self.product.name)
        self.lblName.setText(f"{self.product.name} - {self.product.brand}")
        self.lblPrice.setText(f"{self.product.price:,.0f} VNĐ")
        self.lblQuantity.setText(str(self.product.quantity))

        if hasattr(self.product, "detail") and self.product.detail:
            self.lblInfor.setText(self.product.detail)
        else:
            self.lblInfor.setText("Không có mô tả chi tiết")

        # SỬA: Dùng get_base_path() và thêm debug
        base_dir = self.get_base_path()
        image_path = os.path.join(base_dir, self.product.images)

        print(f"📷 [DetailWindow] Đang load ảnh: {image_path}")
        print(f"📁 File tồn tại: {os.path.exists(image_path)}")

        if os.path.exists(image_path):
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(280, 280, Qt.AspectRatioMode.KeepAspectRatio)
                self.lblHinhanh.setPixmap(pixmap)
                print(f"✅ [DetailWindow] Load ảnh thành công")
            else:
                print(f"❌ [DetailWindow] Không thể đọc ảnh: {image_path}")
                self.lblHinhanh.setText("🌸")
        else:
            print(f"❌ [DetailWindow] Không tìm thấy file ảnh: {image_path}")
            self.lblHinhanh.setText("🌸")

    def process_add_to_cart(self):
        if self.product.quantity <= 0:
            QMessageBox.warning(self.MainWindow, "Thông báo", "Sản phẩm đã hết hàng!")
            return

        quantity = 1
        if hasattr(self, 'spinBox'):
            quantity = self.spinBox.value()

        if quantity > self.product.quantity:
            QMessageBox.warning(self.MainWindow, "Cảnh báo", f"Chỉ còn {self.product.quantity} sản phẩm!")
            return

        success = self.cart_manager.add_product(self.product, quantity)

        if success:
            current_qty = self.cart_manager.get_product_quantity(self.product)
            QMessageBox.information(
                self.MainWindow,
                "Giỏ hàng",
                f"✅ Đã thêm {quantity} {self.product.name} vào giỏ hàng!\nSố lượng trong giỏ: {current_qty}"
            )

            reply = QMessageBox.question(
                self.MainWindow,
                "Xem giỏ hàng",
                "Bạn có muốn xem giỏ hàng không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                self.process_open_cart()

    def process_buy_now(self):
        """Xử lý mua ngay - mở OrderWindow"""
        if self.product.quantity <= 0:
            QMessageBox.warning(self.MainWindow, "Thông báo", "Sản phẩm đã hết hàng!")
            return

        quantity = 1
        if hasattr(self, 'spinBox'):
            quantity = self.spinBox.value()

        if quantity > self.product.quantity:
            QMessageBox.warning(self.MainWindow, "Cảnh báo", f"Chỉ còn {self.product.quantity} sản phẩm!")
            return

        cart_items = [{'product': self.product, 'quantity': quantity}]
        self.process_open_order_window(cart_items)

    def process_open_order_window(self, cart_items):
        """Mở cửa sổ đặt hàng"""
        try:
            print("=" * 50)
            print("DetailWindow: Bắt đầu mở OrderWindow")

            self.orderWindow = QMainWindow()
            self.orderWindow.setWindowTitle("Đặt hàng - IrisHub")

            self.uiOrder = OrderWindowEx()
            self.uiOrder.setupUi(
                self.orderWindow,
                cart_items=cart_items,
                current_user=self.current_user,
                cart_manager=self.cart_manager
            )

            self.orderWindow.destroyed.connect(self.refresh_parent)

            self.MainWindow.close()
            self.orderWindow.show()

            print("✅ Đã mở OrderWindow thành công")
            print("=" * 50)

        except Exception as e:
            print(f"❌ Lỗi mở OrderWindow: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self.MainWindow,
                "Lỗi",
                f"Không thể mở OrderWindow:\n{str(e)}"
            )

    def refresh_parent(self):
        """Làm mới cửa sổ cha"""
        if self.parent_window and hasattr(self.parent_window, 'refresh_products'):
            self.parent_window.refresh_products()

    def process_open_cart(self):
        """Mở giỏ hàng"""
        try:
            print("=" * 50)
            print("DetailWindow: Bắt đầu mở ShoppingBagWindow")

            from ui.ShoppingBagWindowEx import ShoppingBagWindowEx

            self.cartWindow = QMainWindow()
            self.cartWindow.setWindowTitle("Giỏ hàng - IrisHub")

            self.uiCart = ShoppingBagWindowEx()
            self.uiCart.setupUi(
                self.cartWindow,
                cart_manager=self.cart_manager,
                products_manager=self.products_manager,
                current_user=self.current_user
            )

            self.cartWindow.destroyed.connect(self.refresh_parent)

            self.MainWindow.hide()
            self.cartWindow.show()

            print("✅ Đã mở ShoppingBagWindow thành công")
            print("=" * 50)

        except Exception as e:
            print(f"❌ Lỗi mở ShoppingBagWindow: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self.MainWindow,
                "Lỗi",
                f"Không thể mở giỏ hàng:\n{str(e)}"
            )

    def process_go_back(self):
        """Quay lại"""
        if self.parent_window:
            self.parent_window.show()
        self.MainWindow.close()