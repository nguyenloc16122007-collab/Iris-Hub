from functools import partial
from datetime import datetime
import os
import sys

from PyQt6 import QtWidgets, QtCore
from PyQt6.QtWidgets import QMessageBox, QTableWidgetItem

from modules.orders import OrderManager
from modules.products import Products
from ui.CheckoutWindow import Ui_SellerOrderWindow


class CheckoutWindowEx(QtWidgets.QMainWindow, Ui_SellerOrderWindow):
    # Tạo signal để thông báo đã cập nhật đơn hàng
    order_updated = QtCore.pyqtSignal()

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setupUi(self, MainWindow, order=None, current_user=None):
        super().setupUi(MainWindow)
        self.MainWindow = MainWindow
        self.current_user = current_user

        # SỬA: Dùng get_base_path() để hỗ trợ đóng gói exe
        base_dir = self.get_base_path()

        # Khởi tạo managers - chỉ dùng OrderManager và Products
        self.order_manager = OrderManager(
            order_file=os.path.join(base_dir, "data", "orders.json"),
            product_file=os.path.join(base_dir, "data", "products.json"),
            user_file=os.path.join(base_dir, "data", "users.json")
        )
        self.product_manager = Products(os.path.join(base_dir, "data", "products.json"))

        # Lấy thông tin đơn hàng
        self.order = None
        if isinstance(order, str):
            for o in self.order_manager.orders:
                if o.order_id == order:
                    self.order = o
                    break
        else:
            self.order = order

        # Thiết lập
        self.update_time()
        self.load_order_data()
        self.setupSignalAndSlot()

    def showWindow(self):
        self.MainWindow.show()

    def setupSignalAndSlot(self):
        self.btnConfirm.clicked.connect(self.process_confirm_order)
        self.btnShipping.clicked.connect(self.process_shipping_order)
        self.btnComplete.clicked.connect(self.process_complete_order)
        self.btnCancel.clicked.connect(self.process_cancel_order)
        self.btnBack.clicked.connect(self.process_go_back)

        if hasattr(self, 'actionNewOrders'):
            self.actionNewOrders.triggered.connect(partial(self.process_filter_orders, 'pending'))
        if hasattr(self, 'actionProcessing'):
            self.actionProcessing.triggered.connect(partial(self.process_filter_orders, 'confirmed'))
        if hasattr(self, 'actionCompleted'):
            self.actionCompleted.triggered.connect(partial(self.process_filter_orders, 'completed'))
        if hasattr(self, 'actionCancelled'):
            self.actionCancelled.triggered.connect(partial(self.process_filter_orders, 'cancelled'))

    def update_time(self):
        current_time = datetime.now().strftime("%H:%M - %d/%m/%Y")
        self.lblTime.setText(f"<h4>{current_time}</h4>")

    def load_order_data(self):
        """Load dữ liệu đơn hàng - chỉ lấy từ order"""
        if not self.order:
            self.lblID.setText("<h3>Không tìm thấy đơn hàng</h3>")
            self.disable_all_buttons()
            return

        # Mã đơn - từ order
        self.lblID.setText(f"<h3>📋 Mã đơn: #{self.order.order_id}</h3>")

        # Trạng thái - từ order
        status = getattr(self.order, 'status', 'pending')
        status_text = {
            'pending': '⚪ Chờ xác nhận',
            'confirmed': '🔵 Đã xác nhận',
            'shipping': '🚚 Đang giao hàng',
            'completed': '✅ Hoàn thành',
            'cancelled': '❌ Đã hủy'
        }.get(status, '⚪ Chờ xác nhận')
        self.lblOrderStatus.setText(f"<h3>{status_text}</h3>")

        # Thông tin khách hàng - lấy từ order
        customer_name = getattr(self.order, 'customer_name', 'N/A')
        customer_phone = getattr(self.order, 'customer_phone', 'N/A')
        customer_email = getattr(self.order, 'customer_email', 'N/A')
        customer_address = getattr(self.order, 'customer_address', 'N/A')

        self.lblName.setText(f"Họ tên: {customer_name}")
        self.lblPhone.setText(f"SĐT: {customer_phone}")
        self.lblEmail.setText(f"Email: {customer_email}")
        self.lblAddress.setText(customer_address)

        # Chi tiết sản phẩm
        self.display_order_details()

        # Cập nhật trạng thái các nút
        self.update_buttons_by_status(status)

    def display_order_details(self):
        """Hiển thị chi tiết sản phẩm trong đơn hàng"""
        self.tableOrderDetails.setRowCount(len(self.order.list_items))
        self.tableOrderDetails.setColumnCount(5)
        self.tableOrderDetails.setHorizontalHeaderLabels(["STT", "Sản phẩm", "Đơn giá", "Số lượng", "Thành tiền"])

        subtotal = 0

        for row, item in enumerate(self.order.list_items):
            product = self.product_manager.find_by_id(item["product_id"])

            if product:
                # STT
                self.tableOrderDetails.setItem(row, 0, QTableWidgetItem(str(row + 1)))

                # Tên sản phẩm
                self.tableOrderDetails.setItem(row, 1, QTableWidgetItem(product.name))

                # Đơn giá
                price_item = QTableWidgetItem(f"{product.price:,.0f} VNĐ")
                price_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
                self.tableOrderDetails.setItem(row, 2, price_item)

                # Số lượng
                qty_item = QTableWidgetItem(str(item["quantity"]))
                qty_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
                self.tableOrderDetails.setItem(row, 3, qty_item)

                # Thành tiền
                total = product.price * item["quantity"]
                total_item = QTableWidgetItem(f"{total:,.0f} VNĐ")
                total_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
                self.tableOrderDetails.setItem(row, 4, total_item)

                subtotal += total

        # Tổng tiền - không cộng thêm phí
        self.labelSubtotalValue.setText(f"{subtotal:,.0f} VNĐ")
        self.labelTotalValue.setText(f"<h3>{subtotal:,.0f} VNĐ</h3>")

        # Ghi chú - từ order
        note = getattr(self.order, 'note', '')
        if note:
            self.labelNote.setText(note)

    def update_buttons_by_status(self, status):
        """Cập nhật trạng thái các nút dựa vào trạng thái đơn hàng"""
        self.btnConfirm.setEnabled(False)
        self.btnShipping.setEnabled(False)
        self.btnComplete.setEnabled(False)
        self.btnCancel.setEnabled(False)

        if status == 'pending':
            self.btnConfirm.setEnabled(True)
            self.btnCancel.setEnabled(True)
        elif status == 'confirmed':
            self.btnShipping.setEnabled(True)
            self.btnCancel.setEnabled(True)
        elif status == 'shipping':
            self.btnComplete.setEnabled(True)
            self.btnCancel.setEnabled(True)  # Cho phép hủy khi đang giao

    def disable_all_buttons(self):
        """Disable tất cả các nút"""
        self.btnConfirm.setEnabled(False)
        self.btnShipping.setEnabled(False)
        self.btnComplete.setEnabled(False)
        self.btnCancel.setEnabled(False)

    def update_order_status(self, new_status):
        """Cập nhật trạng thái đơn hàng"""
        if not self.order:
            return False

        # Gọi OrderManager để cập nhật
        success = self.order_manager.update_order_status(self.order.order_id, new_status)

        if success:
            # Cập nhật lại order object
            self.order.status = new_status

            # Load lại orders để đồng bộ
            self.order_manager.orders = self.order_manager.load_orders()

            # Cập nhật giao diện
            self.load_order_data()

            # Phát signal thông báo đã cập nhật
            self.order_updated.emit()

            status_text = {
                'confirmed': 'đã xác nhận',
                'shipping': 'đang giao hàng',
                'completed': 'hoàn thành',
                'cancelled': 'đã hủy'
            }.get(new_status, 'cập nhật')

            QMessageBox.information(self.MainWindow, "Thành công", f"✅ Đã {status_text} đơn hàng!")
            return True
        else:
            QMessageBox.critical(self.MainWindow, "Lỗi", "❌ Không thể cập nhật trạng thái!")
            return False

    def process_confirm_order(self):
        """Xác nhận đơn hàng"""
        if not self.order:
            return

        reply = QMessageBox.question(
            self.MainWindow,
            "Xác nhận đơn hàng",
            f"Bạn có chắc chắn muốn xác nhận đơn hàng {self.order.order_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.update_order_status('confirmed'):
                # Hỏi có muốn quay lại danh sách không
                reply_back = QMessageBox.question(
                    self.MainWindow,
                    "Quay lại danh sách",
                    "Đã xác nhận đơn hàng!\nBạn có muốn quay lại danh sách đơn hàng?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply_back == QMessageBox.StandardButton.Yes:
                    self.process_go_back()

    def process_shipping_order(self):
        """Chuyển sang trạng thái đang giao hàng"""
        if not self.order:
            return

        reply = QMessageBox.question(
            self.MainWindow,
            "Đang giao hàng",
            f"Xác nhận đơn hàng {self.order.order_id} đang được giao?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.update_order_status('shipping'):
                reply_back = QMessageBox.question(
                    self.MainWindow,
                    "Quay lại danh sách",
                    "Đã cập nhật trạng thái đang giao!\nBạn có muốn quay lại danh sách đơn hàng?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply_back == QMessageBox.StandardButton.Yes:
                    self.process_go_back()

    def process_complete_order(self):
        """Hoàn thành đơn hàng"""
        if not self.order:
            return

        reply = QMessageBox.question(
            self.MainWindow,
            "Hoàn thành đơn hàng",
            f"Xác nhận hoàn thành đơn hàng {self.order.order_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.update_order_status('completed'):
                reply_back = QMessageBox.question(
                    self.MainWindow,
                    "Quay lại danh sách",
                    "Đã hoàn thành đơn hàng!\nBạn có muốn quay lại danh sách đơn hàng?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply_back == QMessageBox.StandardButton.Yes:
                    self.process_go_back()

    def process_cancel_order(self):
        """Hủy đơn hàng"""
        if not self.order:
            return

        reply = QMessageBox.question(
            self.MainWindow,
            "Hủy đơn hàng",
            f"Bạn có chắc chắn muốn hủy đơn hàng {self.order.order_id}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.update_order_status('cancelled'):
                reply_back = QMessageBox.question(
                    self.MainWindow,
                    "Quay lại danh sách",
                    "Đã hủy đơn hàng!\nBạn có muốn quay lại danh sách đơn hàng?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply_back == QMessageBox.StandardButton.Yes:
                    self.process_go_back()

    def process_go_back(self):
        """Quay lại danh sách đơn hàng"""
        try:
            from ui.CustomersListWindowsEx import CustomersListWindowsEx

            # Tạo QMainWindow mới cho CustomersList
            self.customer_list_main_window = QtWidgets.QMainWindow()

            # Tạo instance CustomersListWindowsEx
            self.order_list_window = CustomersListWindowsEx()
            self.order_list_window.setupUi(
                self.customer_list_main_window,
                current_user=self.current_user
            )

            # Kết nối signal để refresh khi cần
            self.order_updated.connect(self.order_list_window.process_refresh)

            # Hiển thị
            self.customer_list_main_window.show()

            # Đóng cửa sổ hiện tại
            self.MainWindow.close()

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self.MainWindow, "Lỗi", f"Không thể mở danh sách: {str(e)}")
            self.MainWindow.close()

    def process_filter_orders(self, status):
        """Chuyển sang danh sách với bộ lọc"""
        try:
            from ui.CustomersListWindowsEx import CustomersListWindowsEx

            # Tạo QMainWindow mới cho CustomersList
            self.customer_list_main_window = QtWidgets.QMainWindow()

            # Tạo instance CustomersListWindowsEx
            self.order_list_window = CustomersListWindowsEx()
            self.order_list_window.setupUi(
                self.customer_list_main_window,
                filter_status=status,
                current_user=self.current_user
            )

            # Kết nối signal để refresh khi cần
            self.order_updated.connect(self.order_list_window.process_refresh)

            # Hiển thị
            self.customer_list_main_window.show()

            # Đóng cửa sổ hiện tại
            self.MainWindow.close()

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self.MainWindow, "Lỗi", f"Không thể mở danh sách: {str(e)}")
            self.MainWindow.close()