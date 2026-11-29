#!/usr/bin/env python3
"""Portable command line workflow for FAST-Calib on ROS 2 Jazzy."""
import argparse
import importlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
TARGET_KEYS = ('marker_size', 'delta_width_qr_center', 'delta_height_qr_center',
               'delta_width_circles', 'delta_height_circles', 'circle_radius')


def read_yaml(path):
    with Path(path).open(encoding='utf-8') as stream:
        value = yaml.safe_load(stream)
    if not isinstance(value, dict):
        raise ValueError(f'Expected a YAML mapping: {path}')
    return value


def local_path(value):
    path = Path(value).expanduser()
    return (ROOT / path).resolve() if not path.is_absolute() else path.resolve()


def save_yaml(path, value, force=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w' if force else 'x', encoding='utf-8') as stream:
        yaml.safe_dump(value, stream, sort_keys=False, allow_unicode=True)


def camera_parameters(path):
    camera = read_yaml(path)
    model = camera.get('cam_model', 'Pinhole')
    if model.lower() != 'pinhole' or camera.get('distortion_model', 'plumb_bob') != 'plumb_bob':
        raise ValueError('Requires pinhole/plumb_bob calibration. Fisheye/equidistant must be rectified first.')
    if 'camera_matrix' in camera:
        k = camera['camera_matrix']['data']
        d = camera['distortion_coefficients']['data']
        if len(d) > 5 and any(abs(float(x)) > 1e-12 for x in d[5:]):
            raise ValueError('Only k1 k2 p1 p2 k3 distortion is supported')
        d = list(d) + [0.] * (5 - len(d))
        result = dict(fx=k[0], fy=k[4], cx=k[2], cy=k[5],
                      k1=d[0], k2=d[1], p1=d[2], p2=d[3], k3=d[4])
        width, height = camera['image_width'], camera['image_height']
    else:
        mapping = dict(fx='cam_fx', fy='cam_fy', cx='cam_cx', cy='cam_cy',
                       k1='cam_d0', k2='cam_d1', p1='cam_d2', p2='cam_d3')
        result = {key: float(camera[source]) for key, source in mapping.items()}
        result['k3'] = float(camera.get('cam_d4', 0.))
        width, height = camera['cam_width'], camera['cam_height']
    if not all(math.isfinite(float(x)) for x in result.values()) or min(result['fx'], result['fy']) <= 0:
        raise ValueError('Camera parameters must be finite; fx and fy must be positive')
    return result, int(width), int(height)


def configure(args):
    import cv2
    params, width, height = camera_parameters(args.camera)
    image_path, bag_path = Path(args.image).resolve(), Path(args.bag).resolve()
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f'Cannot read image: {image_path}')
    if image.shape[1::-1] != (width, height):
        raise ValueError(f'Image is {image.shape[1]}x{image.shape[0]}, calibration is {width}x{height}; use matching intrinsics')
    if not bag_path.exists():
        raise ValueError(f'Bag does not exist: {bag_path}')
    if bag_path.suffix == '.bag':
        raise ValueError('Convert ROS 1 .bag first with ./calib convert')
    target = read_yaml(args.target)
    for key in TARGET_KEYS:
        params[key] = float(target[key])
        if not math.isfinite(params[key]) or params[key] <= 0:
            raise ValueError(f'Target dimension {key} must be positive and finite')
    if 2 * params['circle_radius'] >= min(params['delta_width_circles'], params['delta_height_circles']):
        raise ValueError('Holes overlap: check radius and centre spacing')
    for name, value in zip(('x_min','x_max','y_min','y_max','z_min','z_max'), args.bounds):
        params[name] = float(value)
    for axis in 'xyz':
        if params[f'{axis}_min'] >= params[f'{axis}_max']:
            raise ValueError(f'{axis}_min must be smaller than {axis}_max')
    params.update(image_path=str(image_path), bag_path=str(bag_path), lidar_topic=args.topic,
                  output_path=str(Path(args.output).resolve()), publish_debug=False)
    save_yaml(args.params, {'/**': {'ros__parameters': params}}, args.force)
    print(f'Configuration saved: {Path(args.params).resolve()}')
    print('Target dimensions must be measurements of YOUR board; examples are not universal.')


