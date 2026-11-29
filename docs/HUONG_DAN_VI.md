# Hướng dẫn hiệu chuẩn camera và LiDAR với FAST Calib ROS 2 Jazzy

Tài liệu bàn giao cho người bắt đầu • Phiên bản 0.2.0 • Ngày 29 tháng 11 năm 2026

Tài liệu giúp bạn cài phần mềm trên Ubuntu mới, kiểm tra bằng demo, chuẩn bị bảng và dữ liệu của thiết bị, chạy hiệu chuẩn và đánh giá kết quả. Sản phẩm cuối cùng là ma trận quay Rcl và vectơ tịnh tiến Pcl từ LiDAR sang camera. Chỉ cần máy tính để tính toán từ dữ liệu có sẵn; driver cảm biến cần thiết khi bạn tự thu dữ liệu.

## 1 Phạm vi và cách sử dụng tài liệu

Dùng Ubuntu 24.04 LTS 64 bit với ROS 2 Jazzy. Bản amd64 đã được kiểm tra trên máy hiện tại. Script cũng chấp nhận arm64; cần build lại trên thiết bị đó, không sao chép thư mục install từ máy amd64. Windows, macOS, Ubuntu 22.04 và Jetson đang chạy JetPack dựa trên Ubuntu 20.04 hoặc 22.04 không chạy trực tiếp bộ cài này. Có thể tính toán trên một máy Ubuntu 24.04 riêng bằng dữ liệu đã thu.

Chuẩn bị tài khoản có quyền sudo, Internet và tối thiểu khoảng 20 GB trống; 8 GB RAM trở lên thuận tiện hơn cho PCL và bag lớn. Đây là mức bố trí thực hành, không phải bảo đảm hiệu năng. Máy ít RAM nên dùng một luồng build mặc định và bag ngắn khi thu mới.

Lộ trình: cài và chạy demo trước; sau đó làm nội chuẩn camera, đo bảng, thu ba cảnh, chạy từng cảnh và ghép nhiều cảnh. Demo chỉ chứng minh phần mềm hoạt động, không thay cho hiệu chuẩn cảm biến thật.

Mã nguồn bàn giao được đặt trong nhánh riêng tại https://github.com/phongbk64/my_bot/tree/fast-calib-ros2-jazzy. Khi clone phải chọn đúng nhánh fast-calib-ros2-jazzy; nhánh main của my_bot chứa dự án khác. Nếu đang dùng bộ ZIP bàn giao, giải nén và dùng các bước tương tự; không cần GitHub để chạy chương trình.

Trong các lệnh sau, ~/FAST-Calib-ROS2-Jazzy là thư mục chương trình. Dấu ~ là thư mục cá nhân của tài khoản hiện tại. Mở Terminal bằng Ctrl Alt T. Sao chép nội dung trong khung lệnh, không gõ thêm dấu nhắc $. Khi sudo hỏi mật khẩu, gõ mật khẩu Ubuntu và Enter; màn hình không hiện ký tự là bình thường.

## 2 Cài trên một máy Ubuntu mới

Kiểm tra hệ điều hành và kiến trúc trước:

```bash
cat /etc/os-release
uname -m
```

Cần thấy VERSION_ID="24.04" và x86_64 hoặc aarch64. Nếu khác, cài đúng hệ điều hành hoặc chuyển bag sang một máy phù hợp. Không ép script chạy bằng cách bỏ kiểm tra phiên bản.

Nếu lấy chương trình từ GitHub đã công bố:

```bash
sudo apt update
sudo apt install -y git
cd ~
git clone --branch fast-calib-ros2-jazzy --single-branch \
  https://github.com/phongbk64/my_bot.git FAST-Calib-ROS2-Jazzy
cd ~/FAST-Calib-ROS2-Jazzy
```

Nếu nhận ZIP, giải nén vào thư mục cá nhân, đổi tên thư mục chương trình thành FAST-Calib-ROS2-Jazzy, rồi mở Terminal và chạy lệnh cd ở trên. Nội dung bên trong phải có CMakeLists.txt, package.xml, calib và scripts.

