# FAST-Calib ROS 2 Jazzy

Mã nguồn nằm trên nhánh **fast-calib-ros2-jazzy** của `phongbk64/my_bot`. Clone đúng nhánh:

```bash
git clone --branch fast-calib-ros2-jazzy --single-branch \
  https://github.com/phongbk64/my_bot.git FAST-Calib-ROS2-Jazzy
cd FAST-Calib-ROS2-Jazzy
```

Bản ROS 2 Jazzy cho Ubuntu 24.04. [Kiểm chứng cài mới và demo](reports/VALIDATION.md) đã đạt trên GitHub Actions Ubuntu 24.04. Hướng dẫn đầy đủ bằng tiếng Việt: [docs/HUONG_DAN_VI.md](docs/HUONG_DAN_VI.md).

```bash
bash scripts/install_ubuntu24.sh
bash scripts/build.sh
./calib doctor
./calib demo --output output/demo01
```

Chạy dữ liệu thật: `./calib configure --help`, rồi `./calib run CONFIG.yaml`.
Chuyển ROS 1 bag: `bash scripts/setup_tools.sh`, rồi `./calib convert INPUT.bag OUTPUT_DIR`.
Không dùng thông số camera hoặc bảng mẫu cho thiết bị khác.

Kiểm tra cảnh 11: [báo cáo và ảnh](reports/scene11/). RMSE khớp tâm 1,484 mm; lệch tham chiếu khoảng 0,298 độ và 8,71 cm. Kết quả **chưa khớp ngưỡng tịnh tiến 2 cm**.

## FAST-Calib: LiDAR-Camera Extrinsic Calibration in One Second