def preflight(params):
    import cv2
    for key in ('bag_path','image_path','output_path'):
        params[key] = str(local_path(params[key]))
    image = cv2.imread(params['image_path'])
    if image is None:
        raise ValueError(f'Cannot read image: {params["image_path"]}')
    _, ids, _ = cv2.aruco.detectMarkers(image, cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250))
    found = [] if ids is None else sorted(int(x) for x in ids.ravel())
    expected = set(found) & {1, 2, 3, 4}
    print(f'Image {image.shape[1]}x{image.shape[0]}; ArUco IDs: {found}', flush=True)
    if len(expected) < int(params.get('min_detected_markers', 3)):
        raise ValueError('Not enough target markers. Requires DICT_6X6_250 IDs 1,2,3,4; at least 3 visible.')
    if not Path(params['bag_path']).exists():
        raise ValueError(f'Bag not found: {params["bag_path"]}')


def run(args):
    params = read_yaml(args.params)['/**']['ros__parameters']
    preflight(params)
    output = Path(params['output_path'])
    output.mkdir(parents=True, exist_ok=True)
    result = output / 'single_calib_result.txt'
    # A failed rerun must never be mistaken for an old successful result.
    if result.exists():
        raise ValueError(f'{result} already exists. Use a NEW output folder for each scene/run.')
    params['publish_debug'] = bool(args.debug)
    effective = output / 'effective_params.yaml'
    save_yaml(effective, {'/**': {'ros__parameters': params}}, True)
    executable = ROOT / 'install/fast_calib/lib/fast_calib/fast_calib'
    if not executable.exists():
        raise ValueError('Executable is missing. Run bash scripts/build.sh first.')
    command = [str(executable), '--ros-args', '--params-file', str(effective)]
    print('Starting calibration; console log is saved in the output folder.', flush=True)
    with (output / 'run.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, bufsize=1)
        try:
            for line in process.stdout:
                sys.stdout.write(line)
                log.write(line)
            code = process.wait()
        except KeyboardInterrupt:
            import signal
            process.send_signal(signal.SIGINT)
            process.wait(timeout=10)
            code = process.returncode
    if code != 0:
        raise RuntimeError(f'Calibration failed (exit {code}); see {output / "run.log"}')
    if not result.exists():
        raise RuntimeError('No calibration result was produced')
    print(f'Result saved: {result}')
    if args.reference:
        compare(argparse.Namespace(result=str(result), reference=args.reference,
                                   output=str(output / 'comparison.json'),
                                   max_angle=args.max_angle, max_translation=args.max_translation))


def proper_rotation(matrix):
    u, _, vt = np.linalg.svd(matrix)
    correction = np.eye(3)
    correction[2,2] = np.linalg.det(u @ vt)
    return u @ correction @ vt


def compare(args):
    estimate, reference = read_yaml(args.result), read_yaml(args.reference)
    r = np.asarray(estimate['Rcl'], dtype=float).reshape(3,3)
    r0 = np.asarray(reference['Rcl'], dtype=float).reshape(3,3)
    t, t0 = [np.asarray(doc['Pcl'], dtype=float).reshape(3) for doc in (estimate, reference)]
    if not all(np.isfinite(x).all() for x in (r,r0,t,t0)):
        raise ValueError('Extrinsic matrices contain non-finite values')
    for rotation in (r,r0):
        if np.linalg.norm(rotation.T @ rotation - np.eye(3)) > .01 or abs(np.linalg.det(rotation)-1) > .01:
            raise ValueError('Rcl is not close to a proper rotation matrix')
    angle = float(np.degrees(np.arccos(np.clip((np.trace(proper_rotation(r) @ proper_rotation(r0).T)-1)/2,-1,1))))
    translation = float(np.linalg.norm(t-t0))
    report = dict(convention='p_camera = Rcl @ p_lidar + Pcl; metres',
                  result_file=str(Path(args.result).resolve()), reference_file=str(Path(args.reference).resolve()),
                  estimated_Rcl=r.tolist(), reference_Rcl=r0.tolist(),
                  estimated_Pcl_m=t.tolist(), reference_Pcl_m=t0.tolist(),
                  rotation_difference_deg=angle, translation_difference_m=translation,
                  translation_delta_m=(t-t0).tolist(),
                  thresholds=dict(rotation_deg=args.max_angle, translation_m=args.max_translation),
                  within_thresholds=bool(angle <= args.max_angle and translation <= args.max_translation),
                  interpretation='Thresholds are user acceptance limits, not a universal accuracy guarantee.')
    metrics = Path(args.result).parent / 'calibration_metrics.yaml'
    if metrics.exists(): report['fit_metrics'] = read_yaml(metrics)
    if args.output:
        path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps(report, indent=2, ensure_ascii=False))
    # A mismatch is a reported measurement, not an execution failure.
    return report


