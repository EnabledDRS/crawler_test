#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
import serial
import math

class EBIMUNode(Node):
    def __init__(self):
        super().__init__('ebimu_node')
        
        # 1. 파라미터 선언 (기본값 설정)
        # 런치 파일에서 port:=/dev/ttyACM1 등으로 변경 가능하게 함
        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baudrate', 115200)
        self.declare_parameter('frame_id', 'imu_link')

        self.port = self.get_parameter('port').value
        self.baudrate = self.get_parameter('baudrate').value
        self.frame_id = self.get_parameter('frame_id').value

        # 2. 시리얼 연결 시도
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=0.1) # timeout을 짧게 주어 블로킹 방지
            self.get_logger().info(f'EBIMU connected to {self.port} at {self.baudrate}')
        except serial.SerialException as e:
            self.get_logger().error(f'Failed to connect to {self.port}: {e}')
            # 연결 실패 시 노드를 종료하거나 재시도 로직 필요 (여기선 안전하게 종료 유도)
            raise SystemExit

        # 3. 토픽 발행 (QoS는 기본 10)
        self.publisher_ = self.create_publisher(Imu, 'imu/data', 10)
        
        # 100Hz 타이머
        self.create_timer(0.01, self.read_and_publish)

    def read_and_publish(self):
        if not self.ser.is_open:
            return

        try:
            # 버퍼에 데이터가 있을 때만 읽기
            if self.ser.in_waiting > 0:
                line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                
                if not line:
                    return

                # EBIMU 데이터 파싱 ('*' 제거)
                if line.startswith('*'):
                    line = line[1:]
                
                parts = line.split(',')
                
                # 데이터 길이 검증 (최소 6개: R, P, Y, Ax, Ay, Az)
                if len(parts) >= 6:
                    data = []
                    try:
                        data = [float(x) for x in parts if x.strip()]
                    except ValueError:
                        return # 숫자가 아닌 데이터가 섞여 있으면 무시

                    msg = Imu()
                    msg.header.stamp = self.get_clock().now().to_msg()
                    msg.header.frame_id = self.frame_id

                    # [중요] EBIMU 출력 순서가 Roll, Pitch, Yaw, AccX, AccY, AccZ 라고 가정
                    # 단위 변환: g -> m/s^2
                    msg.linear_acceleration.x = data[3] * 9.80665
                    msg.linear_acceleration.y = data[4] * 9.80665
                    msg.linear_acceleration.z = data[5] * 9.80665
                    
                    # (선택) 각속도(Gyro) 데이터가 있다면 추가 (data[6]~ 등)
                    # msg.angular_velocity.x = ...

                    # (선택) Orientation(Quaternion) 계산 필요 시 
                    # Roll, Pitch, Yaw(data[0:3])를 쿼터니언으로 변환하여 msg.orientation에 할당 추천

                    self.publisher_.publish(msg)

        except Exception as e:
            self.get_logger().warn(f'Error reading IMU: {e}')

def main(args=None):
    rclpy.init(args=args)
    try:
        node = EBIMUNode()
        rclpy.spin(node)
    except SystemExit:
        pass
    except KeyboardInterrupt:
        pass
    finally:
        rclpy.shutdown()
