from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory('fast_calib'))
    return LaunchDescription([
        DeclareLaunchArgument('params_file', default_value=str(share / 'config/qr_params.yaml')),
        DeclareLaunchArgument('rviz', default_value='false'),
        Node(package='fast_calib', executable='multi_fast_calib',
             name='multi_fast_calib', output='screen',
             parameters=[LaunchConfiguration('params_file')]),
        Node(package='rviz2', executable='rviz2',
             arguments=['-d', str(share / 'rviz_cfg/fast_livo2.rviz')],
             condition=IfCondition(LaunchConfiguration('rviz'))),
    ])