def convert(args):
    source, dest = Path(args.source).resolve(), Path(args.destination).resolve()
    if not source.is_file() or source.stat().st_size == 0:
        raise ValueError('Source .bag is missing or empty. Wait until the download finishes.')
    if source.suffix != '.bag': raise ValueError('Source must be a completed ROS 1 .bag file')
    if dest.exists(): raise ValueError('Destination already exists; refusing to overwrite it')
    tool = ROOT / '.venv-tools/bin/rosbags-convert'
    if not tool.exists():
        raise ValueError('Conversion tools are missing. Run bash scripts/setup_tools.sh')
    dest.parent.mkdir(parents=True, exist_ok=True)
    command = [str(tool), '--src', str(source), '--dst', str(dest), '--dst-storage', 'sqlite3',
               '--dst-version', '9', '--dst-typestore', 'ros2_jazzy']
    subprocess.run(command, check=True)
    metadata = read_yaml(dest/'metadata.yaml')['rosbag2_bagfile_information']
    print(f'Converted {metadata["message_count"]} messages to {dest}; original kept at {source}')


def info(args):
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from sensor_msgs.msg import PointCloud2
    reader=rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(Path(args.bag).resolve())),
                rosbag2_py.ConverterOptions('cdr','cdr'))
    topics=reader.get_all_topics_and_types()
    for topic in topics: print(f'{topic.name}: {topic.type}')
    selected=next((t for t in topics if t.name==args.topic),None)
    if selected is None: raise ValueError(f'Topic not found: {args.topic}')
    reader.set_filter(rosbag2_py.StorageFilter(topics=[args.topic]))
    if reader.has_next() and selected.type=='sensor_msgs/msg/PointCloud2':
        _,data,_=reader.read_next();msg=deserialize_message(data,PointCloud2)
        print('First cloud:',msg.width*msg.height,'points; fields:',[(f.name,f.datatype) for f in msg.fields])


def doctor(args):
    failures=[]
    checks={'ROS 2 Jazzy':Path('/opt/ros/jazzy/setup.bash').exists(),
            'Calibration executable':(ROOT/'install/fast_calib/lib/fast_calib/fast_calib').exists(),
            'ROS 1 converter (optional)':(ROOT/'.venv-tools/bin/rosbags-convert').exists()}
    for module in ('cv2','yaml','numpy','rclpy','rosbag2_py','sensor_msgs_py','fast_calib.msg'):
        try: importlib.import_module(module); checks[module]=True
        except ImportError: checks[module]=False
    for name,okay in checks.items():
        print(('OK      ' if okay else 'MISSING ')+name)
        if not okay and '(optional)' not in name: failures.append(name)
    if failures: raise RuntimeError('Missing prerequisites; run installer/build scripts')


