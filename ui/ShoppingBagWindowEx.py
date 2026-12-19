from functools import partial
import os
import sys
from PyQt6 import QtWidgets
from PyQt6.QtWidgets import QSpinBox, QMainWindow, QAbstractSpinBox, QFrame, QMessageBox, QLabel, QHBoxLayout, QVBoxLayout, QWidget, QPushButton
from PyQt6.QtCore import Qt

from ui.ShoppingBagWindow import Ui_MainWindow
from ui.OrderWindowEx import OrderWindowEx


class ShoppingBagWindowEx(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        print("ShoppingBagWindowEx __init__ được gọi")

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setupUi(self, MainWindow, cart_manager, products_manager=None, current_user=None):
        print("ShoppingBagWindowEx setupUi bắt đầu")
        super().setupUi(MainWindow)

        self.MainWindow = MainWindow
        self.cart_manager = cart_manager
        self.products_manager = products_manager
        self.current_user = current_user
        self.is_loading_cart = True

        self.MainWindow.setWindowTitle("IrisHub - Giỏ hàng")

        # Ẩn các frame mẫu trong UI
        self.frame_sanpham1.hide()
        self.frame_sanpham2.hide()
        self.item_row_3.hide()

        if hasattr(self, 'btnXuathoadon'):
            self.btnXuathoadon.hide()

        # Đổi text nút cho dễ hiểu hơn
        if hasattr(self, 'btnHuydon'):
            self.btnHuydon.setText("Xóa toàn bộ giỏ")

        if hasattr(self, 'btnXacnhan'):
            self.btnXacnhan.setText("Tiến hành đặt hàng")

        if hasattr(self, 'btnBack'):
            self.btnBack.setText("← Mua tiếp")

        # Xóa tất cả các widget cũ trong verticalLayout
        self.clear_all_items()

        # Hiển thị giỏ hàng
        self.showCart()

        self.is_loading_cart = False

        # Kết nối sự kiện
        self.setupSignalAndSlot()

        print("ShoppingBagWindowEx setupUi hoàn tất")

    def clear_all_items(self):
        """Xóa tất cả các item trong verticalLayout (giữ lại label đầu tiên)"""
        while self.verticalLayout.count() > 1:
            item = self.verticalLayout.takeAt(1)
            if item and item.widget():
                item.widget().deleteLater()

    def showWindow(self):
        self.MainWindow.show()

    def setupSignalAndSlot(self):
        # Kết nối nút Xác nhận - MỞ ORDERWINDOW
        if hasattr(self, 'btnXacnhan'):
            self.btnXacnhan.clicked.connect(self.process_confirm_order)
            print("✅ Đã kết nối nút Xác nhận")

        # Kết nối nút Hủy đơn
        if hasattr(self, 'btnHuydon'):
            self.btnHuydon.clicked.connect(self.process_cancel_order)
            print("✅ Đã kết nối nút Hủy đơn")

        # Nút Trang chủ
        if hasattr(self, 'btnTrangChu'):
            self.btnTrangChu.clicked.connect(self.process_go_to_home)
            print("✅ Đã kết nối nút Trang chủ")

        # Nút Giỏ hàng (refresh)
        if hasattr(self, 'btnGioHang'):
            self.btnGioHang.clicked.connect(self.process_refresh_cart)
            print("✅ Đã kết nối nút Giỏ hàng")
        if hasattr(self, 'btnBack'):
            self.btnBack.clicked.connect(self.process_continue_shopping)
            print("✅ Đã kết nối nút Mua tiếp")

    def process_go_to_home(self):
        """Về trang chủ - mở HomeWindow"""
        from ui.HomeWindowEx import HomeWindowEx

        # Lấy thông tin user
        role = "customer"
        user_id = None
        user_name = self.current_user

        if hasattr(self.current_user, 'role'):
            role = self.current_user.role
        if hasattr(self.current_user, 'id'):
            user_id = self.current_user.id
        if hasattr(self.current_user, 'name'):
            user_name = self.current_user.name

        self.home_window = HomeWindowEx(
            role=role,
            user_id=user_id,
            user_name=user_name,
            cart_manager=self.cart_manager,
            products_manager=self.products_manager
        )
        self.home_window.show()
        self.MainWindow.close()

    def process_continue_shopping(self):
        """Quay lại ShoppingWindow để mua tiếp"""
        try:
            from ui.ShoppingWindowEx import ShoppingWindowEx

            self.shopping_window = QMainWindow()
            self.shopping_window.setWindowTitle("IrisHub - Cửa hàng")

            self.shopping_ui = ShoppingWindowEx()
            self.shopping_ui.setupUi(self.shopping_window, current_user=self.current_user)

            self.MainWindow.close()
            self.shopping_window.show()

        except Exception as e:
            QMessageBox.critical(self.MainWindow, "Lỗi", f"Không thể mở cửa hàng: {str(e)}")

    def process_refresh_cart(self):
        """Làm mới giỏ hàng"""
        self.clear_all_items()
        self.showCart()

    def checkProductAvailability(self, product, requested_quantity):
        if product.quantity <= 0:
            return False, f"❌ Sản phẩm {product.name} đã hết hàng!"
        elif requested_quantity > product.quantity:
            return False, f"⚠️ Sản phẩm {product.name} chỉ còn {product.quantity} trong kho!"
        return True, ""

    def showCart(self):
        # Lấy giỏ hàng kèm chi tiết sản phẩm
        cart_items = self.cart_manager.get_cart_with_details(self.products_manager)
        self.clear_all_items()

        if not cart_items:
            empty_label = QLabel("🛒 Giỏ hàng của bạn đang trống")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setStyleSheet("""
                font-size: 16px;
                color: #b84b7a;
                padding: 30px;
                background: #fff9fc;
                border-radius: 12px;
                border: 1px dashed #ffb6d1;
                margin: 10px;
                min-height: 200px;
            """)
            self.verticalLayout.addWidget(empty_label)
            self.lblTotal.setText("Tổng cộng: 0 VNĐ")
            return

        total = 0
        total_quantity = 0
        has_out_of_stock = False

        for item in cart_items:
            product = item['product']
            quantity = item['quantity']

            available, message = self.checkProductAvailability(product, quantity)
            if not available:
                has_out_of_stock = True

            item_total = product.price * quantity
            total += item_total
            total_quantity += quantity

            frame = self.createCartItemFrame(product, quantity, item_total, available)
            self.verticalLayout.addWidget(frame)

        self.lblTotal.setText(f"Tổng cộng: {total:,.0f} VNĐ  |  Số lượng: {total_quantity}")

        if has_out_of_stock:
            warning_label = QLabel("⚠️ Một số sản phẩm đã hết hàng hoặc không đủ số lượng!")
            warning_label.setStyleSheet(
                "color: #f44336; background-color: #ffebee; padding: 10px; border-radius: 8px; margin: 10px 0;")
            self.verticalLayout.insertWidget(1, warning_label)

    def createCartItemFrame(self, product, quantity, item_total, available):
        frame = QFrame()

        if available:
            frame.setStyleSheet("""
                QFrame {
                    background-color: white;
                    border-radius: 12px;
                    padding: 8px;
                    border: 1px solid #ffb6d1;
                    margin: 5px 0px;
                }
            """)
        else:
            frame.setStyleSheet("""
                QFrame {
                    background-color: #ffebee;
                    border-radius: 12px;
                    padding: 8px;
                    border: 2px solid #f44336;
                    margin: 5px 0px;
                }
            """)

        frame.setFrameShape(QFrame.Shape.StyledPanel)
        hbox = QHBoxLayout(frame)
        hbox.setSpacing(10)

        # Tên sản phẩm
        lblName = QLabel(product.name)
        if available:
            lblName.setStyleSheet("color: #b84b7a; font-weight: bold; font-size: 13px;")
        else:
            lblName.setStyleSheet("color: #f44336; font-weight: bold; text-decoration: line-through; font-size: 13px;")
        lblName.setMinimumWidth(180)
        lblName.setWordWrap(True)

        # Đơn giá
        lblPrice = QLabel(f"Đơn giá: {product.price:,.0f} VNĐ")
        lblPrice.setStyleSheet("color: #e63e6b; font-size: 12px;")
        lblPrice.setMinimumWidth(130)

        # Thành tiền - tạo trước để truyền vào signal
        lblItemTotal = QLabel(f"Thành tiền: {item_total:,.0f} VNĐ")
        lblItemTotal.setStyleSheet("color: #e63e6b; font-weight: bold; font-size: 13px;")
        lblItemTotal.setMinimumWidth(150)

        # Khu số lượng
        qty_box = QWidget()
        qty_layout = QVBoxLayout(qty_box)
        qty_layout.setContentsMargins(0, 0, 0, 0)
        qty_layout.setSpacing(4)

        lblQtyTitle = QLabel("Số lượng:")
        if available:
            lblQtyTitle.setStyleSheet("color: #7a4c6b; font-size: 12px;")
        else:
            lblQtyTitle.setStyleSheet("color: #f44336; font-weight: bold; font-size: 12px;")

        spinQuantity = QSpinBox()
        spinQuantity.setMinimum(1)
        spinQuantity.setMaximum(max(quantity, product.quantity, 1))
        spinQuantity.setValue(quantity)
        spinQuantity.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.UpDownArrows)
        spinQuantity.setStyleSheet("""
            QSpinBox {
                min-width: 80px;
                max-width: 90px;
                padding: 4px 8px;
                border: 1px solid #f3a6cc;
                border-radius: 8px;
                background: white;
                color: #b84b7a;
                font-weight: bold;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                width: 18px;
            }
        """)

        spinQuantity.valueChanged.connect(
            lambda value, p=product, s=spinQuantity, lbl=lblItemTotal:
            self.process_update_quantity(p, s, lbl, value)
        )

        lblStock = QLabel(f"Tối đa: {product.quantity}")
        if product.quantity > 0:
            lblStock.setStyleSheet("color: #888; font-size: 11px;")
        else:
            lblStock.setStyleSheet("color: #f44336; font-size: 11px; font-weight: bold;")

        qty_layout.addWidget(lblQtyTitle)
        qty_layout.addWidget(spinQuantity)
        qty_layout.addWidget(lblStock)

        # Nút xóa
        btnDelete = QPushButton("XÓA")
        btnDelete.setMaximumSize(70, 32)
        btnDelete.setStyleSheet("""
            QPushButton {
                background-color: rgb(255, 133, 135);
                color: white;
                border-radius: 10px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #ff6b8b;
            }
        """)
        btnDelete.clicked.connect(partial(self.process_delete_product, product))

        hbox.addWidget(lblName, 2)
        hbox.addWidget(lblPrice, 1)
        hbox.addWidget(qty_box, 1)
        hbox.addWidget(lblItemTotal, 1)
        hbox.addWidget(btnDelete, 0, Qt.AlignmentFlag.AlignCenter)

        return frame

    def process_update_quantity(self, product, spinbox, lbl_item_total, new_quantity):
        """Cập nhật số lượng ngay trong giỏ hàng và đổi tiền ngay lập tức"""
        try:
            if getattr(self, "is_loading_cart", False):
                return

            if product.quantity <= 0:
                QMessageBox.warning(
                    self.MainWindow,
                    "Hết hàng",
                    f"Sản phẩm '{product.name}' hiện đã hết hàng."
                )
                spinbox.blockSignals(True)
                spinbox.setValue(1)
                spinbox.blockSignals(False)
                return

            if new_quantity > product.quantity:
                QMessageBox.warning(
                    self.MainWindow,
                    "Vượt tồn kho",
                    f"Sản phẩm '{product.name}' hiện chỉ còn tối đa {product.quantity} sản phẩm."
                )
                spinbox.blockSignals(True)
                spinbox.setValue(product.quantity)
                spinbox.blockSignals(False)
                new_quantity = product.quantity

            # lưu lại số lượng mới trong cart
            if hasattr(self.cart_manager, "update_quantity"):
                self.cart_manager.update_quantity(product.id, new_quantity)
            else:
                if hasattr(self.cart_manager, "cart"):
                    for item in self.cart_manager.cart:
                        item_product = item.get("product")
                        product_id = item.get("product_id")

                        if (
                                (item_product and getattr(item_product, "id", None) == product.id)
                                or product_id == product.id
                        ):
                            item["quantity"] = new_quantity
                            break

                    if hasattr(self.cart_manager, "save_cart"):
                        self.cart_manager.save_cart()
                    elif hasattr(self.cart_manager, "save"):
                        self.cart_manager.save()

            # cập nhật thành tiền của riêng item này ngay
            item_total = product.price * new_quantity
            lbl_item_total.setText(f"Thành tiền: {item_total:,.0f} VNĐ")

            # cập nhật tổng cộng bên dưới ngay
            self.update_cart_summary_from_ui()

        except Exception as e:
            QMessageBox.critical(
                self.MainWindow,
                "Lỗi",
                f"Không thể cập nhật số lượng: {str(e)}"
            )

    def process_delete_product(self, product):
        reply = QMessageBox.question(
            self.MainWindow,
            "Xác nhận",
            f"Xóa {product.name} khỏi giỏ hàng?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.cart_manager.remove_product(product)
            self.process_refresh_cart()

    def process_clear_cart(self):
        """Xóa toàn bộ giỏ hàng"""
        cart = self.cart_manager.get_cart_with_details(self.products_manager)
        if not cart:
            QMessageBox.information(self.MainWindow, "Thông báo", "Giỏ hàng đã trống.")
            return

        reply = QMessageBox.question(
            self.MainWindow,
            "Xác nhận",
            "Bạn có chắc muốn xóa toàn bộ giỏ hàng?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.cart_manager.clear_cart()
            self.process_refresh_cart()
            QMessageBox.information(self.MainWindow, "Thông báo", "Đã xóa toàn bộ giỏ hàng.")

    def process_confirm_order(self):
        """Xử lý khi bấm nút xác nhận"""
        cart = self.cart_manager.get_cart_with_details(self.products_manager)
        if not cart:
            QMessageBox.warning(self.MainWindow, "Thông báo", "Giỏ hàng trống!")
            return

        out_of_stock_messages = []
        for item in cart:
            product = item['product']
            quantity = item['quantity']

            if product.quantity <= 0:
                out_of_stock_messages.append(f"- {product.name}: đã hết hàng")
            elif quantity > product.quantity:
                out_of_stock_messages.append(
                    f"- {product.name}: bạn chọn {quantity}, hiện chỉ còn tối đa {product.quantity}"
                )

        if out_of_stock_messages:
            QMessageBox.warning(
                self.MainWindow,
                "Kiểm tra lại số lượng",
                "Một số sản phẩm chưa hợp lệ:\n" + "\n".join(out_of_stock_messages)
            )
            return

        reply = QMessageBox.question(
            self.MainWindow,
            "Xác nhận đặt hàng",
            "Bạn có chắc muốn tiếp tục đặt đơn với số lượng hiện tại không?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.process_open_order_window(cart)

    def process_open_order_window(self, cart_items):
        """Mở cửa sổ đặt hàng"""
        try:
            print("=" * 50)
            print("ShoppingBag: Bắt đầu mở OrderWindow")
            print(f"Số lượng cart_items: {len(cart_items)}")

            from ui.OrderWindowEx import OrderWindowEx

            self.orderWindow = QMainWindow()
            self.orderWindow.setWindowTitle("Đặt hàng - IrisHub")

            self.uiOrder = OrderWindowEx()
            self.uiOrder.setupUi(
                self.orderWindow,
                cart_items=cart_items,
                current_user=self.current_user,
                cart_manager=self.cart_manager
            )

            self.MainWindow.close()
            self.orderWindow.show()

            print("✅ Đã mở OrderWindow thành công")
            print("=" * 50)

        except Exception as e:
            import traceback
            print("=" * 50)
            print("❌ LỖI CHI TIẾT:")
            traceback.print_exc()
            print("=" * 50)
            QMessageBox.critical(
                self.MainWindow,
                "Lỗi",
                f"Không thể mở OrderWindow:\n{str(e)}"
            )

    def process_cancel_order(self):
        """Hủy đơn hàng - xóa giỏ hàng"""
        reply = QMessageBox.question(
            self.MainWindow,
            "Xác nhận",
            "Bạn có chắc muốn hủy đơn hàng?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.cart_manager.clear_cart()
            self.process_refresh_cart()
            QMessageBox.information(self.MainWindow, "Thông báo", "Đã hủy đơn hàng!")

    def update_cart_summary(self):
        cart_items = self.cart_manager.get_cart_with_details(self.products_manager)

        total = 0
        total_quantity = 0

        for item in cart_items:
            product = item['product']
            quantity = item['quantity']

            total += product.price * quantity
            total_quantity += quantity

        self.lblTotal.setText(f"Tổng cộng: {total:,.0f} VNĐ  |  Số lượng: {total_quantity}")

    def update_cart_summary_from_ui(self):
        total = 0
        total_quantity = 0

        for i in range(1, self.verticalLayout.count()):
            item = self.verticalLayout.itemAt(i)
            if not item:
                continue

            widget = item.widget()
            if not widget:
                continue

            spinbox = widget.findChild(QSpinBox)
            price_label = None

            labels = widget.findChildren(QLabel)
            for lbl in labels:
                text = lbl.text()
                if text.startswith("Đơn giá:"):
                    price_label = lbl
                    break

            if spinbox and price_label:
                try:
                    price_text = price_label.text().replace("Đơn giá:", "").replace("VNĐ", "").replace(",", "").strip()
                    price = int(price_text)
                    qty = spinbox.value()

                    total += price * qty
                    total_quantity += qty
                except:
                    pass

        self.lblTotal.setText(f"Tổng cộng: {total:,.0f} VNĐ  |  Số lượng: {total_quantity}")