from functools import partial
import os
import sys
from PyQt6 import QtWidgets, QtCore, QtGui
from PyQt6.QtWidgets import QMessageBox, QTableWidgetItem, QPushButton, QHeaderView

from modules.orders import OrderManager
from ui.CustomersListWindows import Ui_OrderListWindow


class CustomersListWindowsEx(QtWidgets.QMainWindow, Ui_OrderListWindow):
    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setupUi(self, MainWindow, filter_status=None, current_user=None, role="staff"):
        super().setupUi(MainWindow)
        self.MainWindow = MainWindow
        self.current_user = current_user
        self.filter_status = filter_status
        self.role = role

        # SỬA: Dùng get_base_path() để hỗ trợ đóng gói exe
        base_dir = self.get_base_path()

        # Khởi tạo OrderManager
        self.order_manager = OrderManager(
            order_file=os.path.join(base_dir, "data", "orders.json"),
            product_file=os.path.join(base_dir, "data", "products.json"),
            user_file=os.path.join(base_dir, "data", "users.json")
        )

        # Biến phân trang
        self.current_page = 1
        self.page_size = 10
        self.total_pages = 1
        self.all_orders = []
        self.filtered_orders = []

        # THIẾT LẬP BẢNG
        self.setup_table()
        self.load_orders()
        self.setup_filter()
        self.update_stats()

        # Kết nối sự kiện
        self.setup_table_events()
        self.setup_navigation_events()

    def setup_table(self):
        """Thiết lập bảng đơn hàng"""
        self.tableOrders.setColumnCount(7)
        self.tableOrders.setHorizontalHeaderLabels([
            "Mã đơn hàng", "Khách hàng", "Số điện thoại",
            "Ngày đặt", "Tổng tiền", "Trạng thái", "Thao tác"
        ])

        header = self.tableOrders.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)

        self.tableOrders.setSelectionBehavior(QtWidgets.QTableWidget.SelectionBehavior.SelectRows)
        self.tableOrders.setEditTriggers(QtWidgets.QTableWidget.EditTrigger.NoEditTriggers)

    def setup_navigation_events(self):
        """Kết nối các nút điều hướng"""
        # Nút Trang chủ
        if hasattr(self, 'btnTrangChu'):
            self.btnTrangChu.clicked.connect(self.go_to_home)
            print("✅ Đã kết nối nút Trang chủ")

        # Nút Giỏ hàng
        if hasattr(self, 'btnGioHang'):
            self.btnGioHang.clicked.connect(self.go_to_cart)

        # Nút Dashboard
        if hasattr(self, 'btnDashBoard'):
            self.btnDashBoard.clicked.connect(self.go_to_dashboard)

        # Nút Chi tiết (refresh)
        if hasattr(self, 'btnChitiet'):
            self.btnChitiet.clicked.connect(self.process_refresh)

        # Nút Kho
        if hasattr(self, 'btnKho'):
            self.btnKho.clicked.connect(self.go_to_inventory)

    def go_to_home(self):
        """Về trang chủ"""
        print("🏠 Về trang chủ từ CustomersList")
        try:
            from ui.HomeWindowEx import HomeWindowEx

            self.home_window = HomeWindowEx(
                role=self.role,
                user_name=self.current_user
            )
            self.home_window.show()
            self.MainWindow.close()
        except Exception as e:
            print(f"❌ Lỗi: {e}")
            QMessageBox.warning(self.MainWindow, "Lỗi", f"Không thể mở trang chủ: {str(e)}")

    def go_to_cart(self):
        """Đến giỏ hàng - CHỈ CHO KHÁCH HÀNG"""
        if self.role == "staff":
            QMessageBox.warning(
                self.MainWindow,
                "Thông báo",
                "🔒 Tài khoản nhân viên không hỗ trợ mua sắm."
            )
            return

        try:
            from ui.ShoppingBagWindowEx import ShoppingBagWindowEx
            from modules.cart_manager import CartManager

            self.cart_window = ShoppingBagWindowEx()
            cart_main = QtWidgets.QMainWindow()
            self.cart_window.setupUi(
                cart_main,
                cart_manager=CartManager(),
                products_manager=None,
                current_user=self.current_user
            )
            cart_main.show()
            self.MainWindow.close()
        except Exception as e:
            print(f"❌ Lỗi: {e}")

    def go_to_inventory(self):
        """Đến kho hàng - CHỈ CHO NHÂN VIÊN"""
        if self.role == "customer":
            QMessageBox.warning(
                self.MainWindow,
                "Thông báo",
                "🔒 Tính năng này dành cho quản trị viên."
            )
            return

        try:
            from ui.InventoryWindowEx import InventoryWindowEx
            self.inventory_window = InventoryWindowEx()
            inventory_main = QtWidgets.QMainWindow()
            self.inventory_window.setupUi(
                inventory_main,
                previous_window=None,
                role=self.role
            )
            inventory_main.show()
            self.MainWindow.close()
        except Exception as e:
            print(f"❌ Lỗi: {e}")
            QMessageBox.information(self.MainWindow, "Thông báo", "Tính năng Kho hàng đang phát triển!")

    def go_to_dashboard(self):
        print("🔥 ĐÃ BẤM NÚT DASHBOARD TỪ CUSTOMERLIST")

        if self.role == "customer":
            QMessageBox.warning(
                self.MainWindow,
                "Thông báo",
                "🔒 Tính năng này dành cho quản trị viên."
            )
            return

        try:
            from ui.DashboardWindowEx import DashboardWindowEx
            print("✅ IMPORT DashboardWindowEx OK")

            self.dashboard_window = DashboardWindowEx(
                previous_window=self.MainWindow,
                role=self.role,
                current_user=self.current_user
            )
            print("✅ KHỞI TẠO DashboardWindowEx OK")

            self.dashboard_window.show()
            print("✅ SHOW Dashboard OK")

            # tạm thời đừng hide/close gì hết
            # self.MainWindow.hide()

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(
                self.MainWindow,
                "Lỗi",
                f"Không thể mở Dashboard: {str(e)}"
            )

    def setup_table_events(self):
        """Kết nối sự kiện cho bảng và các nút phân trang"""
        # Nút tìm kiếm
        self.btnSearch.clicked.connect(self.process_search)
        self.leSearch.returnPressed.connect(self.process_search)
        self.comboStatus.currentIndexChanged.connect(self.process_search)

        # Phân trang
        self.btnPrev.clicked.connect(self.process_prev_page)
        self.btnNext.clicked.connect(self.process_next_page)
        self.btnPage1.clicked.connect(partial(self.process_go_to_page, 1))
        self.btnPage2.clicked.connect(partial(self.process_go_to_page, 2))
        self.btnPage3.clicked.connect(partial(self.process_go_to_page, 3))
        self.btnPage10.clicked.connect(lambda: self.process_go_to_page(int(self.btnPage10.text())))

        # Page size
        self.comboPageSize.currentIndexChanged.connect(self.process_change_page_size)

        # Double-click vào dòng
        self.tableOrders.cellDoubleClicked.connect(self.process_double_click)

    def setup_filter(self):
        """Thiết lập bộ lọc ban đầu"""
        if self.filter_status:
            status_map = {
                'pending': 1,
                'confirmed': 2,
                'shipping': 3,
                'completed': 4,
                'cancelled': 5
            }
            index = status_map.get(self.filter_status, 0)
            self.comboStatus.setCurrentIndex(index)

    def load_orders(self):
        """Tải danh sách đơn hàng"""
        self.all_orders = self.order_manager.orders

        for order in self.all_orders:
            if not hasattr(order, 'status'):
                order.status = 'pending'

        self.apply_filters()
        self.update_pagination()
        self.display_current_page()

    def apply_filters(self):
        """Áp dụng các bộ lọc"""
        self.filtered_orders = self.all_orders.copy()

        # Lọc theo trạng thái
        status_index = self.comboStatus.currentIndex()
        if status_index > 0:
            status_map = {
                1: 'pending',
                2: 'confirmed',
                3: 'shipping',
                4: 'completed',
                5: 'cancelled'
            }
            status = status_map.get(status_index)
            self.filtered_orders = [
                o for o in self.filtered_orders
                if getattr(o, 'status', 'pending') == status
            ]

        # Lọc theo từ khóa
        keyword = self.leSearch.text().strip().lower()
        if keyword:
            self.filtered_orders = [
                o for o in self.filtered_orders
                if keyword in o.order_id.lower() or
                   keyword in getattr(o, 'customer_name', '').lower() or
                   keyword in getattr(o, 'customer_phone', '').lower()
            ]

    def update_pagination(self):
        """Cập nhật thông tin phân trang"""
        total_items = len(self.filtered_orders)
        self.total_pages = max(1, (total_items + self.page_size - 1) // self.page_size)

        if self.current_page > self.total_pages:
            self.current_page = self.total_pages

        self.lblPageInfo.setText(f"Trang {self.current_page} / {self.total_pages}")
        self.update_page_buttons()

    def update_page_buttons(self):
        """Cập nhật hiển thị các nút trang"""
        self.btnPage1.hide()
        self.btnPage2.hide()
        self.btnPage3.hide()
        self.btnPage10.hide()
        self.labelEllipsis.hide()

        if self.total_pages <= 3:
            for i in range(1, self.total_pages + 1):
                btn = getattr(self, f'btnPage{i}')
                btn.show()
                btn.setText(str(i))
                if i == self.current_page:
                    btn.setStyleSheet("background-color: #e83e8c; color: white; min-width: 40px;")
                else:
                    btn.setStyleSheet(
                        "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
        else:
            self.btnPage1.show()
            self.btnPage1.setText("1")
            self.btnPage2.show()
            self.btnPage2.setText("2")
            self.btnPage3.show()
            self.btnPage3.setText("3")
            self.btnPage10.show()
            self.btnPage10.setText(str(self.total_pages))

            if self.current_page == 1:
                self.btnPage1.setStyleSheet("background-color: #e83e8c; color: white; min-width: 40px;")
                self.btnPage2.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage3.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
            elif self.current_page == 2:
                self.btnPage1.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage2.setStyleSheet("background-color: #e83e8c; color: white; min-width: 40px;")
                self.btnPage3.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
            elif self.current_page == 3:
                self.btnPage1.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage2.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage3.setStyleSheet("background-color: #e83e8c; color: white; min-width: 40px;")
            elif self.current_page == self.total_pages:
                self.btnPage1.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage2.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage3.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage10.setStyleSheet("background-color: #e83e8c; color: white; min-width: 40px;")
            else:
                self.btnPage1.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage2.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage3.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.btnPage10.setStyleSheet(
                    "background-color: transparent; color: #e83e8c; border: 1px solid #e83e8c; min-width: 40px;")
                self.labelEllipsis.show()

    def display_current_page(self):
        """Hiển thị trang hiện tại"""
        start = (self.current_page - 1) * self.page_size
        end = min(start + self.page_size, len(self.filtered_orders))

        self.tableOrders.setRowCount(end - start)

        for i, order in enumerate(self.filtered_orders[start:end]):
            row = i

            # Mã đơn hàng
            self.tableOrders.setItem(row, 0, QTableWidgetItem(order.order_id))

            # Tên khách hàng
            customer_name = getattr(order, 'customer_name', 'N/A')
            name_item = QTableWidgetItem(customer_name)
            name_item.setData(QtCore.Qt.ItemDataRole.UserRole, order)
            self.tableOrders.setItem(row, 1, name_item)

            # Số điện thoại
            customer_phone = getattr(order, 'customer_phone', 'N/A')
            self.tableOrders.setItem(row, 2, QTableWidgetItem(customer_phone))

            # Ngày đặt
            self.tableOrders.setItem(row, 3, QTableWidgetItem(order.date))

            # Tổng tiền
            total_item = QTableWidgetItem(f"{order.total_price:,.0f} VNĐ")
            total_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
            self.tableOrders.setItem(row, 4, total_item)

            # Trạng thái
            status = getattr(order, 'status', 'pending')
            status_text = {
                'pending': '⏳ Chờ xác nhận',
                'confirmed': '✅ Đã xác nhận',
                'shipping': '🚚 Đang giao hàng',
                'completed': '🎉 Hoàn thành',
                'cancelled': '❌ Đã hủy'
            }.get(status, '⏳ Chờ xác nhận')

            status_item = QTableWidgetItem(status_text)
            status_item.setTextAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)

            # Màu sắc cho từng trạng thái
            if status == 'pending':
                status_item.setForeground(QtGui.QColor(255, 193, 7))
            elif status == 'confirmed':
                status_item.setForeground(QtGui.QColor(0, 123, 255))
            elif status == 'shipping':
                status_item.setForeground(QtGui.QColor(23, 162, 184))
            elif status == 'completed':
                status_item.setForeground(QtGui.QColor(40, 167, 69))
            elif status == 'cancelled':
                status_item.setForeground(QtGui.QColor(220, 53, 69))

            self.tableOrders.setItem(row, 5, status_item)

            # Nút xem chi tiết
            btn_view = QPushButton("📋 Xem")
            btn_view.setStyleSheet("""
                QPushButton {
                    background-color: #17a2b8;
                    color: white;
                    border: none;
                    padding: 5px 10px;
                    border-radius: 3px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #138496;
                }
            """)
            btn_view.clicked.connect(partial(self.process_view_order_detail, order))
            self.tableOrders.setCellWidget(row, 6, btn_view)

    def process_double_click(self, row, column):
        """Xử lý double-click vào dòng"""
        try:
            item = self.tableOrders.item(row, 1)
            if item and item.data(QtCore.Qt.ItemDataRole.UserRole):
                order = item.data(QtCore.Qt.ItemDataRole.UserRole)
                self.process_view_order_detail(order)
        except Exception as e:
            print(f"Lỗi double click: {e}")

    def process_view_order_detail(self, order):
        """Xem chi tiết đơn hàng"""
        try:
            from ui.CheckoutWindowEx import CheckoutWindowEx

            self.checkout_window = QtWidgets.QMainWindow()
            self.checkout_ui = CheckoutWindowEx()
            self.checkout_ui.setupUi(
                self.checkout_window,
                order=order,
                current_user=self.current_user
            )
            self.checkout_ui.order_updated.connect(self.process_refresh)
            self.checkout_window.show()
            self.MainWindow.close()

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(
                self.MainWindow,
                "Lỗi",
                f"Không thể mở chi tiết đơn hàng: {str(e)}"
            )

    def update_stats(self):
        """Cập nhật thống kê nhanh"""
        total = len(self.all_orders)
        pending = len([o for o in self.all_orders if getattr(o, 'status', 'pending') == 'pending'])
        shipping = len([o for o in self.all_orders if getattr(o, 'status', 'pending') == 'shipping'])
        completed = len([o for o in self.all_orders if getattr(o, 'status', 'pending') == 'completed'])
        cancelled = len([o for o in self.all_orders if getattr(o, 'status', 'pending') == 'cancelled'])
        revenue = sum(o.total_price for o in self.all_orders if getattr(o, 'status', 'pending') == 'completed')

        # Cập nhật labelStats
        self.labelStats.setText(
            f"<b>Tổng số:</b> {total} đơn | "
            f"<b>Chờ xác nhận:</b> {pending} | "
            f"<b>Đang giao:</b> {shipping}"
        )

        # Cập nhật frameQuickStats
        self.lblTotal.setText(f"📦 Tổng đơn: <b>{total}</b>")
        self.lblPending.setText(f"⏳ Chờ xác nhận: <b style='color: #ffc107;'>{pending}</b>")
        self.lblShipping.setText(f"🚚 Đang giao: <b style='color: #17a2b8;'>{shipping}</b>")
        self.labelCompleted.setText(f"✅ Đã giao: <b style='color: #28a745;'>{completed}</b>")
        self.lblCancel.setText(f"❌ Đã hủy: <b style='color: #dc3545;'>{cancelled}</b>")
        self.lblRevenue.setText(f"💰 Doanh thu: <b>{revenue:,.0f} VNĐ</b>")

    def process_search(self):
        """Tìm kiếm đơn hàng"""
        self.current_page = 1
        self.apply_filters()
        self.update_pagination()
        self.display_current_page()
        self.update_stats()

    def process_prev_page(self):
        """Trang trước"""
        if self.current_page > 1:
            self.current_page -= 1
            self.display_current_page()
            self.update_page_buttons()

    def process_next_page(self):
        """Trang sau"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.display_current_page()
            self.update_page_buttons()

    def process_go_to_page(self, page):
        """Đến trang cụ thể"""
        self.current_page = page
        self.display_current_page()
        self.update_page_buttons()

    def process_change_page_size(self):
        """Thay đổi số lượng hiển thị mỗi trang"""
        sizes = [10, 20, 50]
        self.page_size = sizes[self.comboPageSize.currentIndex()]
        self.current_page = 1
        self.update_pagination()
        self.display_current_page()

    def process_refresh(self):
        """Làm mới dữ liệu"""
        self.order_manager.orders = self.order_manager.load_orders()
        self.load_orders()
        self.update_stats()