def extract_image(args):
    import cv2
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    from sensor_msgs.msg import Image, CompressedImage, CameraInfo
    reader=rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(Path(args.bag).resolve())),
                rosbag2_py.ConverterOptions('cdr','cdr'))
    types={t.name:t.type for t in reader.get_all_topics_and_types()}
    msgtype=types.get(args.topic)
    if msgtype not in ('sensor_msgs/msg/Image','sensor_msgs/msg/CompressedImage'):
        raise ValueError('Image topic is missing or is not Image/CompressedImage')
    topics=[args.topic]+([args.camera_info_topic] if args.camera_info_topic else [])
    reader.set_filter(rosbag2_py.StorageFilter(topics=topics))
    image=None; info=None; image_index=0; stamp=None
    while reader.has_next():
        topic,data,timestamp=reader.read_next()
        if topic==args.camera_info_topic:
            info=deserialize_message(data,CameraInfo)
        elif topic==args.topic:
            if image_index==args.index:
                if msgtype.endswith('/CompressedImage'):
                    message=deserialize_message(data,CompressedImage)
                    image=cv2.imdecode(np.frombuffer(message.data,dtype=np.uint8),cv2.IMREAD_COLOR)
                else:
                    message=deserialize_message(data,Image)
                    channels={'bgr8':3,'rgb8':3,'mono8':1,'bgra8':4,'rgba8':4}.get(message.encoding)
                    if channels is None: raise ValueError('Unsupported image encoding '+message.encoding)
                    array=np.frombuffer(message.data,dtype=np.uint8).reshape(message.height,message.step)
                    array=array[:,:message.width*channels].reshape(message.height,message.width,channels)
                    if channels==1:image=cv2.cvtColor(array,cv2.COLOR_GRAY2BGR)
                    elif message.encoding=='rgb8':image=cv2.cvtColor(array,cv2.COLOR_RGB2BGR)
                    elif message.encoding=='rgba8':image=cv2.cvtColor(array,cv2.COLOR_RGBA2BGR)
                    elif message.encoding=='bgra8':image=cv2.cvtColor(array,cv2.COLOR_BGRA2BGR)
                    else:image=array.copy()
                stamp=timestamp
            image_index+=1
        if image is not None and (not args.camera_info_topic or info is not None):break
    if image is None: raise ValueError('Requested image index not found or image decoding failed')
    output=Path(args.image).resolve()
    if output.exists():raise ValueError('Output image exists; refusing overwrite')
    camera_output=None
    if args.camera_info_topic:
        if info is None:raise ValueError('No CameraInfo found on the requested topic')
        if info.distortion_model!='plumb_bob':raise ValueError('CameraInfo must use plumb_bob distortion')
        if (info.width,info.height)!=image.shape[1::-1]:raise ValueError('CameraInfo resolution differs from image')
        if len(info.d)>5 and any(abs(x)>1e-12 for x in info.d[5:]):raise ValueError('Only five distortion coefficients supported')
        d=list(info.d)+[0.]*(5-len(info.d))
        camera_output=dict(cam_model='Pinhole',cam_width=info.width,cam_height=info.height,
            cam_fx=info.k[0],cam_fy=info.k[4],cam_cx=info.k[2],cam_cy=info.k[5],
            cam_d0=d[0],cam_d1=d[1],cam_d2=d[2],cam_d3=d[3],cam_d4=d[4])
        if info.k[0]<=0 or info.k[4]<=0:raise ValueError('CameraInfo has no valid calibration')
        if not args.camera:raise ValueError('--camera output path is required when extracting CameraInfo')
        if Path(args.camera).exists():raise ValueError('Output camera YAML exists; refusing overwrite')
    output.parent.mkdir(parents=True,exist_ok=True)
    if not cv2.imwrite(str(output),image):raise RuntimeError('Image write failed')
    if camera_output:save_yaml(args.camera,camera_output)
    output.with_suffix(output.suffix+'.json').write_text(json.dumps(dict(bag=str(Path(args.bag).resolve()),
        topic=args.topic,frame_index=args.index,bag_timestamp_ns=stamp),indent=2)+'\n')
    print(f'Saved image {image.shape[1]}x{image.shape[0]} at bag timestamp {stamp}: {output}')


def demo(args):
    output=Path(args.output).resolve()
    if output.exists():raise ValueError('Demo output already exists; choose a new directory')
    subprocess.run(['/usr/bin/python3',str(ROOT/'scripts/make_demo.py'),str(output)],check=True)
    run(argparse.Namespace(params=str(output/'params.yaml'),reference=str(output/'reference.yaml'),
        debug=False,max_angle=.2,max_translation=.01))
    report=read_yaml(output/'comparison.json')
    if not report['within_thresholds']:raise RuntimeError('Synthetic demo is outside its acceptance limits')


