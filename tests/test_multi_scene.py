#!/usr/bin/env python3
"""Integration check for ROS 2 YAML loading and known multi-scene extrinsics."""
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

EXECUTABLE = sys.argv.pop(1)


class MultiSceneTest(unittest.TestCase):
    def test_known_transform(self):
        with tempfile.TemporaryDirectory(prefix='fast_calib_multi_') as directory:
            root = Path(directory)
            text = []
            for scene in range(3):
                lidar = [(2.0 + scene, y, z) for y, z in
                         [(-0.25, -0.2), (0.25, -0.2), (0.25, 0.2), (-0.25, 0.2)]]
                # 90 degrees about Z and translation (1, 2, 3).
                camera = [(1 - y, 2 + x, 3 + z) for x, y, z in lidar]
                text.append(f'time: scene {scene}')
                for label, points in [('lidar_centers', lidar), ('qr_centers', camera)]:
                    text.append(label + ': ' + ' '.join(
                        '{' + ','.join(map(str, p)) + '}' for p in points))
            (root / 'circle_center_record.txt').write_text('\n'.join(text) + '\n')
            config = root / 'params.yaml'
            config.write_text('/**:\n  ros__parameters:\n    output_path: "' + directory + '"\n')
            result = subprocess.run([EXECUTABLE, '--ros-args', '--params-file', str(config)],
                                    text=True, capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            output = (root / 'multi_calib_result.txt').read_text()
            rotation = re.search(r'Rcl: \[(.*?)\]', output, re.S).group(1)
            translation = re.search(r'Pcl: \[(.*?)\]', output, re.S).group(1)
            for actual, expected in zip(map(float, rotation.split(',')), [0, -1, 0, 1, 0, 0, 0, 0, 1]):
                self.assertAlmostEqual(actual, expected, places=5)
            for actual, expected in zip(map(float, translation.split(',')), [1, 2, 3]):
                self.assertAlmostEqual(actual, expected, places=5)

    def test_missing_record_returns_error(self):
        with tempfile.TemporaryDirectory(prefix='fast_calib_missing_') as directory:
            result = subprocess.run([EXECUTABLE, '--ros-args', '-p', 'output_path:=' + directory],
                                    text=True, capture_output=True, timeout=20)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Failed to open txt file', result.stderr)


if __name__ == '__main__':
    unittest.main()
