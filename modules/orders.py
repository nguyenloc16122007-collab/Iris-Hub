import os
import sys
from datetime import datetime
from modules.data_manager import DataManager
from modules.order import Order
from modules.products import Products


class OrderManager(DataManager):
    def __init__(self, order_file, product_file, user_file):
        super().__init__()
        self.order_relative = order_file
        self.product_relative = product_file
        self.user_relative = user_file
        self.relative_path = order_file

        self.order_file = self.get_data_path(order_file)
        self.product_file = self.get_data_path(product_file)
        self.user_file = self.get_data_path(user_file)

        self.orders = self.load_orders()
        self.products = Products(product_file)

    def load_orders(self):
        """Load orders từ file"""
        try:
            return self.load_data(self.relative_path, Order)
        except Exception as e:
            print(f"Lỗi load orders: {e}")
            return []

    def save_orders(self):
        """Lưu orders vào file"""
        try:
            print(f"📦 Đang lưu {len(self.orders)} đơn hàng...")

            # Chuyển đổi orders thành dict trước khi lưu
            orders_data = []
            for order in self.orders:
                order_dict = {
                    'order_id': order.order_id,
                    'customer_id': order.customer_id,
                    'customer_name': order.customer_name,
                    'customer_phone': order.customer_phone,
                    'customer_email': order.customer_email,
                    'customer_address': order.customer_address,
                    'list_items': order.list_items,
                    'total_price': order.total_price,
                    'date': order.date,
                    'status': order.status,
                    'note': order.note
                }
                orders_data.append(order_dict)

            self.save_data(self.relative_path, orders_data)
            print("✅ Lưu orders thành công!")
            return True
        except Exception as e:
            print(f"❌ Lỗi lưu orders: {e}")
            return False

    def create_order(self, order_id, customer_id, customer_name, customer_phone,
                     customer_email, customer_address, list_items, note=""):
        """Tạo đơn hàng mới với đầy đủ thông tin khách hàng"""
        # Tính tổng tiền
        total = 0
        for item in list_items:
            product = self.products.find_by_id(item["product_id"])
            if not product:
                raise ValueError(f"Sản phẩm ID {item['product_id']} không tồn tại")
            total += product.price * item["quantity"]

        # Trừ kho
        for item in list_items:
            product = self.products.find_by_id(item["product_id"])
            if product.quantity < item["quantity"]:
                raise ValueError(f"Sản phẩm {product.name} không đủ hàng")
            product.quantity -= item["quantity"]
        self.products.save()

        # Tạo đơn hàng với đầy đủ thông tin
        order = Order(
            order_id=order_id,
            customer_id=customer_id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email,
            customer_address=customer_address,
            list_items=list_items,
            total_price=total,
            date=datetime.now().strftime("%d/%m/%Y"),
            status="pending",
            note=note
        )

        self.orders.append(order)
        success = self.save_orders()
        if success:
            print(f"✅ Đã tạo đơn hàng {order_id}")
            return order
        else:
            raise Exception("Không thể lưu đơn hàng")

    def update_order_status(self, order_id, new_status):
        """Cập nhật trạng thái đơn hàng"""
        for i, order in enumerate(self.orders):
            if order.order_id == order_id:
                old_status = order.status
                self.orders[i].status = new_status
                success = self.save_orders()
                if success:
                    print(f"✅ Đã cập nhật order {order_id}: {old_status} -> {new_status}")
                    return True
                else:
                    print(f"❌ Lỗi khi lưu order {order_id}")
                    self.orders[i].status = old_status  # Khôi phục nếu lỗi
                    return False
        print(f"❌ Không tìm thấy order {order_id}")
        return False

    def get_order_by_id(self, order_id):
        for order in self.orders:
            if order.order_id == order_id:
                return order
        return None

    def get_all_orders(self):
        return self.orders

    def get_orders_by_customer(self, customer_id):
        return [o for o in self.orders if o.customer_id == customer_id]

    def get_orders_by_customer_id(self, customer_id):
        return [order for order in self.orders if order.customer_id == customer_id]

    def update_order_info(self, order_id, customer_name=None, customer_phone=None,
                          customer_email=None, customer_address=None, note=None):
        for order in self.orders:
            if order.order_id == order_id:
                if order.status != "pending":
                    raise ValueError("Chỉ được sửa đơn hàng khi đơn đang ở trạng thái pending")

                if customer_name is not None:
                    order.customer_name = customer_name
                if customer_phone is not None:
                    order.customer_phone = customer_phone
                if customer_email is not None:
                    order.customer_email = customer_email
                if customer_address is not None:
                    order.customer_address = customer_address
                if note is not None:
                    order.note = note

                return self.save_orders()

        raise ValueError("Không tìm thấy đơn hàng")

    def cancel_order(self, order_id):
        for order in self.orders:
            if order.order_id == order_id:
                if order.status != "pending":
                    raise ValueError("Chỉ được hủy đơn khi đơn đang ở trạng thái pending")

                order.status = "cancelled"

                for item in order.list_items:
                    product = self.products.find_by_id(item["product_id"])
                    if product:
                        product.quantity += item["quantity"]

                self.products.save()
                return self.save_orders()

        raise ValueError("Không tìm thấy đơn hàng")

    def get_orders_by_customer_email(self, email):
        return [order for order in self.orders if order.customer_email == email]
