import sys
import os
import traceback
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox


def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def main():
    try:
        app = QApplication(sys.argv)

        # Debug info
        base_path = get_base_path()
        print("=" * 60)
        print("IRIS HUB DEBUG MODE")
        print("=" * 60)
        print(f"Frozen mode: {getattr(sys, 'frozen', False)}")
        print(f"Base path: {base_path}")
        print(f"Current dir: {os.getcwd()}")

        # Kiểm tra thư mục data
        data_dir = os.path.join(base_path, "data")
        print(f"\nChecking data directory: {data_dir}")
        print(f"Data dir exists: {os.path.exists(data_dir)}")

        if os.path.exists(data_dir):
            print("\nFiles in data directory:")
            for f in os.listdir(data_dir):
                print(f"  - {f}")

            # Kiểm tra users.json
            users_file = os.path.join(data_dir, "users.json")
            print(f"\nChecking users.json: {users_file}")
            print(f"File exists: {os.path.exists(users_file)}")

            if os.path.exists(users_file):
                try:
                    import json
                    with open(users_file, 'r', encoding='utf-8') as f:
                        users = json.load(f)
                    print(f"✅ Loaded {len(users)} users")
                    for u in users[:3]:
                        print(f"   - {u.get('username')} ({u.get('role')})")
                except Exception as e:
                    print(f"❌ Error reading users.json: {e}")

        print("=" * 60)
        print("Importing modules...")

        # Import module
        from ui.LoginWindowEx import LoginWindowEx
        print("✅ Import LoginWindowEx successful")

        main_window = QMainWindow()
        login_ui = LoginWindowEx()
        login_ui.setupUi(main_window)
        main_window.show()

        print("✅ Application started successfully")
        print("=" * 60)

        sys.exit(app.exec())

    except Exception as e:
        print("=" * 60)
        print("ERROR OCCURRED:")
        print("=" * 60)
        traceback.print_exc()
        print("=" * 60)

        # Hiển thị lỗi chi tiết
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle("Lỗi chi tiết")
        msg.setText(f"Lỗi: {str(e)}\n\nXem console để biết thêm chi tiết")
        msg.exec()


if __name__ == "__main__":
    main()