Cài môi trường và build:

```bash
bash scripts/install_ubuntu24.sh
bash scripts/build.sh
./calib doctor
```

Bộ cài dùng kho Ubuntu và kho ROS chính thức để cài Jazzy, PCL, OpenCV, RViz2, colcon và công cụ Python. Script yêu cầu sudo ở bước cài. Script build dùng một compiler để hạn chế RAM và tự chạy kiểm thử; chỉ tiếp tục khi dòng cuối báo Build and tests passed. Không chạy build bằng sudo.

Nếu build bị ngắt, sửa nguyên nhân rồi chạy lại bash scripts/build.sh. Không cần xóa hoặc cài lại Ubuntu. Mỗi máy mới đều phải build riêng; không chép build, install hoặc .venv-tools từ máy khác.

## 3 Kiểm tra bằng demo không cần cảm biến

Từ thư mục chương trình, chạy:

```bash
./calib demo --output output/demo01
```

Lệnh tạo ảnh bảng ArUco và rosbag2 mô phỏng, hiệu chuẩn và so với phép biến đổi đã biết. Cần thấy within_thresholds là true trong JSON cuối. Bộ demo đặt ngưỡng 0,2 độ và 0,01 m. Kết quả này chỉ áp dụng cho dữ liệu mô phỏng.

Mở output/demo01 để kiểm tra: single_calib_result.txt là ngoại chuẩn; calibration_metrics.yaml là sai số khớp tâm; qr_detect.png là ảnh phát hiện marker; colored_cloud.pcd là điểm được tô màu; comparison.json là phép so với tham chiếu; run.log và effective_params.yaml lưu lệnh chạy và cấu hình thực tế.

Chạy lại demo phải chọn thư mục mới, ví dụ output/demo02. Chương trình cố ý từ chối ghi đè kết quả đã có, tránh nhầm kết quả cũ thành kết quả mới.

Thông thường bạn dùng ./calib và không phải tự source ROS mỗi lần. Khi sử dụng trực tiếp ros2 để thu dữ liệu hoặc mở RViz, ở mỗi Terminal mới hãy chạy:

```bash
source /opt/ros/jazzy/setup.bash
source ~/FAST-Calib-ROS2-Jazzy/install/setup.bash
```

Các dữ liệu camera và LiDAR phải được biểu diễn bằng mét. Ngoại chuẩn tuân theo p_camera = Rcl × p_lidar + Pcl. Rcl có kích thước 3 × 3; Pcl có ba phần tử, đơn vị mét. Phép biến đổi ngược không dùng cùng Pcl: R_ngược = Rcl chuyển vị, P_ngược = −Rcl chuyển vị × Pcl.

## 4 Lắp thiết bị và xác định topic

Gắn camera và LiDAR lên cùng giá cứng. Không đổi vị trí tương đối giữa hai thiết bị trong toàn bộ quá trình. Hai cảm biến phải cùng nhìn thấy bảng. Với cách sắp tâm của thuật toán gốc, dùng tư thế lắp thông thường: LiDAR hướng x ra trước, y sang trái, z lên trên; camera đứng thẳng, hệ quang học x sang phải, y xuống dưới, z ra trước. Cách lắp xoay lật bất thường cần kiểm tra thứ tự tâm, không coi tự động là được hỗ trợ.

Cài và chạy driver ROS 2 đúng model từ nhà sản xuất. Đây là bước phụ thuộc thiết bị, không có một lệnh driver chung cho mọi camera hoặc LiDAR. Người bàn giao phần cứng cần cung cấp tên model, địa chỉ mạng hoặc cổng USB, gói driver và lệnh launch. Không sử dụng driver ROS 1 trực tiếp với Jazzy.

Trong Terminal đã source ROS, xem các topic:

```bash
ros2 topic list -t
ros2 topic info /livox/lidar
ros2 topic info /camera/image_raw
ros2 topic echo --once /camera/camera_info
```

