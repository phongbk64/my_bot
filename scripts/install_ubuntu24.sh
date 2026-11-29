#!/usr/bin/env bash
# Install prerequisites on Ubuntu 24.04. Run as a normal sudo-enabled user.
set -euo pipefail
source /etc/os-release
if [[ ${ID:-} != ubuntu || ${VERSION_ID:-} != 24.04 ]]; then
  echo 'This installer requires Ubuntu 24.04 (Noble). No changes were made.' >&2
  exit 2
fi
case $(dpkg --print-architecture) in amd64|arm64) ;; *) echo 'Requires a 64-bit amd64 or arm64 system.' >&2; exit 2;; esac
if [[ ${1:-} == --check ]]; then
  echo 'Supported platform: Ubuntu 24.04 / '"$(dpkg --print-architecture)"
  echo 'Would install ROS 2 Jazzy, PCL, OpenCV, colcon, rosdep and Python tooling.'
  exit 0
fi
if [[ $(id -u) == 0 ]]; then SUDO=(); else SUDO=(sudo); fi
"${SUDO[@]}" apt-get update
"${SUDO[@]}" apt-get install -y locales curl ca-certificates software-properties-common git
"${SUDO[@]}" locale-gen en_US.UTF-8
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8
"${SUDO[@]}" add-apt-repository -y universe
if ! dpkg-query -W -f='${Status}' ros2-apt-source 2>/dev/null | grep -q 'install ok installed'; then
  task_deb=$(mktemp /tmp/fast-calib-ros-source-XXXXXX.deb)
  trap 'rm -f "$task_deb"' EXIT
  task_source_url=$(curl --retry 3 -fsSL -o /dev/null -w '%{url_effective}' https://github.com/ros-infrastructure/ros-apt-source/releases/latest)
  task_source_version=${task_source_url##*/}
  [[ $task_source_version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo 'Cannot determine official ROS apt source version' >&2; exit 1; }
  curl --retry 3 -fL "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${task_source_version}/ros2-apt-source_${task_source_version}.noble_all.deb" -o "$task_deb"
  "${SUDO[@]}" dpkg -i "$task_deb"
fi
"${SUDO[@]}" apt-get update
"${SUDO[@]}" apt-get install -y \
  build-essential cmake pkg-config python3-dev python3-venv python3-pip \
  python3-colcon-common-extensions python3-rosdep python3-numpy python3-yaml python3-opencv \
  libpcl-dev libopencv-dev libopencv-contrib-dev \
  ros-jazzy-ros-base ros-jazzy-rviz2 ros-jazzy-rclcpp \
  ros-jazzy-pcl-conversions ros-jazzy-rosbag2-cpp ros-jazzy-rosbag2-py \
  ros-jazzy-rosbag2-storage-default-plugins ros-jazzy-rosbag2-storage-mcap \
  ros-jazzy-sensor-msgs-py ros-jazzy-rosidl-default-generators \
  ros-jazzy-ament-cmake-gtest
if [[ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]]; then
  "${SUDO[@]}" rosdep init
fi
rosdep update --rosdistro jazzy
printf '\nDependencies installed. Next: bash scripts/build.sh\n'
