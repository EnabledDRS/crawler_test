import os
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    """Launch control nodes (for Jetson or PC-based high-level control)"""
    crawler_bringup_dir = get_package_share_directory('crawler_bringup')
    config_dir = os.path.join(crawler_bringup_dir, 'config')

    crawler_brain_node = Node(
        package='crawler_controller',
        executable='crawler_brain',
        name='crawler_brain',
        parameters=[os.path.join(config_dir, 'robot_params.yaml')],
        output='screen'
    )

    crawler_gui_node = Node(
        package='crawler_controller',
        executable='crawler_gui',
        name='crawler_gui',
        output='screen'
    )

    return LaunchDescription([
        crawler_brain_node,
        crawler_gui_node,
    ])
