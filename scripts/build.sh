#!/usr/bin/env bash
set -eo pipefail
TASK_ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ ! -f /opt/ros/jazzy/setup.bash ]]; then
  echo 'ROS 2 Jazzy is missing. Run: bash scripts/install_ubuntu24.sh' >&2; exit 1
fi
source /opt/ros/jazzy/setup.bash
cd "$TASK_ROOT"
# One compiler process is the safe default for PCL on small devices.
export MAKEFLAGS="-j${FAST_CALIB_BUILD_JOBS:-1}"
colcon build --packages-select fast_calib --executor sequential \
  --cmake-args -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE='-O2 -DNDEBUG' \
  -DPython3_EXECUTABLE=/usr/bin/python3 -DBUILD_TESTING=ON
source "$TASK_ROOT/install/setup.bash"
colcon test --packages-select fast_calib --return-code-on-test-failure
colcon test-result --verbose
printf '\nBuild and tests passed. Next: ./calib doctor\n'
