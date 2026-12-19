import os
import sys
import re
import json
from modules.data_manager import DataManager
from modules.user import User


class Users(DataManager):
    def __init__(self, file_path):
        super().__init__()
        self.relative_path = file_path
        self.file_path = self.get_data_path(file_path)
        self.users = self.load_data(file_path, User)

    def load_users(self):
        """Load users từ file"""
        self.users = self.load_data(self.relative_path, User)
        return self.users

    def save_users(self):
        """Lưu users vào file"""
        self.save_data(self.relative_path, self.users)

    def generate_id(self):
        """Tạo ID mới cho user"""
        if len(self.users) == 0:
            return 1
        return max(user.id for user in self.users) + 1

    def validate_email(self, email):
        """Kiểm tra email hợp lệ"""
        pattern = r'^[\w\.-]+@gmail\.com$'
        return re.match(pattern, email)

    def find_by_email(self, email):
        """Tìm user theo email"""
        for user in self.users:
            if user.email == email:
                return user
        return None

    def find_by_username(self, username):
        """Tìm user theo username"""
        for user in self.users:
            if user.username == username:
                return user
        return None

    def find_by_id(self, user_id):
        """Tìm user theo ID"""
        for user in self.users:
            if user.id == user_id:
                return user
        return None

    def add_user(self, user):
        """Thêm user mới"""
        self.users.append(user)
        self.save_users()

    def update_user(self, user_id, **kwargs):
        """Cập nhật thông tin user"""
        user = self.find_by_id(user_id)
        if user:
            for key, value in kwargs.items():
                if hasattr(user, key):
                    setattr(user, key, value)
            self.save_users()

    def login(self, username, password):
        """Đăng nhập"""
        for user in self.users:
            if user.username == username and user.password == password:
                return user
        return None

    def load_data(self, file_path, cls):
        """Override load_data để xử lý lỗi"""
        full_path = self.get_data_path(file_path)

        if not os.path.isfile(full_path):
            return []

        try:
            with open(full_path, "r", encoding="utf-8") as f:
                data_list = json.load(f)

            # Nếu data_list là dict (trường hợp remember.json cũ) thì chuyển thành list
            if isinstance(data_list, dict):
                return [cls(**data_list)] if data_list else []

            # Nếu là list thì xử lý bình thường
            return [cls(**data) for data in data_list]

        except json.JSONDecodeError:
            # File rỗng hoặc không hợp lệ
            print(f"File {file_path} không hợp lệ, tạo mới...")
            return []
        except TypeError as e:
            print(f"Lỗi đọc file {file_path}: {e}")
            return []
        except Exception as e:
            print(f"Lỗi không xác định khi đọc file {file_path}: {e}")
            return []