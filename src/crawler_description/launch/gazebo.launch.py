import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node

def generate_launch_description():
    # 1. 패키지 경로 설정
    pkg_path = get_package_share_directory('crawler_description')
    xacro_file = os.path.join(pkg_path, 'urdf', 'crawler.urdf.xacro')

    # 2. Robot State Publisher 설정 (Xacro -> URDF 변환)
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': Command(['xacro ', xacro_file]),
                     'use_sim_time': True}] # 시뮬레이션 시간 사용 필수
    )

    # 3. Gazebo 실행 (Classic)
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([os.path.join(
            get_package_share_directory('gazebo_ros'), 'launch', 'gazebo.launch.py')]),
    )

    # 4. 로봇 소환 (Spawn Entity)
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description',
                   '-entity', 'invertible_crawler',
                   '-z', '0.1'], # 바닥에 끼지 않게 z=0.1m 위에서 소환
        output='screen'
    )

    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        spawn_entity
    ])