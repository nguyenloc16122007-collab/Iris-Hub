# IrisHub – Beauty Consultant

Ứng dụng desktop tư vấn và bán mỹ phẩm. Bản demo của [đồ án nhóm IrisHub](https://github.com/anhhqk25411-droid/IrisHub-BeautyConsultant) sử dụng Python, PyQt6, SQLite và JSON. Bản này được tạo từ ZIP, không bao gồm lịch sử commit của nhóm.

| Vai trò | Chức năng |
| --- | --- |
| Khách hàng | Tìm sản phẩm, hỏi chatbot, quản lý giỏ hàng, đặt và theo dõi đơn |
| Nhân viên | Xử lý đơn, quản lý khách hàng và tồn kho, xem dashboard |

Dashboard đánh dấu các sản phẩm còn tối đa 10 đơn vị. Chatbot hỗ trợ tư vấn chăm sóc da, tìm sản phẩm, tra cứu ưu đãi và hỗ trợ sau mua.

## Chạy thử trên Windows

Tải ZIP, giải nén và mở PowerShell trong thư mục chứa main.py.

~~~powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
~~~

Chọn đúng vai trò và đăng nhập bằng tên customer hoặc staff với mật khẩu demo chung Demo411!

## Dữ liệu và giới hạn

Bản demo có 20 sản phẩm, hai tài khoản giả lập và không có đơn hàng ban đầu. Biểu đồ doanh thu dùng CSV mẫu. Một số màn hình đọc JSON trong khi chatbot dùng cả SQLite nên dữ liệu có thể khác nhau sau khi chỉnh sửa.

Để thử gửi email, cấu hình IRIS_EMAIL và IRIS_APP_PASSWORD trong môi trường cục bộ trước khi chạy. Không đưa thông tin đăng nhập vào mã nguồn.

Chỉ dùng dữ liệu giả lập. Dự án lưu mật khẩu cục bộ dạng văn bản và chưa phù hợp để triển khai cho người dùng thật. Không đẩy các tệp dữ liệu đã chứa thông tin cá nhân lên GitHub.
