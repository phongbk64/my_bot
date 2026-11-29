# Kiểm chứng hiệu chuẩn cảnh 11

Chạy ngày 29/11/2026 trên Ubuntu 24.04 amd64, ROS 2 Jazzy.

File ROS 1 tải hoàn tất được chuyển từ Downloads vào `calib_data/11.bag`.
Bản gốc 528.647.639 byte được giữ lại. SHA256:

```
1479a81231c8884aaa83e1bee70e2f4020abafa2744d787a1838be1a5c6849b5
```

Chuyển bằng rosbags 0.11.11, `--dst-storage sqlite3 --dst-version 9 --dst-typestore ros2_jazzy`.
Rosbag2 có 15.158 bản tin trong 65,848736909 giây: 658 LiDAR PointCloud2,
664 ảnh nén, 13.171 IMU và 665 bản tin phụ. Topic hiệu chuẩn là `/livox/lidar`.
Đã đọc 13.159.968 điểm. Node tìm được bốn tâm ở mỗi cảm biến.

Nội chuẩn lấy từ `camera_pinhole.yaml` của bộ dữ liệu, độ phân giải 1440 × 1080.
Không đưa `Rcl` hoặc `Pcl` tham chiếu vào quá trình giải. Cấu hình thực tế nằm
trong `effective_params.yaml`; đây là dấu vết lần chạy trên máy gốc, không phải
cấu hình di động cho máy mới. Dùng `./calib configure` để tạo đường dẫn trên máy mới.

Marker dùng cạnh 0,16 m theo ghi chú dữ liệu mẫu và tỷ lệ quan sát trên ảnh.
Khoảng cách marker/tâm lỗ và bán kính dùng cấu hình mẫu gốc; chưa đo trực tiếp tấm bảng.
Bounds LiDAR: x từ 1,5 đến 3,5 m; y từ −1,5 đến 1,5 m; z từ −1 đến 1,5 m.

## Kết quả

```
Rcl = [-0.029028 -0.999567  0.004722
        0.007385 -0.004938 -0.999961
        0.999552 -0.028992  0.007525]
Pcl = [-0.004001, -0.065187, -0.054681] m
```

| Phép kiểm tra | Kết quả |
|---|---:|
| RMSE khớp bốn tâm | 1,483727 mm |
| Góc lệch so ngoại chuẩn tham chiếu | 0,297756 độ |
| Độ dài chênh Pcl | 87,091838 mm |
| Chênh Pcl theo trục camera | −56,449402; −63,548615; −18,974371 mm |
| Trong ngưỡng ví dụ 1 độ và 20 mm | **Không** |

Góc được tính sau khi chiếu hai ma trận đã làm tròn về SO3 bằng SVD.
RMSE nếu dùng trực tiếp ngoại chuẩn tham chiếu lên cùng bốn cặp tâm là khoảng
84,64 mm; RMSE ngoại chuẩn mới khoảng 1,484 mm. Đây là so sánh trên các tâm
đã đo trong một cảnh, không chứng minh độ chính xác ngoại chuẩn tuyệt đối.

Chưa có bằng chứng độc lập rằng ngoại chuẩn tham chiếu là ground truth của
cùng lần lắp. Một cảnh không đủ để xác nhận độ ổn định trên nhiều vị trí.
Cần thêm dữ liệu độc lập và kiểm tra kích thước bảng, nội chuẩn, thời điểm
ảnh và quy ước hệ tọa độ trước khi dùng kết quả cho vận hành.
Không điều chỉnh tham số chỉ để ép kết quả khớp tham chiếu.

`projection_comparison.png`: tâm LiDAR chiếu vào ảnh với ngoại chuẩn mới
(màu xanh) và tham chiếu (màu tím). `qr_detect.png`: marker/tâm camera phát hiện.
`comparison.json` chứa toàn bộ số liệu. `run.log` và `calibration_metrics.yaml`
lưu kết quả thực thi. Bag lớn và point cloud màu không đưa vào Git history.

## Kiểm tra thêm cặp ảnh

Đã trích ảnh đầu của chính bag (`/left_camera/image/compressed`) và chạy lại.
Các tâm marker trong ảnh tải riêng so với ảnh trích lệch dưới khoảng một pixel.
Sai số khớp tâm của lần dùng ảnh trích là khoảng 1,484 mm; kiểm tra này không
chỉ ra việc dùng nhầm cảnh làm nguyên nhân duy nhất của độ lệch tham chiếu.
Đây vẫn chỉ là kiểm tra cùng một cảnh, không thay cho bộ ba cảnh độc lập.
