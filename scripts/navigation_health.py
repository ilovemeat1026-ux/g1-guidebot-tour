"""Humble sensor/localization health evidence for the velocity gateway."""
import math
import time

from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener, TransformException


class NavigationHealth:
    def __init__(self, node):
        self.node = node
        self.stamps = {}
        self.localization_ok = False
        self.buffer = Buffer()
        self.listener = TransformListener(self.buffer, node)
        self.subs = [
            node.create_subscription(Odometry, '/odom', self.odom, qos_profile_sensor_data),
            node.create_subscription(LaserScan, '/scan', self.scan, qos_profile_sensor_data),
            node.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self.localization, 10)]

    def stamp(self, header, key, frame, limit):
        ros_now = self.node.get_clock().now().nanoseconds
        source = header.stamp.sec*1000000000+header.stamp.nanosec
        age_ns = ros_now-source
        if header.frame_id != frame or source <= 0 or not 0 <= age_ns <= limit*1e9:
            self.stamps.pop(key, None)
            return False
        self.stamps[key] = time.monotonic_ns()-age_ns
        return True

    def odom(self, msg):
        if msg.child_frame_id != 'base_link':
            self.stamps.pop('odom_ns', None)
            return
        self.stamp(msg.header, 'odom_ns', 'odom', .5)

    def scan(self, msg):
        # Empty or fully invalid scans cannot establish obstacle perception.
        if not msg.ranges or not any(math.isfinite(v) and msg.range_min <= v <= msg.range_max
                                     for v in msg.ranges):
            self.stamps.pop('scan_ns', None)
            return
        self.stamp(msg.header, 'scan_ns', 'base_link', .5)

    def localization(self, msg):
        p, q, cov = msg.pose.pose.position, msg.pose.pose.orientation, msg.pose.covariance
        values = (p.x, p.y, q.x, q.y, q.z, q.w, cov[0], cov[7], cov[35])
        self.localization_ok = (all(math.isfinite(v) for v in values)
            and .9 < q.x*q.x+q.y*q.y+q.z*q.z+q.w*q.w < 1.1
            and 0 <= cov[0] <= .25 and 0 <= cov[7] <= .25 and 0 <= cov[35] <= .12)
        valid_stamp = self.stamp(msg.header, 'localization_ns', 'map', 5.)
        self.localization_ok = self.localization_ok and valid_stamp

    def snapshot(self):
        try:
            transform = self.buffer.lookup_transform('map', 'base_link', Time())
            self.stamp(transform.header, 'tf_ns', 'map', .5)
        except TransformException:
            self.stamps.pop('tf_ns', None)
        return dict(self.stamps, localization_ok=self.localization_ok)
