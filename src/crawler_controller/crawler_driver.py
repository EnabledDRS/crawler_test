import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, String
from sensor_msgs.msg import Imu
import serial
import threading
import time
import math

class CrawlerBrain(Node):
    def __init__(self):
        super().__init__('crawler_brain')
        
        # 1. 파라미터 및 변수 초기화
        self.declare_parameter('port', '/dev/ttyACM0')
        self.port = self.get_parameter('port').value
        
        # 쿼터니언 변수 (초기값)
        self.qw, self.qx, self.qy, self.qz = 1.0, 0.0, 0.0, 0.0
        
        # 제어 변수 (기존 코드 값 반영)
        self.target_heading = 0.0 # 목표 각도 (도)
        self.Kp_turn = 600.0      # 회전 게인
        self.MAX_SPEED = 200.0    # 최대 속도
        self.BASE_SPEED = 100.0   # (기존 코드에 없어서 임의 설정, 필요시 수정)
        
        # 시리얼 연결
        try:
            self.ser = serial.Serial(self.port, 115200, timeout=0.05)
            self.get_logger().info(f"OpenCR Connected: {self.port}")
        except Exception as e:
            self.get_logger().error(f"Serial Fail: {e}")
            raise SystemExit

        # 2. ROS 통신
        # 목표 각도 설정용 토픽 (예: ros2 topic pub /target_heading std_msgs/msg/Float32 "{data: 90.0}")
        self.sub_heading = self.create_subscription(Float32, '/target_heading', self.heading_cb, 10)
        self.pub_imu = self.create_publisher(Imu, '/imu/data', 10)
        
        # 3. 제어 루프 (20Hz = 0.05초)
        self.create_timer(0.05, self.control_loop)

        # 4. 데이터 수신 쓰레드
        self.running = True
        self.thread = threading.Thread(target=self.serial_read_loop)
        self.thread.start()

    def heading_cb(self, msg):
        self.target_heading = msg.data
        self.get_logger().info(f"New Target: {self.target_heading}")

    def serial_read_loop(self):
        while self.running and rclpy.ok():
            if self.ser.in_waiting:
                try:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line.startswith("IMU:"):
                        # "IMU:*qw,qx,qy,qz" 형태 파싱
                        raw = line.replace("IMU:", "").replace("*", "")
                        parts = raw.split(',')
                        if len(parts) >= 4:
                            # 쿼터니언 업데이트
                            self.qw = float(parts[0])
                            self.qx = float(parts[1])
                            self.qy = float(parts[2])
                            self.qz = float(parts[3])
                            
                            # (선택) ROS Imu 메시지 발행
                            msg = Imu()
                            msg.header.stamp = self.get_clock().now().to_msg()
                            msg.header.frame_id = "imu_link"
                            msg.orientation.w = self.qw
                            msg.orientation.x = self.qx
                            msg.orientation.y = self.qy
                            msg.orientation.z = self.qz
                            self.pub_imu.publish(msg)
                except:
                    pass
            time.sleep(0.001)

    # [핵심] 기존 아두이노의 controlMotorQuaternion 함수를 파이썬으로 이식
    def control_loop(self):
        # 1. 목표 방향 벡터 생성
        rad = self.target_heading * math.pi / 180.0
        target_x = math.cos(rad)
        target_y = math.sin(rad)

        # 2. 로봇의 '왼쪽 옆구리(Body Y)' 벡터 계산 (기존 수식 그대로)
        body_y_x = 2.0 * (self.qx * self.qy - self.qw * self.qz)
        body_y_y = 1.0 - 2.0 * (self.qx * self.qx + self.qz * self.qz)

        # 3. 로봇의 '정면(Body X)' 벡터 계산
        body_x_x = 1.0 - 2.0 * (self.qy * self.qy + self.qz * self.qz)
        body_x_y = 2.0 * (self.qx * self.qy + self.qw * self.qz)

        # 4. 오차 계산 (내적)
        error = (target_x * body_y_x) + (target_y * body_y_y)
        front_dot = (target_x * body_x_x) + (target_y * body_x_y)

        # 5. 후면 목표 처리
        if front_dot < 0:
            if error > 0: error = 1.0
            else: error = -1.0

        # 6. 제어량 계산
        turn_speed = error * self.Kp_turn
        
        # 전진 속도 가변 제어
        current_fwd_speed = 0.0
        if front_dot > 0:
            current_fwd_speed = self.BASE_SPEED * front_dot # BASE_SPEED는 100정도 임의 설정

        # 속도 제한
        if turn_speed > self.MAX_SPEED: turn_speed = self.MAX_SPEED
        elif turn_speed < -self.MAX_SPEED: turn_speed = -self.MAX_SPEED

        # 7. 모터 믹싱
        left_cmd = current_fwd_speed - turn_speed
        right_cmd = current_fwd_speed + turn_speed

        # 최종 전송
        self.send_motor_cmd(left_cmd, right_cmd)

    def send_motor_cmd(self, l, r):
        cmd = f"{l:.2f},{r:.2f}\n"
        try:
            self.ser.write(cmd.encode())
        except:
            pass

    def stop(self):
        self.running = False
        self.send_motor_cmd(0, 0)
        self.ser.close()

def main(args=None):
    rclpy.init(args=args)
    node = CrawlerBrain()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop()
        node.destroy_node()
        rclpy.shutdown()