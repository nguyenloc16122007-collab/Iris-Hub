import json
import os
from modules.data_manager import DataManager


class CartManager(DataManager):
    def __init__(self, user_id=None):
        """Khởi tạo CartManager với user_id"""
        super().__init__()  # Gọi init của DataManager
        self.user_id = user_id
        self.cart = []

        # Sử dụng get_data_path của DataManager để có đường dẫn tuyệt đối
        self.cart_file = self.get_data_path("data/user_carts.json")

        print(f"📁 CartManager khởi tạo - File sẽ được lưu tại: {self.cart_file}")
        print(f"📁 File tồn tại: {os.path.exists(self.cart_file)}")

        # Đảm bảo thư mục data tồn tại
        self.ensure_data_dir()

        # Đảm bảo file tồn tại
        self.ensure_cart_file()

        # Load giỏ hàng của user nếu có
        if user_id:
            self.load_cart()
            print(f"📦 Đã load giỏ hàng cho user {user_id}: {len(self.cart)} sản phẩm")

    def ensure_data_dir(self):
        """Đảm bảo thư mục data tồn tại"""
        data_dir = os.path.dirname(self.cart_file)
        if not os.path.exists(data_dir):
            try:
                os.makedirs(data_dir)
                print(f"✅ Đã tạo thư mục: {data_dir}")
            except Exception as e:
                print(f"❌ Lỗi tạo thư mục: {e}")

    def ensure_cart_file(self):
        """Đảm bảo file cart tồn tại"""
        if not os.path.exists(self.cart_file):
            try:
                with open(self.cart_file, 'w', encoding='utf-8') as f:
                    json.dump({}, f, ensure_ascii=False, indent=4)
                print(f"✅ Đã tạo file: {self.cart_file}")
            except Exception as e:
                print(f"❌ Lỗi tạo file: {e}")

    def load_cart(self):
        """Load giỏ hàng của user từ file"""
        if not self.user_id:
            self.cart = []
            return

        try:
            with open(self.cart_file, 'r', encoding='utf-8') as f:
                all_carts = json.load(f)

            # Chuyển user_id thành string để làm key
            user_key = str(self.user_id)

            if user_key in all_carts:
                self.cart = all_carts[user_key]
                print(f"✅ Đã load giỏ hàng cho user {self.user_id}: {len(self.cart)} sản phẩm")
            else:
                self.cart = []
                print(f"🆕 User {self.user_id} chưa có giỏ hàng, tạo mới")

        except FileNotFoundError:
            print(f"⚠️ File {self.cart_file} không tồn tại, tạo giỏ hàng mới")
            self.cart = []
        except json.JSONDecodeError:
            print(f"❌ Lỗi đọc file JSON, tạo giỏ hàng mới")
            self.cart = []
        except Exception as e:
            print(f"❌ Lỗi load giỏ hàng: {e}")
            self.cart = []

    def save_cart(self):
        """Lưu giỏ hàng của user vào file"""
        if not self.user_id:
            print("⚠️ Không thể lưu: user_id = None")
            return False

        try:
            # Đọc tất cả giỏ hàng hiện có
            if os.path.exists(self.cart_file):
                with open(self.cart_file, 'r', encoding='utf-8') as f:
                    all_carts = json.load(f)
            else:
                all_carts = {}

            # Cập nhật giỏ hàng của user
            user_key = str(self.user_id)
            all_carts[user_key] = self.cart

            # Ghi lại file
            with open(self.cart_file, 'w', encoding='utf-8') as f:
                json.dump(all_carts, f, ensure_ascii=False, indent=4)

            print(f"✅ Đã lưu giỏ hàng cho user {self.user_id}: {len(self.cart)} sản phẩm")
            return True

        except Exception as e:
            print(f"❌ Lỗi lưu giỏ hàng: {e}")
            return False

    def add_product(self, product, quantity=1):
        """
        Thêm sản phẩm vào giỏ hàng

        Args:
            product: Đối tượng sản phẩm (có id, name, price, images)
            quantity: Số lượng cần thêm

        Returns:
            bool: True nếu thành công, False nếu thất bại
        """
        if quantity <= 0:
            print(f"⚠️ Số lượng không hợp lệ: {quantity}")
            return False

        # Kiểm tra sản phẩm đã có trong giỏ chưa
        for item in self.cart:
            if item['product_id'] == product.id:
                # Cập nhật số lượng
                item['quantity'] += quantity
                self.save_cart()
                print(f"✅ Đã cập nhật số lượng {product.name}: +{quantity}")
                return True

        # Thêm mới
        self.cart.append({
            'product_id': product.id,
            'quantity': quantity,
            'name': product.name,
            'price': product.price,
            'image': product.images if hasattr(product, 'images') else ''
        })
        self.save_cart()
        print(f"✅ Đã thêm {product.name} vào giỏ hàng (SL: {quantity})")
        return True

    def remove_product(self, product):
        """
        Xóa sản phẩm khỏi giỏ hàng

        Args:
            product: Đối tượng sản phẩm cần xóa

        Returns:
            bool: True nếu xóa thành công, False nếu không tìm thấy
        """
        old_length = len(self.cart)
        self.cart = [item for item in self.cart if item['product_id'] != product.id]

        if len(self.cart) < old_length:
            self.save_cart()
            print(f"✅ Đã xóa {product.name} khỏi giỏ hàng")
            return True
        else:
            print(f"⚠️ Không tìm thấy {product.name} trong giỏ hàng")
            return False

    def update_quantity(self, product_id, new_quantity):
        """
        Cập nhật số lượng sản phẩm

        Args:
            product_id: ID của sản phẩm
            new_quantity: Số lượng mới

        Returns:
            bool: True nếu cập nhật thành công
        """
        for i, item in enumerate(self.cart):
            if item['product_id'] == product_id:
                if new_quantity <= 0:
                    # Xóa sản phẩm nếu số lượng <= 0
                    removed = self.cart.pop(i)
                    self.save_cart()
                    print(f"✅ Đã xóa sản phẩm (SL <= 0): {removed['name']}")
                else:
                    # Cập nhật số lượng mới
                    old_qty = item['quantity']
                    item['quantity'] = new_quantity
                    self.save_cart()
                    print(f"✅ Đã cập nhật số lượng: {item['name']} {old_qty} -> {new_quantity}")
                return True
        return False

    def get_cart(self):
        """Lấy giỏ hàng (dạng raw)"""
        return self.cart

    def get_cart_with_details(self, products_manager):
        """
        Lấy giỏ hàng kèm chi tiết sản phẩm từ products manager

        Args:
            products_manager: Đối tượng ProductsManager để lấy thông tin sản phẩm

        Returns:
            list: Danh sách các dict chứa product và quantity
        """
        cart_with_details = []

        for item in self.cart:
            # Sử dụng find_by_id để lấy thông tin sản phẩm
            product = products_manager.find_by_id(item['product_id'])
            if product:
                cart_with_details.append({
                    'product': product,
                    'quantity': item['quantity']
                })
            else:
                print(f"❌ Không tìm thấy sản phẩm ID: {item['product_id']} - {item.get('name', 'N/A')}")

        return cart_with_details

    def get_product_quantity(self, product):
        """
        Lấy số lượng của sản phẩm trong giỏ

        Args:
            product: Đối tượng sản phẩm

        Returns:
            int: Số lượng trong giỏ (0 nếu không có)
        """
        for item in self.cart:
            if item['product_id'] == product.id:
                return item['quantity']
        return 0

    def clear_cart(self):
        """Xóa toàn bộ giỏ hàng"""
        old_count = len(self.cart)
        self.cart = []
        self.save_cart()
        print(f"✅ Đã xóa toàn bộ giỏ hàng ({old_count} sản phẩm)")
        return True

    def get_total(self, products_manager):
        """
        Tính tổng tiền giỏ hàng

        Args:
            products_manager: Đối tượng ProductsManager để lấy giá sản phẩm

        Returns:
            int: Tổng tiền
        """
        total = 0
        for item in self.cart:
            product = products_manager.find_by_id(item['product_id'])
            if product:
                total += product.price * item['quantity']
        return total

    def get_cart_count(self):
        """Lấy tổng số sản phẩm trong giỏ"""
        return sum(item['quantity'] for item in self.cart)

    def get_cart_summary(self):
        """
        Lấy tóm tắt giỏ hàng

        Returns:
            dict: Thông tin tóm tắt giỏ hàng
        """
        items = []
        for item in self.cart:
            items.append({
                'product_id': item['product_id'],
                'name': item['name'],
                'quantity': item['quantity'],
                'price': item['price'],
                'subtotal': item['price'] * item['quantity']
            })

        return {
            'user_id': self.user_id,
            'items': items,
            'total_items': len(items),
            'total_quantity': self.get_cart_count(),
            'total_value': sum(item['price'] * item['quantity'] for item in self.cart)
        }

    def merge_cart(self, other_cart):
        """
        Gộp giỏ hàng khác vào giỏ hàng hiện tại (dùng khi đăng nhập)

        Args:
            other_cart: Giỏ hàng khác (thường là giỏ hàng tạm thời)

        Returns:
            bool: True nếu gộp thành công
        """
        if not other_cart or not isinstance(other_cart, list):
            return False

        merged = False
        for other_item in other_cart:
            found = False
            for item in self.cart:
                if item['product_id'] == other_item['product_id']:
                    item['quantity'] += other_item['quantity']
                    found = True
                    merged = True
                    break
            if not found:
                self.cart.append(other_item)
                merged = True

        if merged:
            self.save_cart()
            print(f"✅ Đã gộp giỏ hàng: {len(self.cart)} sản phẩm")

        return merged

    def is_empty(self):
        """Kiểm tra giỏ hàng có trống không"""
        return len(self.cart) == 0

    def get_item_count(self):
        """Lấy số lượng mặt hàng (không phải tổng số lượng)"""
        return len(self.cart)

    def has_product(self, product_id):
        """Kiểm tra sản phẩm có trong giỏ không"""
        for item in self.cart:
            if item['product_id'] == product_id:
                return True
        return False

    def get_item(self, product_id):
        """Lấy thông tin một sản phẩm trong giỏ"""
        for item in self.cart:
            if item['product_id'] == product_id:
                return item
        return None

    def to_dict(self):
        """Chuyển giỏ hàng thành dict để lưu"""
        return {
            'user_id': self.user_id,
            'items': self.cart
        }