def multi(args):
    folders=[Path(x).resolve() for x in args.scenes]
    if len(set(folders))!=3:raise ValueError('Use three DIFFERENT scene folders')
    output=Path(args.output).resolve()
    if output.exists():raise ValueError('Output exists; use a new folder')
    blocks=[]
    for folder in folders:
        lines=[x for x in (folder/'circle_center_record.txt').read_text().splitlines() if x.strip()]
        if len(lines)<3 or not lines[-3].startswith('time:'):
            raise ValueError(f'Invalid centre record in {folder}')
        blocks.append('\n'.join(lines[-3:]))
    output.mkdir(parents=True)
    (output/'circle_center_record.txt').write_text('\n'.join(blocks)+'\n')
    save_yaml(output/'effective_params.yaml',{'/**':{'ros__parameters':{'output_path':str(output)}}})
    executable=ROOT/'install/fast_calib/lib/fast_calib/multi_fast_calib'
    result=subprocess.run([str(executable),'--ros-args','--params-file',str(output/'effective_params.yaml')],
        text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (output/'run.log').write_text(result.stdout)
    print(result.stdout)
    if result.returncode:raise RuntimeError('Multi-scene calibration failed; see run.log')
    print('Multi-scene result:',output/'multi_calib_result.txt')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    p=commands.add_parser('extract-image',help='Extract an image and optional CameraInfo from a stationary rosbag2 recording')
    p.add_argument('bag');p.add_argument('image');p.add_argument('--topic',required=True)
    p.add_argument('--index',type=int,default=0);p.add_argument('--camera-info-topic');p.add_argument('--camera')
    p.set_defaults(func=extract_image)
    p=commands.add_parser('demo',help='Generate synthetic input and verify a complete calibration without sensors')
    p.add_argument('--output',default=str(ROOT/'output/demo'));p.set_defaults(func=demo)
    p=commands.add_parser('multi',help='Combine exactly three distinct calibrated scenes')
    p.add_argument('scenes',nargs=3);p.add_argument('--output',required=True);p.set_defaults(func=multi)
    p=commands.add_parser('doctor',help='Check environment');p.set_defaults(func=doctor)
    p=commands.add_parser('convert',help='Convert ROS 1 .bag to rosbag2; keep original')
    p.add_argument('source');p.add_argument('destination');p.set_defaults(func=convert)
    p=commands.add_parser('info',help='Inspect bag topics and LiDAR fields')
    p.add_argument('bag');p.add_argument('--topic',default='/livox/lidar');p.set_defaults(func=info)
    p=commands.add_parser('configure',help='Generate ROS 2 config from YOUR camera and target measurements')
    for name in ('camera','image','bag','target','output','params'):p.add_argument('--'+name,required=True)
    p.add_argument('--topic',default='/livox/lidar')
    p.add_argument('--bounds',nargs=6,type=float,required=True,metavar=('X_MIN','X_MAX','Y_MIN','Y_MAX','Z_MIN','Z_MAX'))
    p.add_argument('--force',action='store_true');p.set_defaults(func=configure)
    p=commands.add_parser('run',help='Calibrate one scene and optionally compare to a reference')
    p.add_argument('params');p.add_argument('--reference');p.add_argument('--debug',action='store_true')
    p.add_argument('--max-angle',type=float,default=1.);p.add_argument('--max-translation',type=float,default=.02)
    p.set_defaults(func=run)
    p=commands.add_parser('compare',help='Compare two extrinsic YAML files')
    p.add_argument('result');p.add_argument('reference');p.add_argument('--output')
    p.add_argument('--max-angle',type=float,default=1.);p.add_argument('--max-translation',type=float,default=.02)
    p.set_defaults(func=compare)
    args=parser.parse_args()
    try:
        args.func(args)
        return 0
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'ERROR: {exc}',file=sys.stderr)
        return 1


if __name__=='__main__':sys.exit(main())
