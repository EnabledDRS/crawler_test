import os
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    # Get config directory
    crawler_bringup_dir = get_package_share_directory('crawler_bringup')
    config_dir = os.path.join(crawler_bringup_dir, 'config')

    # Launch arguments
    robot_config_arg = DeclareLaunchArgument(
        'robot_config',
        default_value=os.path.join(config_dir, 'robot_params.yaml'),
        description='Path to robot configuration file'
    )

    hardware_config_arg = DeclareLaunchArgument(
        'hardware_config',
        default_value=os.path.join(config_dir, 'hardware_params.yaml'),
        description='Path to hardware configuration file'
    )

    # Nodes
    ebimu_node = Node(
        package='crawler_hardware',
        executable='ebimu_node',
        name='ebimu_node',
        parameters=[
            os.path.join(config_dir, 'hardware_params.yaml')
        ],
        output='screen'
    )

    crawler_brain_node = Node(
        package='crawler_controller',
        executable='crawler_brain',
        name='crawler_brain',
        parameters=[
            os.path.join(config_dir, 'robot_params.yaml')
        ],
        output='screen'
    )

    crawler_controller_node = Node(
        package='crawler_controller',
        executable='crawler_node',
        name='crawler_controller',
        parameters=[
            os.path.join(config_dir, 'hardware_params.yaml')
        ],
        output='screen'
    )

    # GUI node (optional, can be disabled)
    crawler_gui_node = Node(
        package='crawler_controller',
        executable='crawler_gui',
        name='crawler_gui',
        output='screen'
    )

    return LaunchDescription([
        robot_config_arg,
        hardware_config_arg,
        ebimu_node,
        crawler_brain_node,
        crawler_controller_node,
        crawler_gui_node,
    ])
