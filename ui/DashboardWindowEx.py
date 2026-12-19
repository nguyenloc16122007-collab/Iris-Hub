import os
import sys
import re
import json
from datetime import datetime

import pandas as pd
from PyQt6 import QtCore
from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QCursor, QGuiApplication
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QPushButton,
    QFileDialog,
)

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from ui.DashboardWindow import Ui_MainWindow


class DashboardWindowEx(QMainWindow, Ui_MainWindow):
    LOW_STOCK_THRESHOLD = 10

    def __init__(self, previous_window=None, role="staff", current_user="admin"):
        super().__init__()
        self.setupUi(self)

        self.previous_window = previous_window
        self.role = role
        self.current_user = current_user

        self.home_window = None
        self.shopping_window = None
        self.shopping_ui = None
        self.inventory_window = None
        self.inventory_ui = None
        self.customer_window = None
        self.customer_ui = None

        self.products = []
        self.orders = []
        self.figure = None
        self.canvas = None

        self.settings = QSettings("IrisHub", "Dashboard")
        self.setAcceptDrops(True)

        self.setup_navigation()
        self.setup_admin_dashboard()
        self.load_dashboard_stats()
        self.add_import_button()
        self.setup_chart()
        self.chart_data = None

    def clean_money_value(self, value):
        if pd.isna(value):
            return 0

        s = str(value).strip()
        if s == "":
            return 0

        s = s.replace("đ", "").replace("Đ", "").replace(" ", "")
        s = re.sub(r"[^0-9,.\-]", "", s)

        if s == "":
            return 0

        s = s.replace(".", "").replace(",", "")

        try:
            return float(s)
        except Exception:
            return 0

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, "frozen", False):
            return os.path.dirname(sys.executable)
        return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    def setup_navigation(self):
        self.highlight_active_button()

        self.btnTrangChu.clicked.connect(self.go_home)
        self.btnKho.clicked.connect(self.go_inventory)
        self.btnTheoDoi.clicked.connect(self.go_customer_list)

    def setup_admin_dashboard(self):
        self.make_label_clickable(
            self.lblTotal,
            "Tổng sản phẩm",
            self.show_all_products_dialog,
            "Click để xem toàn bộ sản phẩm"
        )
        self.make_label_clickable(
            self.lblSPsaphet,
            "Sản phẩm sắp hết",
            self.show_low_stock_dialog,
            f"Click để xem các sản phẩm có số lượng <= {self.LOW_STOCK_THRESHOLD}"
        )
        self.make_label_clickable(
            self.lblDHHN,
            "Đơn hàng hôm nay",
            self.show_today_orders_dialog,
            "Click để xem danh sách đơn hàng trong ngày"
        )

    def make_label_clickable(self, label, title, callback, tooltip):
        label.setCursor(QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
        label.setToolTip(tooltip)
        label.mousePressEvent = callback

        original_style = label.styleSheet()
        label.setProperty("defaultStyle", original_style)
        label.installEventFilter(self)
        label.setAccessibleName(title)

    def eventFilter(self, obj, event):
        if obj in [self.lblTotal, self.lblSPsaphet, self.lblDHHN]:
            base = obj.property("defaultStyle") or ""
            hover = base + "\nQLabel { border-bottom: 2px solid #f48fb1; }"

            if event.type() == QtCore.QEvent.Type.Enter:
                obj.setStyleSheet(hover)
            elif event.type() == QtCore.QEvent.Type.Leave:
                obj.setStyleSheet(base)

        return super().eventFilter(obj, event)

    def load_json_file(self, file_name):
        base_dir = self.get_base_path()
        file_path = os.path.join(base_dir, "data", file_name)

        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_dashboard_stats(self):
        try:
            self.products = self.load_json_file("products.json")
            self.orders = self.load_json_file("orders.json")

            total_products = len(self.products)
            low_stock_products = [
                p for p in self.products
                if int(p.get("quantity", 0)) <= self.LOW_STOCK_THRESHOLD
            ]

            today_str = datetime.now().strftime("%d/%m/%Y")
            today_orders = [
                o for o in self.orders
                if str(o.get("date", "")).strip() == today_str
            ]

            self.lblTotal.setText(str(total_products))
            self.lblSPsaphet.setText(str(len(low_stock_products)))
            self.lblDHHN.setText(str(len(today_orders)))

            self.lblTotal.setToolTip(
                f"Tổng số sản phẩm hiện có: {total_products}\nClick để xem chi tiết"
            )
            self.lblSPsaphet.setToolTip(
                f"Số sản phẩm có tồn kho <= {self.LOW_STOCK_THRESHOLD}: {len(low_stock_products)}\nClick để xem chi tiết"
            )
            self.lblDHHN.setToolTip(
                f"Số đơn hàng trong ngày {today_str}: {len(today_orders)}\nClick để xem chi tiết và copy"
            )

        except Exception as e:
            QMessageBox.critical(self, "Dashboard Error", f"Không thể tải số liệu dashboard: {str(e)}")

    def highlight_active_button(self):
        normal_style = """
           QPushButton {
               color: pink;
               text-align: left;
               padding: 10px;
               border: none;
           }
           QPushButton:hover {
               background-color: rgba(255,255,255,0.2);
           }
        """

        active_style = """
           QPushButton {
               color: white;
               text-align: left;
               padding: 10px;
               border: none;
               border-radius: 10px;
               background-color: rgba(255,255,255,0.25);
               font-weight: bold;
           }
           QPushButton:hover {
               background-color: rgba(255,255,255,0.3);
           }
        """

        self.btnTrangChu.setStyleSheet(normal_style)
        self.btnTheoDoi.setStyleSheet(normal_style)
        self.btnKho.setStyleSheet(normal_style)
        self.btnDashboard.setStyleSheet(active_style)

    def go_home(self):
        try:
            from ui.HomeWindowEx import HomeWindowEx

            self.home_window = HomeWindowEx(
                role=self.role,
                user_id=None,
                user_name=self.current_user
            )
            self.home_window.show()
            self.close()

        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể mở HomeWindow: {str(e)}")

    def go_inventory(self):
        try:
            from ui.InventoryWindowEx import InventoryWindowEx

            self.inventory_window = QMainWindow()
            self.inventory_window.setWindowTitle("IrisHub - Kho mỹ phẩm")

            self.inventory_ui = InventoryWindowEx()
            self.inventory_ui.setupUi(
                self.inventory_window,
                previous_window=self,
                role=self.role,
                user_name=self.current_user
            )

            self.hide()
            self.inventory_window.show()
            self.inventory_window.destroyed.connect(self.show)

        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể mở InventoryWindow: {str(e)}")

    def go_customer_list(self):
        try:
            from ui.CustomersListWindowsEx import CustomersListWindowsEx

            self.customer_window = QMainWindow()
            self.customer_window.setWindowTitle("IrisHub - Theo dõi đơn hàng")

            self.customer_ui = CustomersListWindowsEx()
            self.customer_ui.setupUi(
                self.customer_window,
                current_user=self.current_user,
                role=self.role
            )

            self.hide()
            self.customer_window.show()
            self.customer_window.destroyed.connect(self.show)

        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể mở CustomersListWindowsEx: {str(e)}")

    def setup_chart(self):
        try:
            base_dir = self.get_base_path()
            default_file = os.path.join(base_dir, "data", "doanh_thu_theo_hang_mau.csv")
            last_file = self.settings.value("last_csv_path", "", str)

            if last_file and os.path.exists(last_file):
                self.load_chart_from_file(last_file)
            elif os.path.exists(default_file):
                self.load_chart_from_file(default_file)
            else:
                self.show_chart_message("Chưa tìm thấy file CSV để vẽ biểu đồ.")
        except Exception as e:
            QMessageBox.critical(self, "Dashboard Error", str(e))

    def load_chart_from_file(self, file_path):
        read_attempts = [
            {"encoding": "cp1258", "sep": ";", "skiprows": 2},
            {"encoding": "utf-8-sig", "sep": ",", "skiprows": 0},
            {"encoding": "utf-8", "sep": ",", "skiprows": 0},
            {"encoding": "utf-8-sig", "sep": ";", "skiprows": 2},
            {"encoding": "utf-8", "sep": ";", "skiprows": 2},
        ]

        last_error = None
        df = None

        for opts in read_attempts:
            try:
                df = pd.read_csv(file_path, **opts)
                df.columns = [str(col).strip() for col in df.columns]
                if "Tháng" in df.columns:
                    break
            except Exception as e:
                last_error = e

        if df is None or "Tháng" not in df.columns:
            raise ValueError(f"Không đọc được file CSV hợp lệ: {last_error}")

        df = df.dropna(axis=0, how="all")
        df = df.dropna(axis=1, how="all")

        df["Tháng"] = df["Tháng"].fillna("").astype(str).str.strip()
        df = df[df["Tháng"].str.match(r"^T\d{1,2}$", na=False)].copy()

        if df.empty:
            raise ValueError("Không có dữ liệu tháng hợp lệ trong file CSV.")

        df["thang_so"] = df["Tháng"].str.extract(r"(\d+)").astype(int)
        df = df.sort_values("thang_so")

        brands = [col for col in df.columns if col not in ["Tháng", "thang_so"]]
        if not brands:
            raise ValueError("CSV không có cột dữ liệu doanh thu.")

        for brand in brands:
            df[brand] = df[brand].apply(self.clean_money_value)

        self.chart_data = df.copy()
        self.settings.setValue("last_csv_path", file_path)

        months = df["Tháng"].tolist()
        x = list(range(len(months)))

        layout = self.frameBieudo.layout()
        if layout is None:
            layout = QVBoxLayout(self.frameBieudo)
            layout.setContentsMargins(12, 12, 12, 12)
            layout.setSpacing(0)
        else:
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()

        self.figure = Figure(figsize=(10, 5), dpi=100)
        self.figure.patch.set_facecolor("white")
        self.canvas = FigureCanvas(self.figure)
        layout.addWidget(self.canvas)

        ax = self.figure.add_subplot(111)
        ax.set_facecolor("white")

        for brand in brands:
            ax.plot(x, df[brand].values, marker="o", linewidth=2, label=str(brand))

        max_value = max(df[brand].max() for brand in brands)

        def money_format(value, pos):
            if max_value >= 1_000_000_000:
                return f"{value / 1_000_000_000:.1f} tỷ"
            elif max_value >= 1_000_000:
                return f"{value / 1_000_000:.1f} triệu"
            elif max_value >= 1_000:
                return f"{value / 1_000:.0f} nghìn"
            return f"{int(value)} đ"

        ax.yaxis.set_major_formatter(FuncFormatter(money_format))
        ax.set_xticks(x)
        ax.set_xticklabels(months, fontsize=10)
        ax.set_title("Doanh thu theo tháng", fontsize=18, fontweight="bold", pad=12)
        ax.set_xlabel("Tháng", fontsize=11)
        ax.set_ylabel("Doanh thu", fontsize=11)
        ax.grid(True, linestyle="--", alpha=0.3)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(title="Hãng", frameon=False, loc="upper left", bbox_to_anchor=(0.02, 0.98))

        self.figure.tight_layout()
        self.canvas.draw()

    def build_dialog(self, title, subtitle=None, width=760, height=500):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.resize(width, height)

        root_layout = QVBoxLayout(dialog)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)

        if subtitle:
            subtitle_label = QLabel(subtitle)
            subtitle_label.setWordWrap(True)
            subtitle_label.setStyleSheet("font-size: 13px; color: #666;")
            root_layout.addWidget(subtitle_label)

        return dialog, root_layout

    def show_all_products_dialog(self, event):
        self.load_dashboard_stats()
        dialog, layout = self.build_dialog(
            "Tổng sản phẩm",
            f"Hiện có {len(self.products)} sản phẩm trong kho."
        )

        list_widget = QListWidget()
        for product in sorted(self.products, key=lambda p: str(p.get("name", "")).lower()):
            name = product.get("name", "Không tên")
            brand = product.get("brand", "-")
            qty = product.get("quantity", 0)
            category = product.get("category", "-")
            list_widget.addItem(f"{name} | {brand} | {category} | Tồn kho: {qty}")

        layout.addWidget(list_widget)
        dialog.exec()

    def show_low_stock_dialog(self, event):
        self.load_dashboard_stats()
        low_stock_products = [
            p for p in self.products
            if int(p.get("quantity", 0)) <= self.LOW_STOCK_THRESHOLD
        ]

        dialog, layout = self.build_dialog(
            "Sản phẩm sắp hết",
            f"Các sản phẩm có tồn kho <= {self.LOW_STOCK_THRESHOLD}."
        )

        list_widget = QListWidget()
        if not low_stock_products:
            list_widget.addItem("Hiện chưa có sản phẩm nào sắp hết.")
        else:
            for product in sorted(low_stock_products, key=lambda p: int(p.get("quantity", 0))):
                name = product.get("name", "Không tên")
                brand = product.get("brand", "-")
                qty = product.get("quantity", 0)
                expiry = product.get("expiry_date", "-")
                list_widget.addItem(f"{name} | {brand} | Tồn kho: {qty} | HSD: {expiry}")

        copy_btn = QPushButton("Copy danh sách")
        copy_btn.clicked.connect(
            lambda: self.copy_listwidget_content(list_widget, success_text="Đã copy danh sách sản phẩm sắp hết.")
        )

        layout.addWidget(list_widget)
        layout.addWidget(copy_btn)
        dialog.exec()

    def show_today_orders_dialog(self, event):
        self.load_dashboard_stats()
        today_str = datetime.now().strftime("%d/%m/%Y")
        today_orders = [
            o for o in self.orders
            if str(o.get("date", "")).strip() == today_str
        ]

        dialog, layout = self.build_dialog(
            "Đơn hàng hôm nay",
            f"Danh sách đơn hàng trong ngày {today_str}. Có thể chọn 1 đơn để copy, hoặc copy toàn bộ."
        )

        list_widget = QListWidget()
        details_box = QTextEdit()
        details_box.setReadOnly(True)
        details_box.setPlaceholderText("Chọn một đơn hàng để xem chi tiết ở đây...")

        for order in today_orders:
            order_id = order.get("order_id", "-")
            customer_name = order.get("customer_name", "-")
            total_price = int(order.get("total_price", 0))
            status = order.get("status", "-")
            item = QListWidgetItem(
                f"{order_id} | {customer_name} | {total_price:,} đ | {status}"
            )
            item.setData(QtCore.Qt.ItemDataRole.UserRole, order)
            list_widget.addItem(item)

        if not today_orders:
            list_widget.addItem("Hôm nay chưa có đơn hàng nào.")

        def on_order_selected():
            current_item = list_widget.currentItem()
            if current_item is None:
                return

            order = current_item.data(QtCore.Qt.ItemDataRole.UserRole)
            if not isinstance(order, dict):
                details_box.setPlainText(current_item.text())
                return

            lines = [
                f"Mã đơn: {order.get('order_id', '-')}",
                f"Khách hàng: {order.get('customer_name', '-')}",
                f"SĐT: {order.get('customer_phone', '-')}",
                f"Email: {order.get('customer_email', '-')}",
                f"Địa chỉ: {order.get('customer_address', '-')}",
                f"Ngày: {order.get('date', '-')}",
                f"Trạng thái: {order.get('status', '-')}",
                f"Tổng tiền: {int(order.get('total_price', 0)):,} đ",
                "",
                "Sản phẩm:"
            ]

            for product in order.get("list_items", []):
                lines.append(
                    f"- Product ID: {product.get('product_id', '-')} | SL: {product.get('quantity', 0)}"
                )

            note = order.get("note", "")
            if note:
                lines.extend(["", f"Ghi chú: {note}"])

            details_box.setPlainText("\n".join(lines))

        def copy_selected_order():
            content = details_box.toPlainText().strip()
            if not content:
                QMessageBox.information(dialog, "Thông báo", "Hãy chọn một đơn hàng trước khi copy.")
                return
            QGuiApplication.clipboard().setText(content)
            QMessageBox.information(dialog, "Thành công", "Đã copy chi tiết đơn hàng.")

        def copy_all_orders():
            if not today_orders:
                QMessageBox.information(dialog, "Thông báo", "Không có đơn hàng nào để copy.")
                return

            chunks = []
            for order in today_orders:
                chunk = [
                    f"Mã đơn: {order.get('order_id', '-')}",
                    f"Khách hàng: {order.get('customer_name', '-')}",
                    f"Ngày: {order.get('date', '-')}",
                    f"Trạng thái: {order.get('status', '-')}",
                    f"Tổng tiền: {int(order.get('total_price', 0)):,} đ",
                ]
                chunks.append("\n".join(chunk))

            QGuiApplication.clipboard().setText("\n\n".join(chunks))
            QMessageBox.information(dialog, "Thành công", "Đã copy toàn bộ danh sách đơn hàng hôm nay.")

        list_widget.itemSelectionChanged.connect(on_order_selected)

        button_row = QHBoxLayout()
        copy_selected_btn = QPushButton("Copy đơn đang chọn")
        copy_all_btn = QPushButton("Copy tất cả")
        refresh_btn = QPushButton("Refresh")

        copy_selected_btn.clicked.connect(copy_selected_order)
        copy_all_btn.clicked.connect(copy_all_orders)
        refresh_btn.clicked.connect(lambda: [dialog.close(), self.show_today_orders_dialog(None)])

        button_row.addWidget(copy_selected_btn)
        button_row.addWidget(copy_all_btn)
        button_row.addWidget(refresh_btn)

        layout.addWidget(list_widget)
        layout.addWidget(details_box)
        layout.addLayout(button_row)
        dialog.exec()

    def copy_listwidget_content(self, list_widget, success_text="Đã copy."):
        lines = []
        for index in range(list_widget.count()):
            lines.append(list_widget.item(index).text())

        if not lines:
            QMessageBox.information(self, "Thông báo", "Không có dữ liệu để copy.")
            return

        QGuiApplication.clipboard().setText("\n".join(lines))
        QMessageBox.information(self, "Thành công", success_text)

    def show_chart_message(self, message):
        layout = self.frameBieudo.layout()
        if layout is None:
            layout = QVBoxLayout(self.frameBieudo)
            layout.setContentsMargins(12, 12, 12, 12)

        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        lbl = QLabel(message)
        lbl.setStyleSheet("color: #9C27B0; font-size: 14px;")
        lbl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)

    def add_import_button(self):
        self.btnImportCSV = QPushButton("Import CSV", self.frame_content)
        self.btnImportCSV.setGeometry(660, 25, 140, 42)

        self.btnImportCSV.setStyleSheet("""
            QPushButton {
                background-color: #EC407A;
                color: white;
                border-radius: 12px;
                font-weight: bold;
                padding: 8px 12px;
            }
            QPushButton:hover {
                background-color: #d81b60;
            }
        """)

        self.btnImportCSV.clicked.connect(self.load_new_csv)

    def load_new_csv(self):
        start_dir = self.settings.value("last_csv_path", "", str)
        if start_dir and os.path.isfile(start_dir):
            start_dir = os.path.dirname(start_dir)
        else:
            start_dir = ""

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file CSV",
            start_dir,
            "CSV Files (*.csv)"
        )

        if file_path:
            try:
                self.load_chart_from_file(file_path)
                QMessageBox.information(self, "Thành công", "Đã load file CSV mới.")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", str(e))

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(".csv"):
                    self.frameBieudo.setStyleSheet("""
                        QFrame {
                            background-color: #fff0f7;
                            border: 2px dashed #EC407A;
                            border-radius: 16px;
                        }
                    """)
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dragLeaveEvent(self, event):
        self.frameBieudo.setStyleSheet("")
        event.accept()

    def dropEvent(self, event):
        self.frameBieudo.setStyleSheet("")

        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.lower().endswith(".csv"):
                try:
                    self.load_chart_from_file(file_path)
                    QMessageBox.information(self, "Thành công", "Đã load CSV bằng drag & drop.")
                except Exception as e:
                    QMessageBox.critical(self, "Lỗi", str(e))
                return

        QMessageBox.warning(self, "Lỗi", "Chỉ chấp nhận file CSV.")