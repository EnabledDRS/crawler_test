import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node

def generate_launch_description():
    # 패키지 경로 설정
    pkg_description = get_package_share_directory('crawler_description')

    # xacro 파일 경로 설정
    xacro_file = os.path.join(pkg_description, 'urdf', 'crawler.urdf.xacro')

    # Robot State Publisher 노드: Xacro를 URDF로 변환하여 로봇 모델을 발행
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': Command(['xacro ', xacro_file])
        }]
    )

    # Joint State Publisher GUI 노드: 관절 제어 GUI (나중에 모터 추가 시 유용)
    joint_state_publisher_gui_node = Node(
        package='joint_state_publisher_gui',
        executable='joint_state_publisher_gui'
    )

    # RViz2 실행 노드
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen'
    )

    return LaunchDescription([
        robot_state_publisher_node,
        joint_state_publisher_gui_node,
        rviz_node
    ])