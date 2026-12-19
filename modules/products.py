import os
import sys
from modules.product import Product
from modules.data_manager import DataManager


class Products(DataManager):
    def __init__(self, product_file):
        super().__init__()
        self.relative_path = product_file
        self.file_path = self.get_data_path(product_file)
        self.products = self.load_data(product_file, Product)

    def get_all_products(self):
        return self.products

    def find_by_id(self, product_id):
        for product in self.products:
            if product.id == product_id:
                return product
        return None

    def find_by_name(self, keyword):
        keyword = keyword.lower()
        return [p for p in self.products if keyword in p.name.lower()]

    def filter_by_category(self, category):
        category = category.lower()
        return [p for p in self.products if p.category == category]

    def search_for_customer(self, category=None, budget=None,
                           skin_type=None, target_problem=None,
                           sort_by_price=True):
        result = []
        for product in self.products:
            if product.quantity <= 0:
                continue
            if category and product.category != category.lower():
                continue
            if budget and product.price > budget:
                continue
            if skin_type and skin_type.lower() not in product.skin_type.lower():
                continue
            if target_problem and target_problem.lower() not in product.target_problem.lower():
                continue
            result.append(product)

        if sort_by_price:
            result.sort(key=lambda x: x.price)
        return result

    def get_all(self):
        return self.products

    def add_product(self, product):
        """Thêm sản phẩm mới"""
        self.products.append(product)

    def remove_product(self, product_id):
        """Xóa sản phẩm theo ID"""
        self.products = [p for p in self.products if p.id != product_id]

    def load_products(self):
        """Load sản phẩm từ file"""
        self.products = self.load_data(self.relative_path, Product)
        return self.products

    def save(self):
        """Lưu dữ liệu vào file"""
        try:
            print(f"💾 Đang lưu {len(self.products)} sản phẩm vào {self.relative_path}...")
            self.save_data(self.relative_path, self.products)
            print(f"✅ Đã lưu thành công!")
            return True
        except Exception as e:
            print(f"❌ Lỗi khi lưu: {e}")
            import traceback
            traceback.print_exc()
            return False