Các tên /livox/lidar, /camera/image_raw và /camera/camera_info chỉ là ví dụ; thay bằng tên thực sự hiện trên máy. Point cloud hỗ trợ sensor_msgs/msg/PointCloud2 với x, y, z kiểu FLOAT32; ring nếu có phải là UINT16. Livox CustomMsg dạng CDR cũng được hỗ trợ. Topic ảnh có thể là Image hoặc CompressedImage. CameraInfo cần nội chuẩn hợp lệ, không phải ma trận toàn số 0.

Camera dùng mô hình pinhole với méo plumb_bob gồm k1 k2 p1 p2 và tùy chọn k3. Camera fisheye hoặc distortion_model equidistant cần quy trình khử méo thích hợp trước; không lấy các hệ số fisheye chép vào pinhole. Ảnh đã khử méo phải đi cùng ma trận nội chuẩn mới và hệ số méo phù hợp.

## 5 Chuẩn bị và đo bảng hiệu chuẩn

Dùng bảng cứng, phẳng, có bốn lỗ tròn thật và bốn marker ArUco DICT_6X6_250. Nhìn từ camera: ID 1 ở trên trái, ID 2 trên phải, ID 3 dưới trái, ID 4 dưới phải. Hình ảnh trong examples/scene11/11.png là ví dụ bố trí. In đúng tỷ lệ, không dùng chế độ Fit to page làm thay đổi kích thước. Bảng bàn cờ dùng cho nội chuẩn ở bước sau có mục đích khác.

Không chỉ in hình các vòng tròn lên tấm kín: LiDAR phải thấy lỗ và biên lỗ. Bảng nên đứng vững, có khoảng trống phía sau để tách nền, không bị tay hoặc chân giá che các lỗ. Bề mặt quá bóng hoặc kính làm dữ liệu LiDAR khó dùng.

Sao chép mẫu thông số và mở bằng trình soạn thảo:

```bash
mkdir -p config/local
cp config/target_example.yaml config/local/target.yaml
gedit config/local/target.yaml
```

Sau khi nhập số đo, tạo file marker để in:

```bash
python3 scripts/make_target.py --target config/local/target.yaml \
  --output output/print-target
```

In bốn file marker_1.svg đến marker_4.svg ở Actual size hoặc 100 phần trăm. Chọn khổ giấy đủ lớn, tắt Fit to page và dùng thước kiểm tra lại cạnh đen sau in. board_layout.svg cho vị trí lắp các marker và lỗ theo kích thước thật; có thể in khổ lớn hoặc dùng làm bản vẽ để gắn từng marker lên tấm cứng. Vòng đỏ là lỗ cần cắt xuyên. Mẫu in sẵn cho cảnh 11 ở examples/scene11/print-target.

Nếu không có gedit, dùng Text Editor có sẵn hoặc nano. Tất cả số đo dưới đây tính bằng mét và phải đo trên bảng của bạn:

| Tham số | Số cần đo |
| --- | --- |
| marker_size | Cạnh ngoài hình vuông ArUco màu đen, gồm viền đen, không gồm lề trắng |
| delta_width_qr_center | Một nửa khoảng cách ngang giữa hai tâm marker |
| delta_height_qr_center | Một nửa khoảng cách dọc giữa hai tâm marker |
| delta_width_circles | Toàn bộ khoảng cách ngang giữa hai tâm lỗ |
| delta_height_circles | Toàn bộ khoảng cách dọc giữa hai tâm lỗ |
| circle_radius | Bán kính lỗ, bằng đường kính chia hai |

Ví dụ 160 mm là 0.160 m; lỗ đường kính 240 mm có circle_radius = 0.120. Các giá trị trong target_example.yaml chỉ minh họa. Bộ dữ liệu cảnh 11 đã thử dùng marker_size = 0.16; không suy ra mọi bảng đều có kích thước này.

## 6 Lấy nội chuẩn camera

Nếu có YAML nội chuẩn đúng camera, ống kính, độ phân giải và trạng thái khử méo đang sử dụng, có thể dùng ngay. Chương trình nhận camera_pinhole.yaml theo dạng cam_fx, cam_fy, cam_cx, cam_cy, cam_d0 đến cam_d4; hoặc YAML chuẩn ROS có camera_matrix và distortion_coefficients. File phải có kích thước ảnh để kiểm tra.

