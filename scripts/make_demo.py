#!/usr/bin/env python3
"""Deterministic synthetic board for installation verification; not real sensor data."""
import cv2
import numpy as np
import rosbag2_py
from pathlib import Path
from rclpy.serialization import serialize_message
from sensor_msgs_py.point_cloud2 import create_cloud_xyz32
from std_msgs.msg import Header
import sys
import yaml

root=Path(sys.argv[1]).resolve()
root.mkdir(parents=True)
image=np.full((600,800,3),255,np.uint8)
dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
fx=900.; dist=3.
for marker_id,x,y in [(1,-.55,.35),(2,.55,.35),(4,.55,-.35),(3,-.55,-.35)]:
 u=round(400+fx*x/dist);v=round(300-fx*y/dist)
 marker=cv2.aruco.drawMarker(dictionary,marker_id,60)
 image[v-30:v+30,u-30:u+30]=cv2.cvtColor(marker,cv2.COLOR_GRAY2BGR)
cv2.imwrite(str(root/'image.png'),image)
y,z=np.meshgrid(np.arange(-.7,.701,.0075),np.arange(-.5,.501,.0075))
keep=np.ones(y.shape,dtype=bool)
for cy in [-.25,.25]:
 for cz in [-.2,.2]: keep &= ((y-cy)**2+(z-cz)**2)>.12**2
points=np.column_stack([np.full(keep.sum(),3.),y[keep],z[keep]]).astype(np.float32)
msg=create_cloud_xyz32(Header(frame_id='lidar'),points)
writer=rosbag2_py.SequentialWriter()
writer.open(rosbag2_py.StorageOptions(uri=str(root/'bag'),storage_id='sqlite3'),rosbag2_py.ConverterOptions('cdr','cdr'))
writer.create_topic(rosbag2_py.TopicMetadata(id=0,name='/lidar',type='sensor_msgs/msg/PointCloud2',serialization_format='cdr'))
writer.write('/lidar',serialize_message(msg),1)
del writer
params={'fx':fx,'fy':fx,'cx':400.,'cy':300.,'k1':0.,'k2':0.,'p1':0.,'p2':0.,'marker_size':.2,'delta_width_qr_center':.55,'delta_height_qr_center':.35,'delta_width_circles':.5,'delta_height_circles':.4,'circle_radius':.12,'x_min':2.5,'x_max':3.5,'y_min':-.8,'y_max':.8,'z_min':-.6,'z_max':.6,'bag_path':str(root/'bag'),'image_path':str(root/'image.png'),'lidar_topic':'/lidar','output_path':str(root),'publish_debug':False}
(root/'params.yaml').write_text(yaml.safe_dump({'/**':{'ros__parameters':params}}))

(root/'reference.yaml').write_text(yaml.safe_dump({'Rcl':[0.,-1.,0.,0.,0.,-1.,1.,0.,0.], 'Pcl':[0.,0.,0.]}))
print('Synthetic inputs generated in',root)
