# Offline decoding schema matching Livox ROS driver 2 CustomMsg (CDR).
# These internal types are not published as Livox driver topics.
std_msgs/Header header
uint64 timebase
uint32 point_num
uint8 lidar_id
uint8[3] rsvd
CustomPoint[] points
