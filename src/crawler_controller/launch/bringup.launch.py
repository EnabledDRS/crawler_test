from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # 1. 모터 제어 노드
        Node(
            package='crawler_controller',
            executable='motor_driver',
            name='motor_driver',
            parameters=[{'device_name': '/dev/ttyACM0'}]
        ),
        # 2. IMU 수집 노드
        Node(
            package='crawler_hardware',
            executable='imu_reader',
            name='imu_reader'
        ),
        # 3. 통합 제어 로직 (반전 주행 처리)
        Node(
            package='crawler_controller',
            executable='crawler_manager',
            name='crawler_manager'
        )
    ])