from functools import partial
import os
import sys
import traceback
from PyQt6.QtWidgets import QMainWindow, QTableWidget, QTableWidgetItem, QMessageBox, QHeaderView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush

from ui.InventoryWindow import Ui_MainWindow
from modules.products import Products
from modules.product import Product
from ui.EditProductWindowEx import EditProductWindowEx


class InventoryWindowEx(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.edit_window = None
        self.all_products = []
        self.previous_window = None
        self.main_window = None
        self.products_manager = None
        self.role = "staff"
        self.user_name = "Admin"
        self.user_id = None
        print("InventoryWindowEx __init__ được gọi")

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setupUi(self, MainWindow, previous_window=None, role="staff", user_name="Admin", user_id=None):
        """Ghi đè setupUi - nhận QMainWindow từ bên ngoài"""
        super().setupUi(MainWindow)
        self.main_window = MainWindow
        self.previous_window = previous_window
        self.role = role
        self.user_name = user_name
        self.user_id = user_id

        # SỬA: Dùng get_base_path() để hỗ trợ đóng gói exe
        base_dir = self.get_base_path()

        # Khởi tạo Products manager
        self.products_manager = Products(os.path.join(base_dir, "data", "products.json"))
        self.all_products = self.products_manager.products

        # Thiết lập
        self.setupTable()
        self.loadProductsToTable()
        self.setupSignalAndSlot()

        print("InventoryWindowEx setupUi hoàn tất")
        return self

    def closeEvent(self, event):
        """Xử lý khi đóng cửa sổ Inventory"""
        print("🔙 Đóng Inventory Window")

        if self.previous_window and isinstance(self.previous_window, QMainWindow):
            self.previous_window.show()
        event.accept()

    def showWindow(self):
        """Hiển thị cửa sổ"""
        self.main_window.show()

    def setupSignalAndSlot(self):
        """Kết nối các signal với slot"""
        if hasattr(self, 'btnThemSP'):
            self.btnThemSP.clicked.connect(self.process_open_add_product)

        if hasattr(self, 'btnChange'):
            self.btnChange.clicked.connect(self.process_open_edit_product)

        if hasattr(self, 'btnDelete'):
            self.btnDelete.clicked.connect(self.process_delete_product)

        if hasattr(self, 'leTimSP'):
            self.leTimSP.textChanged.connect(self.process_filter_products)

        if hasattr(self, 'cbLoaida'):
            self.cbLoaida.currentTextChanged.connect(self.process_filter_products)

        if hasattr(self, 'cbDanhmuc'):
            self.cbDanhmuc.currentTextChanged.connect(self.process_filter_products)

        # Kết nối các nút sidebar
        if hasattr(self, 'btnTrangChu'):
            self.btnTrangChu.clicked.connect(self.go_to_home)
            print("✅ Đã kết nối nút Trang chủ")

        if hasattr(self, 'btnDashboard'):
            self.btnDashboard.clicked.connect(self.go_to_dashboard)
            print("✅ Đã kết nối nút Dashboard")

        if hasattr(self, 'btnChiTiet'):
            self.btnChiTiet.clicked.connect(self.go_to_customer_list)
            print("✅ Đã kết nối nút Chi tiết đơn hàng")

        if hasattr(self, 'btnKho'):
            self.btnKho.clicked.connect(self.refresh_inventory)

    def go_to_home(self):
        """Về trang chủ"""
        print("🏠 Về trang chủ từ Inventory")
        from ui.HomeWindowEx import HomeWindowEx

        # Tạo instance HomeWindowEx mới
        self.home_window = HomeWindowEx(
            role=self.role,
            user_id=self.user_id,
            user_name=self.user_name,
            products_manager=self.products_manager
        )

        # Hiển thị HomeWindow
        self.home_window.show()

        # Đóng InventoryWindow
        self.main_window.close()

    def go_to_dashboard(self):
        """Đến Dashboard"""
        print("📊 Đến Dashboard từ Inventory")

        if self.role == "customer":
            QMessageBox.warning(
                self.main_window,
                "Thông báo",
                "🔒 Tính năng này dành cho quản trị viên."
            )
            return

        try:
            from ui.DashboardWindowEx import DashboardWindowEx

            self.dashboard_window = DashboardWindowEx(
                previous_window=None,
                role=self.role,
                current_user=self.user_name
            )
            self.dashboard_window.show()
            self.main_window.close()

        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.warning(
                self.main_window,
                "Lỗi",
                f"Không thể mở Dashboard: {str(e)}"
            )

    def go_to_customer_list(self):
        """Đến danh sách đơn hàng"""
        print("📋 Đến danh sách đơn hàng từ Inventory")
        try:
            from ui.CustomersListWindowsEx import CustomersListWindowsEx
            self.customer_list_window = CustomersListWindowsEx()
            customer_main = QMainWindow()
            self.customer_list_window.setupUi(
                customer_main,
                current_user=self.user_name,
                role=self.role
            )
            customer_main.show()
            self.main_window.close()
        except Exception as e:
            print(f"❌ Lỗi: {e}")
            QMessageBox.information(self.main_window, "Thông báo", "Tính năng đang phát triển!")

    def refresh_inventory(self):
        """Làm mới kho hàng"""
        self.process_refresh_data()

    def setupTable(self):
        """Cấu hình bảng"""
        headers = ["Mã sản phẩm", "Tên sản phẩm", "Loại da", "Số lượng", "Giá", "Trạng thái"]
        self.tableWidget.setColumnCount(len(headers))
        self.tableWidget.setHorizontalHeaderLabels(headers)

        self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tableWidget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tableWidget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tableWidget.setAlternatingRowColors(True)
        self.tableWidget.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)

    def loadProductsToTable(self):
        """Load tất cả sản phẩm vào bảng"""
        self.tableWidget.setRowCount(0)
        self.all_products = self.products_manager.products

        if not self.all_products:
            return

        for row, product in enumerate(self.all_products):
            self.tableWidget.insertRow(row)

            # Xác định trạng thái
            if product.quantity <= 0:
                status = "❌ Hết hàng"
            elif product.quantity < 5:
                status = "⚠️ Sắp hết"
            else:
                status = "✅ Còn hàng"

            # Tạo các item
            item_id = QTableWidgetItem(str(product.id))
            item_name = QTableWidgetItem(product.name)
            item_skin = QTableWidgetItem(product.skin_type)
            item_quantity = QTableWidgetItem(str(product.quantity))
            item_price = QTableWidgetItem(f"{product.price:,.0f} VNĐ")
            item_status = QTableWidgetItem(status)

            # Set alignment
            item_id.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_quantity.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_price.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item_status.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # Thêm vào bảng
            self.tableWidget.setItem(row, 0, item_id)
            self.tableWidget.setItem(row, 1, item_name)
            self.tableWidget.setItem(row, 2, item_skin)
            self.tableWidget.setItem(row, 3, item_quantity)
            self.tableWidget.setItem(row, 4, item_price)
            self.tableWidget.setItem(row, 5, item_status)

            # Tô màu theo số lượng
            if product.quantity == 0:
                for col in range(6):
                    item = self.tableWidget.item(row, col)
                    if item:
                        item.setBackground(QBrush(QColor(255, 200, 200)))
            elif product.quantity < 5:
                for col in range(6):
                    item = self.tableWidget.item(row, col)
                    if item:
                        item.setBackground(QBrush(QColor(255, 255, 200)))

        self.updateWarningMessage()

    def process_filter_products(self):
        """Lọc sản phẩm"""
        keyword = self.leTimSP.text().strip().lower()
        skin_filter = self.cbLoaida.currentText()
        category_filter = self.cbDanhmuc.currentText()

        filtered = self.all_products.copy()

        # Lọc theo loại da
        if skin_filter and skin_filter != "Loại da: Tất cả":
            filtered = [p for p in filtered if p.skin_type == skin_filter]

        # Lọc theo danh mục
        if category_filter and category_filter != "Danh mục: Tất cả":
            filtered = [p for p in filtered if p.category.lower() == category_filter.lower()]

        # Lọc theo từ khóa
        if keyword:
            filtered = [p for p in filtered if keyword in p.name.lower()]

        self.displayFilteredProducts(filtered)

    def displayFilteredProducts(self, products):
        """Hiển thị danh sách sản phẩm đã lọc"""
        self.tableWidget.setRowCount(0)

        if not products:
            return

        for row, product in enumerate(products):
            self.tableWidget.insertRow(row)

            if product.quantity <= 0:
                status = "❌ Hết hàng"
            elif product.quantity < 5:
                status = "⚠️ Sắp hết"
            else:
                status = "✅ Còn hàng"

            item_id = QTableWidgetItem(str(product.id))
            item_name = QTableWidgetItem(product.name)
            item_skin = QTableWidgetItem(product.skin_type)
            item_quantity = QTableWidgetItem(str(product.quantity))
            item_price = QTableWidgetItem(f"{product.price:,.0f} VNĐ")
            item_status = QTableWidgetItem(status)

            item_id.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_quantity.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_price.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item_status.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.tableWidget.setItem(row, 0, item_id)
            self.tableWidget.setItem(row, 1, item_name)
            self.tableWidget.setItem(row, 2, item_skin)
            self.tableWidget.setItem(row, 3, item_quantity)
            self.tableWidget.setItem(row, 4, item_price)
            self.tableWidget.setItem(row, 5, item_status)

            if product.quantity == 0:
                for col in range(6):
                    item = self.tableWidget.item(row, col)
                    if item:
                        item.setBackground(QBrush(QColor(255, 200, 200)))
            elif product.quantity < 5:
                for col in range(6):
                    item = self.tableWidget.item(row, col)
                    if item:
                        item.setBackground(QBrush(QColor(255, 255, 200)))

    def process_refresh_data(self):
        """Refresh dữ liệu"""
        print("🔄 Đang refresh dữ liệu...")
        self.products_manager.products = self.products_manager.load_products()
        self.all_products = self.products_manager.products
        self.loadProductsToTable()
        print(f"✅ Đã refresh, hiện có {len(self.all_products)} sản phẩm")

    def process_open_add_product(self):
        """Mở cửa sổ thêm sản phẩm"""
        try:
            from ui.EditProductWindowEx import EditProductWindowEx

            self.edit_window = EditProductWindowEx()
            self.edit_window.setupUi(
                self.edit_window,
                products_manager=self.products_manager
            )
            # Kết nối signal đóng để refresh
            self.edit_window.destroyed.connect(self.process_refresh_data)
            self.edit_window.show()

        except Exception as e:
            print(f"Lỗi mở cửa sổ thêm: {e}")
            traceback.print_exc()
            QMessageBox.critical(self.main_window, "Lỗi", f"Không thể mở cửa sổ thêm sản phẩm: {str(e)}")

    def process_open_edit_product(self):
        """Mở cửa sổ sửa sản phẩm"""
        try:
            current_row = self.tableWidget.currentRow()
            if current_row < 0:
                QMessageBox.warning(self.main_window, "Chú ý", "Vui lòng chọn sản phẩm cần sửa!")
                return

            product_id = int(self.tableWidget.item(current_row, 0).text())
            product = self.products_manager.find_by_id(product_id)

            if product:
                from ui.EditProductWindowEx import EditProductWindowEx

                self.edit_window = EditProductWindowEx()
                self.edit_window.setupUi(
                    self.edit_window,
                    products_manager=self.products_manager,
                    product=product
                )
                # Kết nối signal đóng để refresh
                self.edit_window.destroyed.connect(self.process_refresh_data)
                self.edit_window.show()

            else:
                QMessageBox.warning(self.main_window, "Lỗi", "Không tìm thấy sản phẩm!")

        except Exception as e:
            print(f"Lỗi mở cửa sổ sửa: {e}")
            traceback.print_exc()
            QMessageBox.critical(self.main_window, "Lỗi", f"Không thể mở cửa sổ sửa sản phẩm: {str(e)}")

    def process_delete_product(self):
        """Xóa sản phẩm"""
        current_row = self.tableWidget.currentRow()
        if current_row < 0:
            QMessageBox.warning(self.main_window, "Chú ý", "Vui lòng chọn sản phẩm cần xóa!")
            return

        product_id = int(self.tableWidget.item(current_row, 0).text())
        product_name = self.tableWidget.item(current_row, 1).text()

        reply = QMessageBox.question(
            self.main_window,
            "Xác nhận xóa",
            f"Bạn có chắc muốn xóa sản phẩm '{product_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.products_manager.remove_product(product_id)
            self.products_manager.save()  # Lưu ngay sau khi xóa
            self.process_refresh_data()
            QMessageBox.information(self.main_window, "Thành công", "Đã xóa sản phẩm!")

    def updateWarningMessage(self):
        """Cập nhật thông báo cảnh báo"""
        if not self.all_products:
            return

        low_stock = [p for p in self.all_products if 0 < p.quantity < 5]
        out_of_stock = [p for p in self.all_products if p.quantity == 0]

        if low_stock:
            first = low_stock[0]
            self.label_15.setText(f"Cảnh báo: {first.name} còn {first.quantity} sản phẩm!")
        elif out_of_stock:
            first = out_of_stock[0]
            self.label_15.setText(f"Cảnh báo: {first.name} đã hết hàng!")
        else:
            self.label_15.setText("Kho hàng đang hoạt động tốt!")