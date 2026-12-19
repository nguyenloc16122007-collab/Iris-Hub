from functools import partial
import os
import sys
import shutil
from PyQt6.QtWidgets import QMainWindow, QMessageBox, QInputDialog, QFileDialog
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtGui import QPixmap, QIntValidator

from ui.EditProductWindow import Ui_AddProductWindow
from modules.products import Products
from modules.product import Product
from modules.data_manager import DataManager


class EditProductWindowEx(QMainWindow, Ui_AddProductWindow):
    def __init__(self):
        super().__init__()
        self.product = None
        self.products_manager = None
        self.data_manager = DataManager()
        self.image_path = ""
        self.main_window = None
        print("EditProductWindowEx __init__ được gọi")

    def get_base_path(self):
        """Lấy đường dẫn gốc (hỗ trợ cả khi đóng gói exe)"""
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setupUi(self, MainWindow, products_manager=None, product=None):
        super().setupUi(MainWindow)
        self.main_window = MainWindow
        self.product = product

        # SỬA: Dùng get_base_path() để hỗ trợ đóng gói exe
        base_dir = self.get_base_path()
        self.products_manager = products_manager or Products(os.path.join(base_dir, "data", "products.json"))

        # Fix lỗi ScrollArea
        self.scrollAreaWidgetContents.setGeometry(0, 0, 769, 919)

        # Thiết lập
        self.setupValidators()
        self.loadDataToComboBox()
        self.setDefaultDate()
        self.setupSignals()

        if self.product:
            self.main_window.setWindowTitle("✏️ SỬA SẢN PHẨM")
            self.lblHeader.setText("✏️ SỬA SẢN PHẨM")
            self.loadProductData()
        else:
            self.main_window.setWindowTitle("➕ THÊM SẢN PHẨM MỚI")
            self.lblHeader.setText("🌸 THÊM SẢN PHẨM MỚI")

    def showWindow(self):
        self.main_window.show()

    def setupValidators(self):
        """Thêm validator để chỉ cho phép nhập số"""
        validator = QIntValidator(0, 999999999, self.main_window)
        self.lineEdit.setValidator(validator)

    def setupSignals(self):
        self.btnSave.clicked.connect(self.process_save)
        self.btnCancel.clicked.connect(self.main_window.close)
        self.btnAddBrand.clicked.connect(partial(self.process_add_new_item, self.cboBrand, "thương hiệu"))
        self.btnAddSkinType.clicked.connect(partial(self.process_add_new_item, self.cboSkinType, "loại da"))
        self.btnAddTargetProblem.clicked.connect(partial(self.process_add_new_item, self.cboTargetProblem, "vấn đề da"))
        self.btnAddCategory.clicked.connect(partial(self.process_add_new_item, self.cboCategory, "danh mục"))
        self.btnChooseImage.clicked.connect(self.process_choose_image)
        self.btnClearImage.clicked.connect(self.process_clear_image)

    def loadDataToComboBox(self):
        """Load dữ liệu từ products.json vào các combobox"""
        brands = set()
        skin_types = set()
        target_problems = set()
        categories = set()

        valid_problems = ["Mụn", "Nhạy cảm", "Lão hóa", "Sạm nám", "Thâm mụn", "Khô ráp", "Dầu thừa"]
        common_skin_types = ["Da khô", "Da dầu", "Da hỗn hợp", "Da thường", "Da nhạy cảm", "Mọi loại da"]

        for p in self.products_manager.products:
            if p.brand:
                brands.add(p.brand)
            if p.skin_type:
                skin_types.add(p.skin_type)
            if p.target_problem and p.target_problem in valid_problems:
                target_problems.add(p.target_problem)
            if p.category:
                categories.add(p.category)

        for problem in valid_problems:
            target_problems.add(problem)

        for skin in common_skin_types:
            skin_types.add(skin)

        self.cboBrand.addItems(sorted(brands) if brands else [])
        self.cboSkinType.addItems(sorted(skin_types) if skin_types else common_skin_types)
        self.cboTargetProblem.addItems(sorted(target_problems) if target_problems else valid_problems)
        self.cboCategory.addItems(sorted(categories) if categories else [])

    def loadProductData(self):
        """Load dữ liệu sản phẩm lên form khi edit"""
        if not self.product:
            return

        self.lblProductId.setText(str(self.product.id))
        self.lblProductName.setText(self.product.name)
        self.cboBrand.setCurrentText(self.product.brand)
        self.lineEdit.setText(str(self.product.price))
        self.spinQuantity.setValue(self.product.quantity)
        self.cboSkinType.setCurrentText(self.product.skin_type)

        valid_problems = ["Mụn", "Nhạy cảm", "Lão hóa", "Sạm nám", "Thâm mụn", "Khô ráp", "Dầu thừa"]
        if self.product.target_problem in valid_problems:
            self.cboTargetProblem.setCurrentText(self.product.target_problem)
        else:
            self.cboTargetProblem.setCurrentText("Mụn")

        self.cboCategory.setCurrentText(self.product.category)
        self.txtDescription.setText(self.product.detail)

        # Load hình ảnh - SỬA: Dùng get_base_path() và thêm debug
        if hasattr(self.product, 'images') and self.product.images:
            base_dir = self.get_base_path()
            full_path = os.path.join(base_dir, self.product.images)
            print(f"📷 [EditProduct] Đang load ảnh: {full_path}")
            print(f"📁 File tồn tại: {os.path.exists(full_path)}")
            if os.path.exists(full_path):
                self.image_path = full_path
                self.txtImagePath.setText(os.path.basename(self.product.images))
                self.loadImagePreview(full_path)
            else:
                print(f"❌ [EditProduct] Không tìm thấy ảnh: {full_path}")
                self.lblImagePreview.setText("📷\nKhông tìm thấy ảnh")

        # Set expiry date
        if hasattr(self.product, 'expiry_date'):
            if isinstance(self.product.expiry_date, str):
                date_parts = self.product.expiry_date.split('/')
                if len(date_parts) == 3:
                    day, month, year = map(int, date_parts)
                    self.dateExpiry.setDate(QDate(year, month, day))
            else:
                date_str = self.product.expiry_date.strftime("%d/%m/%Y")
                day, month, year = map(int, date_str.split('/'))
                self.dateExpiry.setDate(QDate(year, month, year))

        # Disable edit product code
        self.lblProductId.setEnabled(False)

    def setDefaultDate(self):
        """Set default date là 1 năm sau"""
        current_date = QDate.currentDate()
        next_year = current_date.addYears(1)
        self.dateExpiry.setDate(next_year)

    def process_add_new_item(self, combobox, title):
        """Thêm item mới vào combobox"""
        new_value, ok = QInputDialog.getText(
            self.main_window,
            f"Thêm {title} mới",
            f"Nhập tên {title} mới:"
        )

        if ok and new_value.strip():
            existing_items = [combobox.itemText(i) for i in range(combobox.count())]
            if new_value not in existing_items:
                combobox.addItem(new_value)
                combobox.setCurrentText(new_value)
            else:
                QMessageBox.information(self.main_window, "Thông báo",
                                        f"{title.capitalize()} này đã có trong danh sách!")

    def process_choose_image(self):
        """Chọn hình ảnh từ máy"""
        file_path, _ = QFileDialog.getOpenFileName(
            self.main_window,
            "Chọn hình ảnh sản phẩm",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif)"
        )

        if file_path:
            file_size = os.path.getsize(file_path) / (1024 * 1024)
            if file_size > 5:
                QMessageBox.warning(self.main_window, "Cảnh báo",
                                    "File ảnh quá lớn! Vui lòng chọn ảnh dưới 5MB.")
                return

            self.image_path = file_path
            self.txtImagePath.setText(os.path.basename(file_path))
            self.loadImagePreview(file_path)

    def loadImagePreview(self, image_path):
        """Hiển thị preview ảnh"""
        print(f"🔍 [EditProduct] Load preview: {image_path}")
        if os.path.exists(image_path):
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(
                    100, 100,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                self.lblImagePreview.setPixmap(scaled_pixmap)
                self.lblImagePreview.setText("")
                print(f"✅ [EditProduct] Load preview thành công")
            else:
                print(f"❌ [EditProduct] Không thể đọc ảnh: {image_path}")
                self.lblImagePreview.setText("📷\nKhông thể đọc ảnh")
        else:
            print(f"❌ [EditProduct] Không tìm thấy file: {image_path}")
            self.lblImagePreview.setText("📷")

    def process_clear_image(self):
        """Xóa ảnh đã chọn"""
        self.image_path = ""
        self.txtImagePath.clear()
        self.lblImagePreview.setText("📷")
        self.lblImagePreview.setPixmap(QPixmap())

    def copyImageToProject(self, source_path):
        """Copy ảnh vào thư mục images/products"""
        if not source_path or not os.path.exists(source_path):
            return ""

        # SỬA: Dùng get_base_path()
        base_dir = self.get_base_path()
        target_dir = os.path.join(base_dir, "images", "products")
        os.makedirs(target_dir, exist_ok=True)

        product_id = self.getCurrentId()
        file_ext = os.path.splitext(source_path)[1]
        new_filename = f"product_{product_id}_{QDate.currentDate().toString('yyyyMMdd')}{file_ext}"
        target_path = os.path.join(target_dir, new_filename)

        try:
            shutil.copy2(source_path, target_path)
            return f"images/products/{new_filename}"
        except Exception as e:
            print(f"Lỗi copy ảnh: {e}")
            return ""

    def getCurrentId(self):
        """Lấy ID hiện tại"""
        if self.product:
            return self.product.id
        return self.getNextId()

    def getNextId(self):
        """Lấy ID tiếp theo"""
        if not self.products_manager.products:
            return 1
        return max(p.id for p in self.products_manager.products) + 1

    def validateInput(self):
        """Kiểm tra dữ liệu nhập vào"""
        if not self.lblProductName.text().strip():
            QMessageBox.warning(self.main_window, "Lỗi", "Vui lòng nhập tên sản phẩm!")
            self.lblProductName.setFocus()
            return False

        if not self.cboBrand.currentText().strip():
            QMessageBox.warning(self.main_window, "Lỗi", "Vui lòng nhập thương hiệu!")
            self.cboBrand.setFocus()
            return False

        price_text = self.lineEdit.text().strip()
        if not price_text:
            QMessageBox.warning(self.main_window, "Lỗi", "Vui lòng nhập giá sản phẩm!")
            self.lineEdit.setFocus()
            return False

        try:
            price = int(price_text)
            if price <= 0:
                QMessageBox.warning(self.main_window, "Lỗi", "Giá sản phẩm phải lớn hơn 0!")
                self.lineEdit.setFocus()
                return False
        except ValueError:
            QMessageBox.warning(self.main_window, "Lỗi", "Giá sản phẩm không hợp lệ!")
            self.lineEdit.setFocus()
            return False

        return True

    def clear_form(self):
        """Xóa form để nhập sản phẩm mới"""
        self.lblProductName.clear()
        self.cboBrand.setCurrentIndex(0)
        self.lineEdit.clear()
        self.spinQuantity.setValue(0)
        self.cboSkinType.setCurrentIndex(0)
        self.cboTargetProblem.setCurrentIndex(0)
        self.cboCategory.setCurrentIndex(0)
        self.txtDescription.clear()
        self.image_path = ""
        self.txtImagePath.clear()
        self.lblImagePreview.setText("📷")
        self.lblImagePreview.setPixmap(QPixmap())
        self.setDefaultDate()
        self.lblProductId.setText("(Auto)")

    def process_save(self):
        """Lưu sản phẩm"""
        if not self.validateInput():
            return

        price = int(self.lineEdit.text().strip())

        # Xử lý đường dẫn ảnh
        image_relative_path = ""
        if self.image_path:
            image_relative_path = self.copyImageToProject(self.image_path)
        elif self.product and hasattr(self.product, 'images'):
            image_relative_path = self.product.images

        if self.product:
            # CẬP NHẬT TRỰC TIẾP sản phẩm hiện tại
            print(f"✏️ Đang cập nhật sản phẩm ID: {self.product.id}")

            self.product.name = self.lblProductName.text().strip()
            self.product.brand = self.cboBrand.currentText().strip()
            self.product.price = price
            self.product.quantity = self.spinQuantity.value()
            self.product.skin_type = self.cboSkinType.currentText().strip() or "Mọi loại da"
            self.product.target_problem = self.cboTargetProblem.currentText().strip() or "Chăm sóc da"
            self.product.category = self.cboCategory.currentText().strip().lower() or "skincare"
            self.product.detail = self.txtDescription.toPlainText().strip()

            if image_relative_path:
                self.product.images = image_relative_path

            self.product.expiry_date = self.dateExpiry.date().toString("dd/MM/yyyy")

            print(f"✅ Đã cập nhật: {self.product.name}")

        else:
            # THÊM SẢN PHẨM MỚI
            product_data = {
                'id': self.getNextId(),
                'name': self.lblProductName.text().strip(),
                'brand': self.cboBrand.currentText().strip(),
                'price': price,
                'quantity': self.spinQuantity.value(),
                'skin_type': self.cboSkinType.currentText().strip() or "Mọi loại da",
                'target_problem': self.cboTargetProblem.currentText().strip() or "Chăm sóc da",
                'category': self.cboCategory.currentText().strip().lower() or "skincare",
                'detail': self.txtDescription.toPlainText().strip(),
                'images': image_relative_path,
                'expiry_date': self.dateExpiry.date().toString("dd/MM/yyyy")
            }

            new_product = Product(**product_data)
            self.products_manager.add_product(new_product)
            print(f"➕ Đã thêm sản phẩm mới ID: {new_product.id}")

        # LƯU VÀO FILE
        try:
            print(f"💾 Đang lưu vào file...")
            self.products_manager.save()
            print(f"✅ Đã lưu thành công!")
        except Exception as e:
            print(f"❌ Lỗi khi lưu: {e}")
            import traceback
            traceback.print_exc()

        if self.product:
            QMessageBox.information(self.main_window, "Thành công", "Cập nhật sản phẩm thành công!")
            self.main_window.close()
        else:
            QMessageBox.information(self.main_window, "Thành công", "Thêm sản phẩm thành công!")
            self.clear_form()