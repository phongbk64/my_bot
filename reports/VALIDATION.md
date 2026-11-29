# Kiểm chứng bản bàn giao ngày 29 tháng 11 năm 2026

Mã hiệu chuẩn và bộ cài đã vượt qua quy trình tự động trên GitHub Actions,
runner Ubuntu 24.04 amd64. Bao gồm cài dependency từ apt, build bằng colcon,
chạy các kiểm thử hồi quy, kiểm tra môi trường và chạy hiệu chuẩn demo từ đầu
đến cuối với phép biến đổi biết trước.

- CI run: https://github.com/phongbk64/my_bot/actions/runs/46266414478
- Commit mã hiệu chuẩn được CI kiểm tra: `ebd164dc0f84018482e46276e0becda204028101`.
- Bổ sung mẫu in và tài liệu: `31fc5c48c3d318bd92fa6593a94ad3161a0f5d5c`;
  mã hiệu chuẩn và bộ cài không đổi. Đã render bốn SVG và giải mã đúng ID
  1, 2, 3, 4 bằng OpenCV. Mẫu 0,16 m có cạnh đen 160 mm trên trang SVG 200 mm.
- Đã clone lại từ GitHub sang thư mục mới, đối chiếu SHA của toàn bộ 65 file
  ở lần xuất bản đầu; build, kiểm thử và demo đạt. Đã pull bản hướng dẫn và
  mẫu in bổ sung; chạy tạo SVG và kiểm tra môi trường thành công.
- Colcon báo 0 errors, 0 failures. Các kiểm tra gồm đọc SQLite3/MCAP,
  Livox CDR, xử lý NaN, dữ liệu không hợp lệ, phép biến đổi nhiều cảnh biết
  trước, tải thông số camera và so sánh ngoại chuẩn.
- Demo có RMSE tâm khoảng 0,583 mm, nằm trong ngưỡng demo 0,2 độ và 10 mm.
- Công cụ chuyển ROS 1 sang ROS 2 đã chạy trên bag thật và một bag thử
  PointCloud2 nhỏ; bản ROS 2 được đọc lại thành công. Công cụ trích ảnh nén
  đã chạy trên bag thật.
- Tài liệu PDF/Word 12 trang đã được render và kiểm tra từng trang. File ZIP
  nguồn đã được kiểm tra CRC; gói dữ liệu riêng đã kiểm tra gzip.

Kết quả dữ liệu thật cảnh 11 nằm trong `reports/scene11/`. Kết quả đó **chưa
khớp tham chiếu về tịnh tiến**: khoảng 8,71 cm, mặc dù RMSE khớp tâm khoảng
1,484 mm. Không coi RMSE nhỏ là bằng chứng đủ về độ chính xác tuyệt đối.

Giới hạn kiểm chứng: chưa chạy trên phần cứng ARM64 hoặc một bộ cảm biến
mới khác; driver thu dữ liệu phụ thuộc nhà sản xuất. Dùng Ubuntu 24.04 và
build lại trên kiến trúc đích. Không thay thế nội chuẩn hoặc số đo bảng thật
bằng dữ liệu mẫu. Open3D tương tác là tùy chọn và không thuộc đường chạy demo.