FAST-Calib is an efficient target-based extrinsic calibration tool for LiDAR-camera systems (eg., [FAST-LIVO2](https://github.com/hku-mars/FAST-LIVO2)). 

**Key highlights include:** 

1. Support solid-state and mechanical LiDAR.
2. No need for any initial extrinsic parameters.
3. Achieve highly accurate calibration results **in just one seconds**.

In short, it makes extrinsic calibration as simple as intrinsic calibration.

**Related paper:** 

[FAST-Calib: LiDAR-Camera Extrinsic Calibration in One Second](https://www.arxiv.org/pdf/2507.17210)

📬 For further assistance or inquiries, please feel free to contact Chunran Zheng at zhengcr@connect.hku.hk.

<p align="center">
  <img src="./pics/calib.jpg" width="100%">
  <font color=#a0a0a0 size=2>Left: Example of Mid360 LiDAR calibration. Right: Point cloud colored with the calibrated extrinsics.</font>
</p>

<p align="center">
  <img src="./pics/all_lidar_type.jpg" width="100%">
  <font color=#a0a0a0 size=2>Circular hole extraction supports multiple LiDAR models.</font>
</p>

## 1. ROS 2 Jazzy build (Ubuntu 24.04)

This checkout uses ROS 2 (`ament_cmake`, `rclcpp`, `rosbag2`), not ROS 1.
PCL >= 1.10 and OpenCV >= 4.0 with ArUco are required.

```bash
source /opt/ros/jazzy/setup.bash
cd ~/FAST-Calib-ROS2-Jazzy
rosdep install --from-paths . --ignore-src -r -y --rosdistro jazzy
colcon build --packages-select fast_calib --executor sequential
source install/setup.bash
```

On machines with limited RAM, prefix the build command with
`MAKEFLAGS=-j1`.

To run the migration regression checks after building:

```bash
colcon test --packages-select fast_calib
colcon test-result --verbose
```

## 2. Run calibration

Edit `config/qr_params.yaml`: camera intrinsics, target dimensions, distance
filter, `lidar_topic`, `bag_path`, `image_path`, and `output_path`.
Paths may be absolute or relative to the directory where you run the command.
The output directory is created automatically. The sample paths are placeholders;
sensor data is not included in this checkout.

```bash
source /opt/ros/jazzy/setup.bash
cd ~/FAST-Calib-ROS2-Jazzy
source install/setup.bash
ros2 launch fast_calib calib.launch.py params_file:="$PWD/config/qr_params.yaml" rviz:=true
```

After collecting single-scene results for at least three scenes into the same
output directory:

```bash
ros2 launch fast_calib multi_calib.launch.py params_file:="$PWD/config/qr_params.yaml"
```

RViz is optional and defaults to disabled. For direct execution:

```bash
ros2 run fast_calib fast_calib --ros-args --params-file config/qr_params.yaml
ros2 run fast_calib multi_fast_calib --ros-args --params-file config/qr_params.yaml
```

### Input data

- `bag_path`: rosbag2 directory (with `metadata.yaml`), SQLite3 `.db3`, or MCAP
  `.mcap`; CDR serialization is required.
- `sensor_msgs/msg/PointCloud2`: FLOAT32 `x`, `y`, `z`; optional UINT16 `ring`.
  With `ring`, the mechanical LiDAR detector is used; otherwise the solid-state
  detector is used. Non-finite points are discarded.
- Livox `livox_ros_driver2/msg/CustomMsg` (also the ROS 2
  `livox_ros_driver/msg/CustomMsg` spelling): decoded offline with the equivalent
  internal `fast_calib/msg/CustomMsg` CDR schema, matching the upstream
  [CustomMsg](https://github.com/Livox-SDK/livox_ros_driver2/blob/master/msg/CustomMsg.msg)
  and [CustomPoint](https://github.com/Livox-SDK/livox_ros_driver2/blob/master/msg/CustomPoint.msg)
  layouts. Installing the Livox driver is unnecessary for offline calibration.
  The internal messages are not a replacement for the driver's live topic types.
- `image_path`: corresponding camera image.

ROS 1 `.bag` input is not read directly. Convert old example recordings to
rosbag2 using a tool such as `rosbags-convert` from the Python `rosbags` package,
then set `bag_path` to the converted recording. Custom Livox message definitions
must be preserved during conversion, including the `line` field.

### Distance filter helper

```bash
ros2 run fast_calib distance_filter_tool.py /path/to/rosbag2 /path/to/output --topic /livox/lidar
# Export without opening a window:
ros2 run fast_calib distance_filter_tool.py /path/to/rosbag2 /path/to/output --topic /livox/lidar --export-only
```

Interactive selection requires the optional Python `open3d` package, installed
separately in a Python environment with access to the ROS 2 packages. This
optional dependency is excluded from rosdep because its key is unavailable
on Ubuntu Noble; `--export-only` does not require Open3D. The helper supports the same
PointCloud2 and Livox CDR input types as the calibration node.

## 3. Run on your own sensor suite
1. Customize the calibration target in the image below, with the CAD model available [here](https://drive.google.com/file/d/1hdC8xGCHNP47a-wSLPyjr_tpOeynNFEG/view?usp=sharing).
2. Collect data from three scenes, with placement illustrated below, and record them into the corresponding rosbags.
3. Provide the instrinsic matrix in `qr_params.yaml`.
4. Set distance filter in `qr_params.yaml` for board point cloud (extra points are acceptable).
5. Calibrate now!

💡 **Note:** You can run `scripts/distance_filter_tool.py` to quickly obtain suitable filter parameters.
<p align="center">
  <img src="./pics/calibration_target.jpg" width="100%">
  <font color=#a0a0a0 size=2>Left: Actual calibration target | Right: Technical drawing with annotated dimensions.</font>
</p>
<p align="center">
  <img src="./pics/multi-scene.jpg" width="100%">
  <font color=#a0a0a0 size=2>Placement of the calibration target for multi-scene data collection: (a) facing forward, (b) oriented to the right, (c) oriented to the left.</font>
</p>

## 4. Appendix
The calibration target design is based on the [velo2cam_calibration](https://github.com/beltransen/velo2cam_calibration).

For further details on the algorithm workflow, see [this document](https://github.com/xuankuzcr/FAST-Calib/blob/main/workflow.md).
## 5. Acknowledgments

Special thanks to [Jiaming Xu](https://github.com/Xujiaming1) for his support, [Haotian Li](https://github.com/luo-xue) for the equipment, and the [velo2cam_calibration](https://github.com/beltransen/velo2cam_calibration) algorithm.
