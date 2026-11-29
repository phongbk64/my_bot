import contextlib
import importlib.util
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np
import yaml

spec=importlib.util.spec_from_file_location('calib_cli',Path(__file__).resolve().parents[1]/'scripts/calib_cli.py')
cli=importlib.util.module_from_spec(spec);spec.loader.exec_module(cli)


class WorkflowTest(unittest.TestCase):
    def test_compare_identity_and_translation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name,t in [('a',[0.,0.,0.]),('b',[.03,.04,0.])]:
                (root/name).write_text(yaml.safe_dump({'Rcl':np.eye(3).ravel().tolist(),'Pcl':t}))
            with contextlib.redirect_stdout(io.StringIO()):
                report=cli.compare(SimpleNamespace(result=root/'b',reference=root/'a',output=None,max_angle=1.,max_translation=.02))
            self.assertAlmostEqual(report['translation_difference_m'],.05)
            self.assertAlmostEqual(report['rotation_difference_deg'],0.)
            self.assertFalse(report['within_thresholds'])

    def test_compare_half_turn(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name,r in [('a',np.eye(3)),('b',np.diag([-1.,-1.,1.]))]:
                (root/name).write_text(yaml.safe_dump({'Rcl':r.ravel().tolist(),'Pcl':[0.,0.,0.]}))
            with contextlib.redirect_stdout(io.StringIO()):
                report=cli.compare(SimpleNamespace(result=root/'b',reference=root/'a',output=None,max_angle=1.,max_translation=.02))
            self.assertAlmostEqual(report['rotation_difference_deg'],180.)

    def test_camera_preserves_intrinsics_and_ignores_reference_extrinsics(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'camera.yaml'
            path.write_text(yaml.safe_dump(dict(cam_model='Pinhole',cam_width=640,cam_height=480,
                cam_fx=400.,cam_fy=401.,cam_cx=320.,cam_cy=240.,cam_d0=.1,cam_d1=.01,
                cam_d2=.001,cam_d3=.002,cam_d4=.003,Rcl=[0.]*9,Pcl=[99.]*3)))
            p,w,h=cli.camera_parameters(path)
            self.assertEqual((w,h),(640,480));self.assertEqual(p['fx'],400.)
            self.assertEqual(p['k3'],.003);self.assertNotIn('Rcl',p);self.assertNotIn('Pcl',p)

    def test_rejects_fisheye(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'camera.yaml';path.write_text('cam_model: Fisheye\n')
            with self.assertRaises(ValueError):cli.camera_parameters(path)

    def test_refuses_to_overwrite_yaml(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'params.yaml';cli.save_yaml(path,{'keep':1})
            with self.assertRaises(FileExistsError):cli.save_yaml(path,{'keep':2})
            self.assertEqual(cli.read_yaml(path),{'keep':1})


if __name__=='__main__':unittest.main()
