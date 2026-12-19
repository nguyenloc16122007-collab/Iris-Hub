import os
import sys
from datetime import datetime
from modules.product import Product
from modules.data_manager import DataManager


class InventoryManager(DataManager):
    def __init__(self, file_path):
        super().__init__()
        self.relative_path = file_path
        self.file_path = self.get_data_path(file_path)
        self.products = self.load_data(file_path, Product)

    def save(self):
        self.save_data(self.relative_path, self.products)

    def get_product_by_id(self, product_id):
        for p in self.products:
            if p.id == product_id:
                return p
        return None

    def add_product(self, product):
        self.products.append(product)
        self.save()

    def remove_product(self, product_id):
        self.products = [p for p in self.products if p.id != product_id]
        self.save()

    def update_product(self, product_id, **kwargs):
        product = self.get_product_by_id(product_id)
        if product:
            for key, value in kwargs.items():
                if hasattr(product, key):
                    setattr(product, key, value)
            self.save()

    def reduce_stock(self, product_id, quantity):
        product = self.get_product_by_id(product_id)
        if product:
            if product.quantity >= quantity:
                product.quantity -= quantity
                self.save()
            else:
                raise ValueError("Không đủ hàng trong kho")

    def check_stock_warning(self, threshold=5):
        return [p for p in self.products if p.quantity < threshold]

    def check_expiry(self, days_before=30):
        today = datetime.today()
        warning = []
        for p in self.products:
            if isinstance(p.expiry_date, str):
                expiry = datetime.strptime(p.expiry_date, "%d/%m/%Y")
            else:
                expiry = p.expiry_date
            diff = (expiry - today).days
            if 0 <= diff <= days_before:
                warning.append(p)
        return warning