Nếu CameraInfo đã được hiệu chuẩn, bước trích ảnh trong phần tiếp theo sẽ xuất nội chuẩn từ bag. Nếu chưa có nội chuẩn, dùng bảng bàn cờ phẳng. Ví dụ sau dành cho bảng có 8 × 6 góc trong và ô vuông cạnh 24 mm; phải thay bằng số đo bảng thật:

```bash
sudo apt install -y ros-jazzy-camera-calibration
source /opt/ros/jazzy/setup.bash
ros2 run camera_calibration cameracalibrator \
  --size 8x6 --square 0.024 --no-service-check \
  image:=/camera/image_raw camera:=/camera
```

Giữ nguyên độ phân giải và focus sẽ dùng khi hiệu chuẩn với LiDAR. Di chuyển bảng bàn cờ qua trái, phải, trên, dưới, gần, xa và nghiêng để thu các góc nhìn khác nhau. Trong cửa sổ, chờ đủ dữ liệu, bấm CALIBRATE rồi SAVE. Công cụ ROS thường lưu /tmp/calibrationdata.tar.gz. Giải nén và tìm YAML nội chuẩn:

```bash
mkdir -p calib_data/camera_intrinsics
tar -xzf /tmp/calibrationdata.tar.gz \
  -C calib_data/camera_intrinsics
ls calib_data/camera_intrinsics
```

Dùng YAML của camera đơn thu được ở trên cho --camera ở bước tạo cấu hình. Không lấy Rcl/Pcl của thiết bị khác làm nội chuẩn. Không lấy file hik0406 mẫu làm nội chuẩn của camera mới chỉ vì cùng độ phân giải. Đổi ống kính, zoom, focus hoặc chế độ crop thì phải kiểm tra và hiệu chuẩn lại.

## 7 Thu ba cảnh và trích ảnh

Sau khi camera và LiDAR hoạt động, đặt bảng trong vùng cả hai cùng nhìn rõ. Giữ cả giá cảm biến và bảng đứng yên trong mỗi lần ghi. Với cảnh mới, thay đổi vị trí hoặc góc bảng nhưng không thay vị trí camera so với LiDAR. Nên có một cảnh tương đối chính diện và hai cảnh lệch góc khác nhau. Không ghi cả lúc đang di chuyển bảng vào cùng một cảnh.

Ví dụ ghi cảnh thứ nhất bằng các topic thực tế đã xác định:

```bash
mkdir -p calib_data
source /opt/ros/jazzy/setup.bash
ros2 bag record -s sqlite3 -o calib_data/scene01 \
  /livox/lidar /camera/image_raw /camera/camera_info
```

Giữ yên khoảng 5 đến 10 giây rồi bấm Ctrl C và chờ chương trình đóng bag. Lặp lại với scene02 và scene03, mỗi cảnh một vị trí bảng khác. Đây là thời lượng bắt đầu thực hành, không phải thời lượng bắt buộc; tăng nếu point cloud thưa. Tránh bag quá dài làm tốn RAM.

Trích một ảnh cùng nội chuẩn nếu bag chứa CameraInfo hợp lệ:

```bash
./calib extract-image calib_data/scene01 \
  calib_data/scene01.png --topic /camera/image_raw \
  --camera-info-topic /camera/camera_info \
  --camera calib_data/camera_scene01.yaml
```

Nếu đã có YAML nội chuẩn riêng thì bỏ hai tùy chọn --camera-info-topic và --camera. Với ảnh nén, thay --topic bằng tên kết thúc /compressed. --index 0 lấy ảnh đầu tiên; đổi thành --index 20 nếu cần ảnh khác. Chỉ lấy ảnh thuộc khoảng bảng đang đứng yên. Lệnh lưu thêm JSON gồm thời điểm và topic ảnh để truy lại nguồn dữ liệu.

