from functools import partial
from datetime import datetime
import re
import os
import sys

from PyQt6 import QtWidgets, QtCore
from PyQt6.QtWidgets import QMessageBox, QTableWidgetItem, QMainWindow

from modules.products import Products
from modules.orders import OrderManager
from modules.users import Users
from modules.product import Product
from ui.OrderWindow import Ui_MainWindow


class OrderWindowEx(QtWidgets.QMainWindow, Ui_MainWindow):
    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setupUi(self, MainWindow, cart_items=None, current_user=None,
                cart_manager=None, products_manager=None,
                order=None, mode="create", home_window=None):
        super().setupUi(MainWindow)
        self.MainWindow = MainWindow
        self.current_user = current_user
        self.cart_items = cart_items if cart_items else []
        self.cart_manager = cart_manager
        self.order = order
        self.mode = mode

        base_dir = self.get_base_path()
        products_path = os.path.join(base_dir, "data", "products.json")

        self.product_manager = products_manager if products_manager else Products(products_path)
        self.home_window = home_window

        self.order_manager = OrderManager(
            order_file=os.path.join(base_dir, "data", "orders.json"),
            product_file=os.path.join(base_dir, "data", "products.json"),
            user_file=os.path.join(base_dir, "data", "users.json")
        )
        self.user_manager = Users(os.path.join(base_dir, "data", "users.json"))

        self.display_cart()
        self.calculate_total()
        self.setupSignalAndSlot()
        self.auto_fill_user_info()
        self.tblProduct.itemChanged.connect(self.handle_item_changed)

        # Kiểm tra role
        if isinstance(current_user, str):
            self.MainWindow.setWindowTitle("Đặt hàng - IrisHub")
        elif hasattr(current_user, 'role') and current_user.role == 'staff':
            self.MainWindow.setWindowTitle("Tạo đơn hàng - Nhân viên")
        else:
            self.MainWindow.setWindowTitle("Đặt hàng - IrisHub")
        self.MainWindow.setStyleSheet("""
            QLineEdit {
                color: #EC407A;
            }
        """)

    def auto_fill_user_info(self):
        """Tự động điền thông tin user đang đăng nhập"""
        try:
            if self.current_user:
                if hasattr(self.current_user, 'email'):
                    self.leEmail.setText(self.current_user.email)
                if hasattr(self.current_user, 'name'):
                    self.leName.setText(self.current_user.name)
                if hasattr(self.current_user, 'phone'):
                    self.lePhone.setText(self.current_user.phone)
                if self.mode == "edit" and self.order:
                    self.load_order_to_form()
        except Exception as e:
            print(f"Lỗi tự động điền thông tin: {e}")

    def showWindow(self):
        self.MainWindow.show()

    def setupSignalAndSlot(self):
        if self.mode == "create":
            self.btnOrder.clicked.connect(self.process_place_order)
            self.btnContinue.clicked.connect(self.process_continue_shopping)
        else:
            self.btnOrder.clicked.connect(self.process_update_order)
            self.btnContinue.clicked.connect(self.process_cancel_existing_order)

    def display_cart(self):
        self.tblProduct.setRowCount(len(self.cart_items))

        for row, item in enumerate(self.cart_items):
            product = item.get('product')
            quantity = item.get('quantity', 1)

            if product:
                self.tblProduct.setItem(row, 0, QTableWidgetItem(product.name))

                price_item = QTableWidgetItem(f"{product.price:,.0f} VNĐ")
                price_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
                self.tblProduct.setItem(row, 1, price_item)

                qty_item = QTableWidgetItem(str(quantity))
                qty_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
                self.tblProduct.setItem(row, 2, qty_item)

                total = product.price * quantity
                total_item = QTableWidgetItem(f"{total:,.0f} VNĐ")
                total_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
                self.tblProduct.setItem(row, 3, total_item)

    def calculate_total(self):
        total = 0
        for item in self.cart_items:
            product = item.get('product')
            quantity = item.get('quantity', 1)
            if product:
                total += product.price * quantity
        self.lblTotal.setText(f"<h3>{total:,.0f} VNĐ</h3>")

    def validate_email(self, email):
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def validate_inputs(self):
        if not self.leName.text().strip():
            QMessageBox.warning(self.MainWindow, "Lỗi", "Vui lòng nhập họ tên")
            return False

        if not self.lePhone.text().strip():
            QMessageBox.warning(self.MainWindow, "Lỗi", "Vui lòng nhập số điện thoại")
            return False

        email = self.leEmail.text().strip()
        if not email:
            QMessageBox.warning(self.MainWindow, "Lỗi", "Vui lòng nhập email")
            return False

        if not self.validate_email(email):
            QMessageBox.warning(self.MainWindow, "Lỗi", "Email không hợp lệ!")
            return False

        user_email = None
        if hasattr(self.current_user, 'email'):
            user_email = self.current_user.email
        elif isinstance(self.current_user, str):
            for user in self.user_manager.users:
                if user.name == self.current_user or user.username == self.current_user:
                    user_email = user.email
                    break

        if user_email and email != user_email:
            QMessageBox.warning(
                self.MainWindow,
                "Lỗi",
                "Email không hợp lệ!"
            )
            return False

        customer = self.user_manager.find_by_email(email)
        if not customer:
            QMessageBox.warning(
                self.MainWindow,
                "Lỗi",
                "Email không hợp lệ!"
            )
            return False

        if not self.leAddress.text().strip():
            QMessageBox.warning(self.MainWindow, "Lỗi", "Vui lòng nhập địa chỉ")
            return False

        return True

    def update_product_quantities(self):
        """Cập nhật số lượng sản phẩm trong kho sau khi đặt hàng"""
        try:
            print("🔄 Bắt đầu cập nhật số lượng sản phẩm...")

            base_dir = self.get_base_path()
            products_path = os.path.join(base_dir, "data", "products.json")

            self.product_manager.products = self.product_manager.load_data(
                products_path,
                Product
            )

            for item in self.cart_items:
                product = item.get('product')
                quantity = item.get('quantity', 1)

                if product:
                    for p in self.product_manager.products:
                        if p.id == product.id:
                            old_quantity = p.quantity
                            p.quantity -= quantity
                            if p.quantity < 0:
                                p.quantity = 0
                            print(f"   📦 {p.name}: {old_quantity} → {p.quantity}")
                            break

            self.product_manager.save_data(
                products_path,
                self.product_manager.products
            )
            print("✅ Đã cập nhật số lượng sản phẩm thành công!")

        except Exception as e:
            print(f"❌ Lỗi cập nhật số lượng: {e}")
            import traceback
            traceback.print_exc()

    def clear_cart_after_order(self):
        """Xóa giỏ hàng sau khi đặt hàng thành công"""
        try:
            if self.cart_manager:
                self.cart_manager.clear_cart()
                print("✅ Đã xóa giỏ hàng")
        except Exception as e:
            print(f"❌ Lỗi xóa giỏ hàng: {e}")

    def process_place_order(self):
        if not self.cart_items:
            QMessageBox.warning(self.MainWindow, "Lỗi", "Giỏ hàng trống!")
            return

        if not self.validate_inputs():
            return

        try:
            customer_name = self.leName.text().strip()
            customer_phone = self.lePhone.text().strip()
            customer_email = self.leEmail.text().strip()
            customer_address = self.leAddress.text().strip()
            note = self.txtNote.toPlainText().strip()

            customer = self.user_manager.find_by_email(customer_email)
            customer_id = customer.id if customer else None

            list_items = []
            for item in self.cart_items:
                product = item.get('product')
                quantity = item.get('quantity', 1)
                if product:
                    list_items.append({
                        "product_id": product.id,
                        "quantity": quantity
                    })

            order_id = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}"

            order = self.order_manager.create_order(
                order_id=order_id,
                customer_id=customer_id,
                customer_name=customer_name,
                customer_phone=customer_phone,
                customer_email=customer_email,
                customer_address=customer_address,
                list_items=list_items,
                note=note
            )

            self.clear_cart_after_order()

            is_staff = False
            if hasattr(self.current_user, 'role') and self.current_user.role == 'staff':
                is_staff = True

            if is_staff:
                QMessageBox.information(
                    self.MainWindow,
                    "Thành công",
                    f"✅ Đặt hàng thành công!\nMã đơn: {order_id}"
                )

                reply = QMessageBox.question(
                    self.MainWindow,
                    "Xem danh sách",
                    "Bạn có muốn xem danh sách đơn hàng?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )

                if reply == QMessageBox.StandardButton.Yes:
                    self.process_go_to_order_list()
                else:
                    self.process_go_home()
            else:
                QMessageBox.information(
                    self.MainWindow,
                    "Thành công",
                    f"✅ Đặt hàng thành công!\nMã đơn: {order_id}\n\nCảm ơn bạn đã mua hàng!"
                )
                self.process_go_home()

        except Exception as e:
            QMessageBox.critical(self.MainWindow, "Lỗi", str(e))

    def process_go_to_order_list(self):
        try:
            from ui.CustomersListWindowsEx import CustomersListWindowsEx
            self.order_list_window = CustomersListWindowsEx()
            self.order_list_window.setupUi(QtWidgets.QMainWindow(), current_user=self.current_user)
            self.order_list_window.showWindow()
            self.MainWindow.close()
        except ImportError as e:
            QMessageBox.warning(self.MainWindow, "Lỗi", f"Không thể mở danh sách: {str(e)}")
            self.MainWindow.close()

    def process_continue_shopping(self):
        """Tiếp tục mua sắm - quay lại ShoppingWindow"""
        try:
            from ui.ShoppingWindowEx import ShoppingWindowEx

            self.shopping_window = QMainWindow()
            self.shopping_window.setWindowTitle("IrisHub - Cửa hàng")

            self.shopping_ui = ShoppingWindowEx()
            self.shopping_ui.setupUi(
                self.shopping_window,
                current_user=self.current_user
            )

            self.MainWindow.close()
            self.shopping_window.show()

        except Exception as e:
            QMessageBox.critical(self.MainWindow, "Lỗi", f"Không thể mở cửa hàng: {str(e)}")
            self.MainWindow.close()

    def process_go_home(self):
        """Quay về trang chủ"""
        try:
            if self.home_window and self.home_window.isVisible():
                self.MainWindow.close()
                self.home_window.raise_()
                self.home_window.activateWindow()
                return

            if self.home_window:
                self.MainWindow.close()
                self.home_window.show()
                return

            from ui.HomeWindowEx import HomeWindowEx
            from modules.users import Users

            role = "customer"
            user_id = None
            user_name = ""

            if hasattr(self.current_user, "id"):
                user_id = self.current_user.id
                user_name = self.current_user.name
                role = self.current_user.role
            else:
                base_dir = self.get_base_path()
                users_path = os.path.join(base_dir, "data", "users.json")
                users = Users(users_path)
                for user in users.users:
                    if getattr(user, "name", "") == str(self.current_user):
                        user_id = user.id
                        user_name = user.name
                        role = user.role
                        break

            self.home_window = HomeWindowEx(
                role=role,
                user_id=user_id,
                user_name=user_name,
                cart_manager=self.cart_manager,
                products_manager=self.product_manager
            )
            self.home_window.show()
            self.MainWindow.close()

        except Exception as e:
            QMessageBox.critical(
                self.MainWindow,
                "Lỗi",
                f"Không thể quay về trang chủ: {str(e)}"
            )

    def load_order_to_form(self):
        """Đổ dữ liệu đơn hàng lên form để xem/sửa"""
        try:
            self.leName.setText(self.order.customer_name)
            self.lePhone.setText(self.order.customer_phone)
            self.leEmail.setText(self.order.customer_email)
            self.leAddress.setText(self.order.customer_address)
            self.txtNote.setPlainText(self.order.note if self.order.note else "")

            if hasattr(self, "btnOrder"):
                self.btnOrder.setText("Cập nhật đơn")

            if hasattr(self, "btnContinue"):
                self.btnContinue.setText("Hủy đơn")

            self.cart_items = []
            for item in self.order.list_items:
                product = self.product_manager.find_by_id(item["product_id"])
                if product:
                    self.cart_items.append({
                        "product": product,
                        "quantity": item["quantity"]
                    })

            self.display_cart()
            self.calculate_total()

            if self.order.status != "pending":
                self.leName.setReadOnly(True)
                self.lePhone.setReadOnly(True)
                self.leEmail.setReadOnly(True)
                self.leAddress.setReadOnly(True)
                self.txtNote.setReadOnly(True)

                if hasattr(self, "btnOrder"):
                    self.btnOrder.setEnabled(False)

                if hasattr(self, "btnContinue"):
                    self.btnContinue.setEnabled(False)

        except Exception as e:
            print(f"Lỗi load_order_to_form: {e}")

    def process_update_order(self):
        if not self.order:
            QMessageBox.warning(self.MainWindow, "Lỗi", "Không có đơn hàng để cập nhật.")
            return

        if not self.validate_inputs():
            return

        try:
            self.order.customer_name = self.leName.text().strip()
            self.order.customer_phone = self.lePhone.text().strip()
            self.order.customer_email = self.leEmail.text().strip()
            self.order.customer_address = self.leAddress.text().strip()
            self.order.note = self.txtNote.toPlainText().strip()

            new_list_items = []
            total_price = 0

            for item in self.cart_items:
                product = item.get("product")
                quantity = item.get("quantity", 1)

                if product:
                    new_list_items.append({
                        "product_id": product.id,
                        "quantity": quantity
                    })
                    total_price += product.price * quantity

            self.order.list_items = new_list_items
            self.order.total_price = total_price

            saved = False
            for i, existing_order in enumerate(self.order_manager.orders):
                if existing_order.order_id == self.order.order_id:
                    self.order_manager.orders[i] = self.order
                    saved = True
                    break

            if not saved:
                QMessageBox.warning(self.MainWindow, "Lỗi", "Không tìm thấy đơn hàng để lưu cập nhật.")
                return

            base_dir = self.get_base_path()
            orders_path = os.path.join(base_dir, "data", "orders.json")
            self.order_manager.save_data(orders_path, self.order_manager.orders)

            products_path = os.path.join(base_dir, "data", "products.json")
            self.product_manager.save_data(products_path, self.product_manager.products)

            QMessageBox.information(
                self.MainWindow,
                "Thành công",
                f"✅ Đã cập nhật đơn hàng {self.order.order_id}"
            )

            self.process_go_home()

        except Exception as e:
            QMessageBox.critical(self.MainWindow, "Lỗi", str(e))

    def update_quantity(self, row, new_qty):
        item = self.cart_items[row]
        product = item.get("product")

        if not product:
            return

        old_qty = item.get("quantity", 1)
        delta = new_qty - old_qty

        if delta > 0 and product.quantity < delta:
            QMessageBox.warning(self.MainWindow, "Lỗi", "Không đủ hàng")
            return

        product.quantity -= delta
        item["quantity"] = new_qty

        self.display_cart()
        self.calculate_total()

        base_dir = self.get_base_path()
        products_path = os.path.join(base_dir, "data", "products.json")
        self.product_manager.save_data(products_path, self.product_manager.products)

    def handle_item_changed(self, item):
        if item.column() == 2:
            self.tblProduct.blockSignals(True)

            row = item.row()
            try:
                new_qty = int(item.text())
                if new_qty <= 0:
                    return
                self.update_quantity(row, new_qty)
            except:
                pass

            self.tblProduct.blockSignals(False)

    def process_cancel_existing_order(self):
        if not self.order:
            QMessageBox.warning(self.MainWindow, "Lỗi", "Không có đơn hàng để hủy.")
            return

        reply = QMessageBox.question(
            self.MainWindow,
            "Xác nhận hủy đơn",
            f"Bạn có chắc muốn hủy đơn {self.order.order_id} không?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            self.order_manager.cancel_order(self.order.order_id)

            QMessageBox.information(
                self.MainWindow,
                "Thành công",
                f"✅ Đã hủy đơn {self.order.order_id}"
            )

            self.process_go_home()

        except Exception as e:
            QMessageBox.critical(self.MainWindow, "Lỗi", str(e))