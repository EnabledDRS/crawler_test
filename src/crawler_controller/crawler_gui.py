#!/usr/bin/env python3

import sys
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Imu
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QSlider
from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

# ROS 2 노드를 별도 스레드로 분리 (GUI 멈춤 방지)
class RosWorker(QThread):
    imu_signal = pyqtSignal(float, float) # Roll, Pitch 전달

    def __init__(self):
        super().__init__()
        self.node = rclpy.create_node('crawler_gui_node')
        self.pub = self.node.create_publisher(Twist, '/cmd_vel', 10)
        self.sub = self.node.create_subscription(Imu, '/imu/data', self.imu_callback, 10)
        self.running = True

    def imu_callback(self, msg):
        # 쿼터니언 -> 오일러 변환 (간략화)
        # 실제로는 tf_transformations 등을 쓰지만 여기선 가속도 기반 근사값 사용 가능
        # 시각화를 위해 원본 가속도 값만 일단 보냄 (필요 시 수정)
        acc_x = msg.linear_acceleration.x
        acc_y = msg.linear_acceleration.y
        self.imu_signal.emit(acc_x, acc_y)

    def run(self):
        while self.running and rclpy.ok():
            rclpy.spin_once(self.node, timeout_sec=0.1)

    def publish_cmd(self, v, w):
        msg = Twist()
        msg.linear.x = float(v)
        msg.angular.z = float(w)
        self.pub.publish(msg)

    def stop(self):
        self.running = False
        self.node.destroy_node()

class CrawlerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Crawler Control Panel")
        self.setGeometry(100, 100, 400, 300)
        
        # ROS 워커 시작
        self.ros_thread = RosWorker()
        self.ros_thread.imu_signal.connect(self.update_imu_display)
        self.ros_thread.start()

        # UI 초기화
        self.linear_speed = 0.1
        self.angular_speed = 0.5
        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()

        # 1. 상태 모니터링 섹션
        self.lbl_status = QLabel("IMU Data: Waiting...")
        self.lbl_status.setFont(QFont("Arial", 12, QFont.Bold))
        self.lbl_status.setAlignment(Qt.AlignCenter)
        self.lbl_status.setStyleSheet("background-color: #333; color: #0f0; padding: 10px;")
        layout.addWidget(self.lbl_status)

        # 2. 속도 조절 슬라이더
        speed_layout = QHBoxLayout()
        lbl_speed = QLabel("Max Speed:")
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(1, 10) # 0.1 ~ 1.0 m/s
        self.slider.setValue(1)
        self.slider.valueChanged.connect(self.update_speed_limit)
        self.lbl_speed_val = QLabel("0.1 m/s")
        
        speed_layout.addWidget(lbl_speed)
        speed_layout.addWidget(self.slider)
        speed_layout.addWidget(self.lbl_speed_val)
        layout.addLayout(speed_layout)

        # 3. 조종 버튼 (Grid 형태)
        btn_layout = QVBoxLayout()
        
        btn_up = QPushButton("Forward (W)")
        btn_down = QPushButton("Backward (S)")
        btn_left = QPushButton("Left (A)")
        btn_right = QPushButton("Right (D)")
        btn_stop = QPushButton("STOP (Space)")

        btn_stop.setStyleSheet("background-color: red; color: white; font-weight: bold;")

        # 버튼 이벤트 연결
        btn_up.clicked.connect(lambda: self.move(self.linear_speed, 0.0))
        btn_down.clicked.connect(lambda: self.move(-self.linear_speed, 0.0))
        btn_left.clicked.connect(lambda: self.move(0.0, self.angular_speed))
        btn_right.clicked.connect(lambda: self.move(0.0, -self.angular_speed))
        btn_stop.clicked.connect(lambda: self.move(0.0, 0.0))

        layout.addWidget(btn_up)
        h_layout = QHBoxLayout()
        h_layout.addWidget(btn_left)
        h_layout.addWidget(btn_right)
        layout.addLayout(h_layout)
        layout.addWidget(btn_down)
        layout.addWidget(btn_stop)

        central_widget.setLayout(layout)

    def update_speed_limit(self):
        val = self.slider.value() / 10.0
        self.linear_speed = val
        self.lbl_speed_val.setText(f"{val} m/s")

    def move(self, v, w):
        self.ros_thread.publish_cmd(v, w)

    def update_imu_display(self, x, y):
        # 간단히 가속도 X, Y 값만 표시 (기울어짐 확인용)
        self.lbl_status.setText(f"IMU Acc | X: {x:.2f} | Y: {y:.2f}")

    # 키보드 제어 (WASD)
    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_W:
            self.move(self.linear_speed, 0.0)
        elif key == Qt.Key_S:
            self.move(-self.linear_speed, 0.0)
        elif key == Qt.Key_A:
            self.move(0.0, self.angular_speed)
        elif key == Qt.Key_D:
            self.move(0.0, -self.angular_speed)
        elif key == Qt.Key_Space:
            self.move(0.0, 0.0)

    def closeEvent(self, event):
        self.ros_thread.stop()
        self.ros_thread.wait()
        event.accept()

def main():
    rclpy.init()
    app = QApplication(sys.argv)
    window = CrawlerWindow()
    window.show()
    
    try:
        sys.exit(app.exec_())
    finally:
        rclpy.shutdown()

if __name__ == '__main__':
    main()