Mở ảnh đã trích và kiểm tra đủ bốn marker, bốn lỗ, không nhòe, không bị che. Lặp lại trích ảnh cho scene02 và scene03. Đừng ghép ảnh của một cảnh với point cloud ở cảnh khác.

## 8 Xử lý bag ROS 1 và chạy lại dữ liệu cảnh 11

File .bag thuộc ROS 1; đổi tên đuôi thành .db3 không phải chuyển định dạng. Bộ chuyển chạy trong môi trường Python riêng, không cài pip đè lên Python của ROS:

```bash
bash scripts/setup_tools.sh
./calib convert calib_data/11.bag calib_data/11_ros2
./calib info calib_data/11_ros2 --topic /livox/lidar
```

Bộ chuyển giữ nguyên file .bag gốc và từ chối ghi đè thư mục đích đã có. Chỉ dùng file đã tải xong, không dùng .part hoặc file .bag rỗng. Một số thông điệp phụ của driver ROS 1 có thể vẫn giữ tên gói riêng; hiệu chuẩn chỉ đọc topic LiDAR và không cần cài driver đó để tính ngoại tuyến.

Git repository không chứa bag lớn. Để lặp lại cảnh 11, cần thêm 11.bag từ bộ dữ liệu bàn giao riêng. Ảnh và nội chuẩn mẫu đã có trong examples/scene11. Sao chép chúng vào calib_data, rồi tạo cấu hình:

```bash
cp examples/scene11/11.png calib_data/11.png
cp examples/scene11/camera_pinhole.yaml calib_data/
./calib configure \
  --camera calib_data/camera_pinhole.yaml \
  --image calib_data/11.png --bag calib_data/11_ros2 \
  --target examples/scene11/target.yaml \
  --topic /livox/lidar --bounds 1.5 3.5 -1.5 1.5 -1.0 1.5 \
  --output output/scene11-new --params config/local/scene11.yaml
./calib run config/local/scene11.yaml \
  --reference calib_data/camera_pinhole.yaml
```

Cấu hình mẫu này dành riêng cho cảnh 11. Không dùng camera, kích thước bảng hoặc giới hạn khoảng cách của cảnh 11 cho thiết bị khác mà chưa đo lại.

## 9 Tạo cấu hình và chạy với thiết bị của bạn

Xem point cloud bằng RViz2 hoặc công cụ chọn điểm để tìm vùng chứa bảng theo hệ tọa độ LiDAR. Sáu số --bounds theo thứ tự x_min x_max y_min y_max z_min z_max, đơn vị mét. Vùng lọc phải chứa toàn bộ bảng và nên loại phần lớn tường, sàn và đồ vật khác. Ví dụ dưới đây giả sử bảng cách LiDAR khoảng 2 đến 3 m; phải thay bằng vị trí thực tế.

```bash
./calib configure \
  --camera calib_data/camera_scene01.yaml \
  --image calib_data/scene01.png --bag calib_data/scene01 \
  --target config/local/target.yaml --topic /livox/lidar \
  --bounds 1.5 3.5 -1.5 1.5 -1.0 1.5 \
  --output output/scene01 --params config/local/scene01.yaml
./calib run config/local/scene01.yaml
```

Lệnh configure kiểm tra kích thước ảnh so với nội chuẩn. Kết quả ngoại chuẩn có sẵn trong file camera chỉ là tham chiếu; lệnh không đưa Rcl/Pcl đó vào bài toán hiệu chuẩn. Lệnh run kiểm tra marker, đọc bag, tìm bốn tâm, tính biến đổi và tự thoát sau khi lưu kết quả. Nếu cần RViz, thêm --debug để giữ node xuất point cloud; bấm Ctrl C khi xem xong.

Mỗi lần chạy dùng thư mục output mới. Nếu chạy lỗi, giữ run.log để xem nguyên nhân rồi dùng tên mới như output/scene01_retry01. Không chỉ nhìn thấy file cũ rồi cho rằng lần chạy mới đã thành công.

Trong Terminal khác đã source môi trường, có thể mở:

```bash
rviz2 -d rviz_cfg/fast_livo2.rviz
```

