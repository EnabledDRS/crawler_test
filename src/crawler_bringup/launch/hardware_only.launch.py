import os
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    """Launch only the hardware drivers (for PC control)"""
    crawler_bringup_dir = get_package_share_directory('crawler_bringup')
    config_dir = os.path.join(crawler_bringup_dir, 'config')

    ebimu_node = Node(
        package='crawler_hardware',
        executable='ebimu_node',
        name='ebimu_node',
        parameters=[os.path.join(config_dir, 'hardware_params.yaml')],
        output='screen'
    )

    dynamixel_controller_node = Node(
        package='crawler_controller',
        executable='crawler_node',
        name='crawler_controller',
        parameters=[os.path.join(config_dir, 'hardware_params.yaml')],
        output='screen'
    )

    return LaunchDescription([
        ebimu_node,
        dynamixel_controller_node,
    ])
