import socket
import threading
import re
import time
from collections import deque
import pyqtgraph as pg
from pyqtgraph.Qt import QtWidgets, QtCore
from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout

PORT = 5005
ESP32_IP = "10.225.53.190"

MAX_LEN = 300 
time_data = deque(maxlen=MAX_LEN)
roll_data = deque(maxlen=MAX_LEN)
pitch_data = deque(maxlen=MAX_LEN)
yaw_data = deque(maxlen=MAX_LEN)
inv_data = deque(maxlen=MAX_LEN)

start_time = time.time()

def udp_receiver():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", PORT))
    pattern = re.compile(r'R:([-\d.]+),P:([-\d.]+),Y:([-\d.]+)')
    
    while True:
        data, addr = sock.recvfrom(1024)
        raw_text = data.decode(errors='ignore').strip()
        
        match = pattern.search(raw_text)
        if match:
            r = float(match.group(1))
            p = float(match.group(2))
            y = float(match.group(3))
            
            current_t = time.time() - start_time
            
            time_data.append(current_t)
            roll_data.append(r)
            pitch_data.append(p)
            yaw_data.append(y)
            inv_data.append(360 if abs(r) > 90 else 0)

def command_input():
    udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    session = PromptSession()
    
    with patch_stdout():
        print("=== 양면 주행 무한궤도 제어 및 RPY 모니터링 ===")
        print("- 보정 명령: z(영점 보정 시작), x(보정 완료 및 모터 기동)")
        print("- 수동 제어: w(전진), a(좌회전), s(후진), d(우회전), q(정지)")
        print("- 헤딩 락 제어: ww(현재 헤딩 유지 전진), ss(현재 헤딩 유지 후진)")
        print("- 헤딩 제어: 1~360 정수 입력 (최단 거리 선회)")
        print("- 종료: 그래프 창을 닫으십시오.")

    while True:
        with patch_stdout():
            cmd = session.prompt("> ").strip().lower()
            
        if cmd == 'exit':
            with patch_stdout():
                print("프로그램을 종료하려면 팝업된 그래프 창을 닫으십시오.")
            
        # z, x 명령 추가 및 개행문자 포함 전송
        elif cmd in ['z', 'x', 'w', 'a', 's', 'd', 'q', 'ww', 'ss']:
            udp_sock.sendto((cmd + '\n').encode(), (ESP32_IP, PORT))
            
        elif cmd.isdigit():
            angle = int(cmd)
            if 1 <= angle <= 360:
                udp_sock.sendto((f"H{angle}\n").encode(), (ESP32_IP, PORT))
            else:
                with patch_stdout():
                    print("오류: 1~360 사이의 정수만 입력 가능합니다.")

def update_plot():
    if len(time_data) > 0:
        t = list(time_data)
        r_list = list(roll_data)
        p_list = list(pitch_data)
        y_list = list(yaw_data)
        i_list = list(inv_data)
        
        # 스레드 간 데이터 삽입 시차로 인한 배열 길이 불일치 방지
        min_len = min(len(t), len(r_list), len(p_list), len(y_list), len(i_list))
        
        if min_len > 0:
            curve_r.setData(t[:min_len], r_list[:min_len])
            curve_p.setData(t[:min_len], p_list[:min_len])
            curve_y.setData(t[:min_len], y_list[:min_len])
            curve_inv.setData(t[:min_len], i_list[:min_len])

if __name__ == '__main__':
    threading.Thread(target=udp_receiver, daemon=True).start()
    threading.Thread(target=command_input, daemon=True).start()

    app = QtWidgets.QApplication([])
    win = pg.GraphicsLayoutWidget(show=True, title="Real-Time RPY Data")
    win.resize(1000, 800)
    
    plot_rp = win.addPlot(title="Roll & Pitch")
    plot_rp.addLegend()
    plot_rp.showGrid(x=True, y=True)
    plot_rp.setYRange(-190, 190)
    plot_rp.setLabel('left', 'Angle', units='Degree')
    curve_r = plot_rp.plot(pen=pg.mkPen('r', width=2), name="Roll")
    curve_p = plot_rp.plot(pen=pg.mkPen('g', width=2), name="Pitch")

    win.nextRow()

    plot_y = win.addPlot(title="Yaw & Inversion Status")
    plot_y.addLegend()
    plot_y.showGrid(x=True, y=True)
    plot_y.setYRange(-20, 380)
    plot_y.setLabel('bottom', 'Time', units='s')
    plot_y.setLabel('left', 'Angle / Status')
    curve_y = plot_y.plot(pen=pg.mkPen('c', width=2), name="Yaw (0-360)")
    curve_inv = plot_y.plot(pen=pg.mkPen('m', width=2, style=QtCore.Qt.DashLine), name="Inverted (360=Yes, 0=No)")

    timer = QtCore.QTimer()
    timer.timeout.connect(update_plot)
    timer.start(30)

    app.exec_()