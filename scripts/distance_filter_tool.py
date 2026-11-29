#!/usr/bin/env python3
"""Export a rosbag2 LiDAR topic to PCD and select a distance filter with Open3D.

Usage: ros2 run fast_calib distance_filter_tool.py BAG OUTPUT_DIR --topic /livox/lidar
Interactive selection requires open3d; supports PointCloud2 and Livox ROS 2 CustomMsg (CDR).
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import PointCloud2
from sensor_msgs_py import point_cloud2
from fast_calib.msg import CustomMsg


def read_points(bag_path, topic):
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=bag_path),
                rosbag2_py.ConverterOptions('cdr', 'cdr'))
    topics = {item.name: item for item in reader.get_all_topics_and_types()}
    if topic not in topics:
        raise ValueError(f"Topic {topic} not found. Available: {list(topics)}")
    metadata = topics[topic]
    if metadata.serialization_format != 'cdr':
        raise ValueError('Only CDR serialization is supported')
    livox = metadata.type in ('livox_ros_driver2/msg/CustomMsg',
                              'livox_ros_driver/msg/CustomMsg', 'fast_calib/msg/CustomMsg')
    if not livox and metadata.type != 'sensor_msgs/msg/PointCloud2':
        raise ValueError(f'Unsupported type: {metadata.type}')
    reader.set_filter(rosbag2_py.StorageFilter(topics=[topic]))
    while reader.has_next():
        _, data, _ = reader.read_next()
        if livox:
            msg = deserialize_message(data, CustomMsg)
            if msg.point_num != len(msg.points):
                raise ValueError('Livox point_num does not match points length')
            for p in msg.points:
                if np.isfinite([p.x, p.y, p.z]).all():
                    yield p.x, p.y, p.z, float(p.reflectivity)
        else:
            msg = deserialize_message(data, PointCloud2)
            intensity = next((f.name for f in msg.fields
                              if f.name.lower() in ('intensity', 'reflectivity', 'i', 'ref')), None)
            fields = ['x', 'y', 'z'] + ([intensity] if intensity else [])
            for p in point_cloud2.read_points(msg, field_names=fields, skip_nans=True):
                yield float(p[0]), float(p[1]), float(p[2]), float(p[3]) if intensity else 0.0


def export_pcd(bag_path, topic, output):
    points = np.asarray(list(read_points(bag_path, topic)), dtype=np.float32)
    if points.size == 0:
        raise ValueError('No finite LiDAR points found')
    header = (f'# .PCD v0.7\nVERSION 0.7\nFIELDS x y z intensity\n'
              f'SIZE 4 4 4 4\nTYPE F F F F\nCOUNT 1 1 1 1\n'
              f'WIDTH {len(points)}\nHEIGHT 1\nPOINTS {len(points)}\nDATA ascii\n')
    np.savetxt(output, points, header=header, comments='', fmt='%.8g')
    print(f'Saved {len(points)} points to {output}')


def select_and_save_points(pcd_folder, target_pcd_name):
    """
    在给定目录中读取指定 PCD 文件，用 Open3D 交互式选点并保存范围。
    """
    pcd_path = os.path.join(pcd_folder, target_pcd_name)
    if not os.path.isfile(pcd_path):
        print(f"[ERROR] 指定的 PCD 文件不存在: {pcd_path}", file=sys.stderr)
        return

    # 读取点云
    pcd = o3d.io.read_point_cloud(pcd_path)
    if not pcd.has_points():
        print(f"[ERROR] {target_pcd_name} 中没有点云数据，已跳过", file=sys.stderr)
        return

    print(f"\n正在处理: {target_pcd_name}")
    print("请在可视化窗口中按住 Shift 用鼠标左键选择点(至少4个)，然后按 Q 键关闭窗口")

    # 创建可视化窗口并添加点云
    vis = o3d.visualization.VisualizerWithEditing()
    vis.create_window(window_name=f"选择点 - {target_pcd_name}")
    vis.add_geometry(pcd)

    # 等待用户交互（Shift+左键选点, Q 退出）
    vis.run()
    vis.destroy_window()

    # 获取用户选择的点的索引
    selected_indices = vis.get_picked_points()

    if not selected_indices:
        print(f"[ERROR] 未选择任何点，{target_pcd_name} 没有保存文件", file=sys.stderr)
        return

    if len(selected_indices) < 4:
        print(f"[ERROR] 只选中了 {len(selected_indices)} 个点，少于 4 个，跳过该文件", file=sys.stderr)
        return

    # 只取前 4 个点
    selected_indices = selected_indices[:4]

    all_points = np.asarray(pcd.points)
    selected_points = all_points[selected_indices, :]  # 形状 (4, 3)

    # 计算四个点在各轴上的最小值和最大值
    mins = selected_points.min(axis=0)  # [x_min_raw, y_min_raw, z_min_raw]
    maxs = selected_points.max(axis=0)  # [x_max_raw, y_max_raw, z_max_raw]

    # 按你的定义扩展 0.2m
    x_min = mins[0] - 0.2
    x_max = maxs[0] + 0.2
    y_min = mins[1] - 0.2
    y_max = maxs[1] + 0.2
    z_min = mins[2] - 0.2
    z_max = maxs[2] + 0.2

    # 生成保存文件名 (与 PCD 文件同名，改为 txt)
    base_name = os.path.splitext(target_pcd_name)[0]
    save_file = os.path.join(pcd_folder, f"{base_name}.txt")

    with open(save_file, 'w') as f:
        f.write("# 4 selected points (x y z)\n")
        for p in selected_points:
            f.write(f"{p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n")

        f.write("# range values in order:\n")
        f.write(f"x_min: {x_min:.1f}\n")
        f.write(f"x_max: {x_max:.1f}\n")
        f.write(f"y_min: {y_min:.1f}\n")
        f.write(f"y_max: {y_max:.1f}\n")
        f.write(f"z_min: {z_min:.1f}\n")
        f.write(f"z_max: {z_max:.1f}\n")

    print(f"[Save] 已保存选点与范围到: {save_file}")
    print("点云处理完成。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bag', help='rosbag2 directory, .db3 or .mcap file')
    parser.add_argument('output_dir')
    parser.add_argument('--topic', default='/livox/lidar')
    parser.add_argument('--export-only', action='store_true', help='Export PCD without opening Open3D')
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    pcd = output_dir / 'lidar.pcd'
    try:
        export_pcd(args.bag, args.topic, pcd)
        if not args.export_only:
            global o3d
            import open3d as o3d
            select_and_save_points(str(output_dir), pcd.name)
    except Exception as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
