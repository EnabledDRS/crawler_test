import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import JointState
from dynamixel_sdk import * # 다이나믹셀 주소 및 설정 (XM430-W210 기준)
ADDR_OPERATING_MODE = 11
ADDR_TORQUE_ENABLE = 64
ADDR_GOAL_VELOCITY = 104
ADDR_PRESENT_VELOCITY = 112
ADDR_PRESENT_POSITION = 132

PROTOCOL_VERSION = 2.0
BAUDRATE = 57600

class CrawlerController(Node):
    def __init__(self):
        super().__init__('crawler_node')

        # 1. 파라미터 선언 및 가져오기 (Launch 파일 연동)
        self.declare_parameter('device_name', '/dev/ttyUSB0')
        self.device_name = self.get_parameter('device_name').get_parameter_value().string_value
        
        self.declare_parameter('wheel_radius', 0.03)
        self.wheel_radius = self.get_parameter('wheel_radius').value

        self.declare_parameter('wheel_separation', 0.16)
        self.wheel_separation = self.get_parameter('wheel_separation').value

        self.get_logger().info(f"Connecting to {self.device_name}...")

        # 2. 하드웨어 설정
        self.left_id = 1
        self.right_id = 2
        self.port_handler = PortHandler(self.device_name)
        self.packet_handler = PacketHandler(PROTOCOL_VERSION)
        
        # 하드웨어 초기화 시도
        if not self.init_hardware():
            self.get_logger().fatal("Failed to initialize Dynamixel hardware.")
            # 노드 종료 또는 예외 처리 필요하지만, 여기서는 로그만 출력
        
        # 3. ROS 2 통신
        self.subscription = self.create_subscription(Twist, '/cmd_vel', self.cmd_vel_callback, 10)
        self.joint_state_pub = self.create_publisher(JointState, '/joint_states', 10)
        
        # 30Hz 타이머
        self.timer = self.create_timer(0.033, self.timer_callback)

    def init_hardware(self):
        if not self.port_handler.openPort():
            self.get_logger().error(f"Failed to open port: {self.device_name}")
            return False
        
        if not self.port_handler.setBaudRate(BAUDRATE):
            self.get_logger().error(f"Failed to set baudrate: {BAUDRATE}")
            return False

        for motor_id in [self.left_id, self.right_id]:
            # 토크 끄기 (설정 변경 전 필수)
            self.packet_handler.write1ByteTxRx(self.port_handler, motor_id, ADDR_TORQUE_ENABLE, 0)
            # 속도 제어 모드 설정
            self.packet_handler.write1ByteTxRx(self.port_handler, motor_id, ADDR_OPERATING_MODE, 1)
            # 토크 켜기
            comm_result, error = self.packet_handler.write1ByteTxRx(self.port_handler, motor_id, ADDR_TORQUE_ENABLE, 1)
            
            if comm_result != COMM_SUCCESS:
                self.get_logger().error(f"Motor {motor_id} Setup Failed: {self.packet_handler.getTxRxResult(comm_result)}")
                return False
                
        self.get_logger().info("Dynamixel motors ready.")
        return True

    def cmd_vel_callback(self, msg):
        v = msg.linear.x
        w = msg.angular.z

        vel_l = (v - (w * self.wheel_separation / 2.0)) / self.wheel_radius
        vel_r = (v + (w * self.wheel_separation / 2.0)) / self.wheel_radius

        # RPM 변환 및 정수형 변환
        dy_vel_l = int(vel_l * 41.698)
        dy_vel_r = int(vel_r * 41.698)

        # 쓰기 명령 (에러 체크 생략하여 속도 확보)
        self.packet_handler.write4ByteTxRx(self.port_handler, self.left_id, ADDR_GOAL_VELOCITY, dy_vel_l)
        self.packet_handler.write4ByteTxRx(self.port_handler, self.right_id, ADDR_GOAL_VELOCITY, dy_vel_r)

    def timer_callback(self):
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = ['left_sprocket_joint', 'right_sprocket_joint']
        
        positions = []
        velocities = []

        for motor_id in [self.left_id, self.right_id]:
            # 읽기
            p_data, res_p, _ = self.packet_handler.read4ByteTxRx(self.port_handler, motor_id, ADDR_PRESENT_POSITION)
            v_data, res_v, _ = self.packet_handler.read4ByteTxRx(self.port_handler, motor_id, ADDR_PRESENT_VELOCITY)

            if res_p != COMM_SUCCESS or res_v != COMM_SUCCESS:
                # 읽기 실패 시 이전 값 유지 혹은 0 처리 (여기선 0.0)
                positions.append(0.0)
                velocities.append(0.0)
                continue

            # [중요] Unsigned 32bit -> Signed 32bit 변환 (2의 보수 처리)
            p_data = self.unsigned32_to_signed32(p_data)
            v_data = self.unsigned32_to_signed32(v_data)

            # 단위 변환
            positions.append(p_data * (2.0 * 3.141592 / 4096.0))
            velocities.append(v_data / 41.698)

        msg.position = positions
        msg.velocity = velocities
        self.joint_state_pub.publish(msg)

    def unsigned32_to_signed32(self, number):
        """32비트 부호 없는 정수를 부호 있는 정수로 변환"""
        if number & (1 << 31):
            return number - (1 << 32)
        return number

def main(args=None):
    rclpy.init(args=args)
    node = CrawlerController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        # 안전 종료: 토크 해제
        node.packet_handler.write4ByteTxRx(node.port_handler, node.left_id, ADDR_GOAL_VELOCITY, 0)
        node.packet_handler.write4ByteTxRx(node.port_handler, node.right_id, ADDR_GOAL_VELOCITY, 0)
        node.packet_handler.write1ByteTxRx(node.port_handler, node.left_id, ADDR_TORQUE_ENABLE, 0)
        node.packet_handler.write1ByteTxRx(node.port_handler, node.right_id, ADDR_TORQUE_ENABLE, 0)
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