Fixed Frame là map. Quan sát colored_cloud, center_cloud, qr_cloud và aligned_lidar_centers. Công cụ scripts/distance_filter_tool.py có thể xuất PCD mà không cần GUI; chọn điểm tương tác cần cài Python open3d riêng. Không cần Open3D cho đường chạy hiệu chuẩn chính.

## 10 Ghép nhiều cảnh và so sánh tham chiếu

Lặp lại tạo cấu hình và chạy cho scene02, scene03 với ảnh, bag và bounds riêng. Dùng cùng camera và cùng cách lắp camera LiDAR. Sau khi ba cảnh đều thành công:

```bash
./calib multi output/scene01 output/scene02 output/scene03 \
  --output output/multi01
```

Lệnh ghép đúng ba cảnh khác nhau; dùng bốn tâm LiDAR và bốn tâm camera của mỗi cảnh để giải trên tổng 12 cặp. Kết quả ở output/multi01/multi_calib_result.txt. Một bag đứng yên chia thành ba đoạn không tạo ra ba góc quan sát độc lập.

Nếu có ngoại chuẩn tham chiếu của chính bộ thiết bị với cùng hệ tọa độ:

```bash
./calib compare output/multi01/multi_calib_result.txt \
  calib_data/reference.yaml --output output/multi01/comparison.json \
  --max-angle 1.0 --max-translation 0.02
```

Ngưỡng 1 độ và 0,02 m là ví dụ kiểm tra do người dùng chọn, không phải tiêu chuẩn bảo đảm của FAST-Calib. JSON có rotation_difference_deg, translation_difference_m, translation_delta_m và within_thresholds. within_thresholds bằng false nghĩa là ngoài ít nhất một ngưỡng. Lệnh compare vẫn thoát bình thường để giữ báo cáo; cần đọc trường này, không lấy exit code làm kết luận khớp.

Góc so sánh được tính từ phép quay tương đối. Khoảng cách tịnh tiến là độ dài Euclid của chênh lệch Pcl trong cùng hệ tọa độ camera. Mã chiếu ma trận quay đã làm tròn về SO3 bằng SVD trước khi tính góc để tránh sai số do số chữ số lưu file.

## 11 Hiểu kết quả cảnh 11 và tiêu chí nghiệm thu

Cảnh 11 chứa 15.158 bản tin trong 65,849 giây, trong đó 658 PointCloud2 LiDAR và 664 ảnh nén. Chương trình đã đọc 13.159.968 điểm, tìm được bốn tâm camera và bốn tâm LiDAR. Nội chuẩn dùng file camera_pinhole.yaml có độ phân giải 1440 × 1080. Kích thước marker đặt 0,16 m theo ghi chú dữ liệu mẫu và tỷ lệ marker trong ảnh; các số đo bảng mẫu còn lại giữ theo cấu hình gốc. Chưa có phép đo trực tiếp tấm bảng để xác nhận độc lập.

| Chỉ số | Kết quả |
| --- | --- |
| RMSE khớp bốn tâm | 0,0014837 m tương đương 1,484 mm |
| Chênh góc quay so tham chiếu | 0,297756 độ |
| Chênh tịnh tiến so tham chiếu | 0,0870918 m tương đương 8,709 cm |
| Kết luận với ngưỡng 1 độ và 2 cm | Không đạt ngưỡng tịnh tiến |

Pcl tham chiếu là [0,0524484; −0,0016384; −0,0357066] m. Pcl tìm được là [−0,004001; −0,065187; −0,054681] m. Góc quay khá gần nhưng hai ngoại chuẩn không trùng nhau. Không sửa thông số chỉ để ép Pcl khớp tham chiếu.

RMSE nhỏ chỉ chứng minh hai bộ tâm đo trong cảnh đó được khớp tốt; không chứng minh ngoại chuẩn đúng tuyệt đối. Chưa có căn cứ xác nhận Rcl/Pcl trong YAML là ground truth của cùng lần lắp. Muốn kết luận độ chính xác cảm biến, cần kiểm tra lại cặp ảnh bag, số đo bảng, nội chuẩn, quy ước trục và thu thêm các cảnh độc lập. Hình chiếu so sánh nằm trong reports/scene11/projection_comparison.png; dấu xanh dùng ngoại chuẩn mới, dấu tím dùng ngoại chuẩn tham chiếu trên cùng tâm LiDAR.

