from PyQt6.QtWidgets import QApplication, QMainWindow

from ui.CheckoutWindowEx import CheckoutWindowEx
from ui.CustomersListWindowsEx import CustomersListWindowsEx
from ui.HomeWindowEx import HomeWindowEx
from ui.InventoryWindowEx import InventoryWindowEx
from ui.LoginWindowEx import LoginWindowEx
from ui.ShoppingWindowEx import ShoppingWindowEx

app = QApplication([])
main_window = QMainWindow()
gui = LoginWindowEx()
gui.setupUi(main_window)  # Sẽ tự động khởi tạo các components
gui.showWindow()
app.exec()