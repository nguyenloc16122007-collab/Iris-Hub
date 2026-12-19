import json
import os
import sys
from datetime import date, datetime


class DataManager:
    def __init__(self):
        # Xử lý đường dẫn khi đóng gói exe
        if getattr(sys, 'frozen', False):
            # Chạy từ file .exe
            self.base_dir = os.path.dirname(sys.executable)
        else:
            # Chạy từ source code
            self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def get_data_path(self, relative_path):
        """Lấy đường dẫn tuyệt đối đến file data"""
        return os.path.join(self.base_dir, relative_path)

    def get_image_path(self, image_path):
        """
        Lấy đường dẫn tuyệt đối đến file ảnh
        Hỗ trợ cả khi chạy source code và khi đóng gói exe
        """
        # Nếu đường dẫn đã có images/ ở đầu
        if image_path.startswith('images/'):
            return os.path.join(self.base_dir, image_path)
        # Nếu chỉ có tên file, thêm images/ vào
        return os.path.join(self.base_dir, 'images', image_path)

    def check_image_exists(self, image_path):
        """Kiểm tra file ảnh có tồn tại không"""
        full_path = self.get_image_path(image_path)
        return os.path.exists(full_path)

    def json_serial(self, obj):
        """Xử lý serialize các đối tượng đặc biệt"""
        if isinstance(obj, (date, datetime)):
            return obj.strftime("%d/%m/%Y")
        raise TypeError(f"Type {type(obj)} not serializable")

    def load_data(self, file_path, cls):
        """Load dữ liệu từ file JSON"""
        full_path = self.get_data_path(file_path)
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if cls:
                    return [cls(**item) if isinstance(item, dict) else item for item in data]
                return data
        except FileNotFoundError:
            print(f"Không tìm thấy file: {full_path}")
            return []
        except json.JSONDecodeError:
            print(f"Lỗi định dạng JSON trong file: {full_path}")
            return []
        except Exception as e:
            print(f"Lỗi đọc file {full_path}: {e}")
            return []

    def save_data(self, file_path, data):
        """Lưu dữ liệu vào file JSON"""
        full_path = self.get_data_path(file_path)

        # Đảm bảo thư mục tồn tại
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        try:
            print(f"💾 Đang lưu {len(data)} items vào {file_path}...")

            # Chuyển đổi objects thành dict
            data_to_save = []
            for item in data:
                if hasattr(item, '__dict__'):
                    # Chuyển object thành dict
                    item_dict = item.__dict__.copy()

                    # Xử lý expiry_date nếu là date object
                    if 'expiry_date' in item_dict and hasattr(item_dict['expiry_date'], 'strftime'):
                        item_dict['expiry_date'] = item_dict['expiry_date'].strftime("%d/%m/%Y")

                    data_to_save.append(item_dict)
                else:
                    data_to_save.append(item)

            with open(full_path, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, ensure_ascii=False, indent=4, default=self.json_serial)

            print(f"✅ Đã lưu {len(data_to_save)} items vào {full_path}")
            return True
        except Exception as e:
            print(f"❌ Lỗi lưu file {full_path}: {e}")
            import traceback
            traceback.print_exc()
            return False