Nghiệm thu thiết bị mới gồm: đủ bốn tâm hợp lệ mỗi cảnh; ảnh qr_detect.png đúng marker; kết quả lặp lại gần nhau trên các cảnh; point cloud tô màu bám vật thể trong ảnh; sai lệch so tham chiếu nằm trong ngưỡng ứng dụng đã thống nhất. Chỉ bàn giao ngoại chuẩn dùng vận hành khi đã kiểm tra các điều kiện đó.

## 12 Sửa lỗi và bàn giao cho người tiếp theo

| Hiện tượng | Cách xử lý |
| --- | --- |
| Không tìm thấy catkin | Đang dùng mã ROS 1 hoặc nhầm thư mục. Dùng bản ROS 2 này và build lại. |
| ros2 command not found | Source /opt/ros/jazzy/setup.bash trong Terminal hiện tại. |
| Package fast_calib not found | Chạy build.sh; dùng ./calib hoặc source install/setup.bash. |
| Compiler bị Killed | Thiếu RAM. Đóng ứng dụng khác; build một luồng; không chạy bag lớn cùng lúc. |
| Ảnh khác độ phân giải nội chuẩn | Dùng đúng ảnh và nội chuẩn; không tự sửa width height để vượt kiểm tra. |
| Không đủ marker | Đúng DICT_6X6_250 và ID 1 đến 4; chụp rõ, đủ sáng, không che marker. |
| Không tìm thấy mặt phẳng hoặc lỗ | Kiểm tra bounds và topic; bảng có lỗ thật; nền phía sau đủ xa; đủ điểm. |
| File output đã tồn tại | Chọn output mới cho lần chạy mới, không ghi đè kết quả cũ. |
| Pcl khác tham chiếu dù RMSE nhỏ | Kiểm tra cùng cặp dữ liệu, nội chuẩn, kích thước bảng và quy ước trục; thêm cảnh mới. |
| Không đọc được .bag | Chờ tải hoàn tất, chuyển bằng ./calib convert; không đổi tên đuôi file. |
| Fisheye hoặc equidistant bị từ chối | Dùng quy trình khử méo đúng mô hình và nội chuẩn tương ứng ảnh sau xử lý. |
| apt không tìm thấy gói | Kiểm tra Internet, Ubuntu 24.04, kho universe và chạy lại bộ cài; đọc lỗi đầu tiên. |

Khi bàn giao, gửi kho mã hoặc ZIP chương trình, tài liệu PDF này, nội chuẩn của camera thật, file số đo bảng, ba bag và ảnh tương ứng, cấu hình thực tế từng cảnh, toàn bộ thư mục kết quả và model thiết bị kèm cách chạy driver. Ghi ngày hiệu chuẩn, độ phân giải, lens/focus và vị trí lắp. Mất nội chuẩn hoặc đổi cách lắp thì cần đánh giá lại; ngoại chuẩn của bộ thiết bị này không dùng chung cho bộ thiết bị khác.

Bộ nguồn giữ giấy phép GPLv2 và thông tin tác giả FAST-Calib của hku-mars. Không đưa build, install, .venv-tools hoặc bag lớn vào Git history. Bag mẫu được bàn giao riêng để tránh giới hạn kích thước GitHub.

Tài liệu tham khảo chính thức: cài Jazzy trên Ubuntu tại https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html ; hướng dẫn nội chuẩn tại https://github.com/ros-perception/image_pipeline/blob/jazzy/camera_calibration/doc/tutorial_mono.rst ; chuyển bag tại https://ternaris.gitlab.io/rosbags/topics/convert.html ; dự án gốc tại https://github.com/hku-mars/FAST-Calib . Các lệnh bộ cài được xây dựng theo hướng dẫn ROS chính thức và kiểm tra theo môi trường được ghi trong báo cáo bàn giao.
