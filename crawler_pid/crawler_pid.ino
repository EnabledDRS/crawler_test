#include <math.h>
#include <Dynamixel2Arduino.h>

// --- 다이나믹셀(Dynamixel) 설정 ---
#define DXL_SERIAL   Serial3
const uint8_t DXL_DIR_PIN = 84; 

const uint8_t LEFT_ID = 1;      
const uint8_t RIGHT_ID = 2;     
const float DXL_PROTOCOL_VERSION = 2.0;

Dynamixel2Arduino dxl(DXL_SERIAL, DXL_DIR_PIN);

// --- 시스템 상태 관리 변수 ---
enum SystemState { IDLE, CALIBRATING, RUNNING };
SystemState sys_state = IDLE;

// --- 센서 데이터 변수 ---
float current_roll = 0.0, current_pitch = 0.0, current_yaw = 0.0;
bool is_inverted = false;

// --- 시리얼 통신 비동기 버퍼 ---
String imuBuffer = "";
String cmdBuffer = "";

// --- 주행 제어 모드 및 변수 ---
enum DriveMode { STOP, MANUAL_LIN, MANUAL_ANG, HEADING_LOCK_LIN, HEADING_TURN };
DriveMode current_mode = STOP;

float target_heading = 0.0;
float manual_lin_vel = 0.0; 
float manual_ang_vel = 0.0; 

// --- PID 제어 및 시간 동기화용 변수 ---
float Kp_yaw = 0.015;   // 비례 게인 (10도 오차 시 0.15 각속도)
float Ki_yaw = 0.000;   // 적분 게인 (발산 방지를 위해 현재 0으로 차단)
float Kd_yaw = 0.002;   // 미분 게인 (오버슈트 억제용 댐핑)
float threshold_deg = 2.0; 

float integral_err = 0.0;
float prev_err = 0.0;
unsigned long prev_time = 0;
const float INTEGRAL_LIMIT = 50.0; // 적분 누적(Windup) 방지 제한값

// 제어 루프 주기 (ms)
const unsigned long CONTROL_DT_MS = 20; 

// --- 모터 속도 제어 함수 ---
void setMotorVelocity(float lin_v, float ang_v) {
  if (sys_state != RUNNING) return;

  // 기체가 뒤집힌 상태일 경우 조작 방향 반전
  if (is_inverted) {
    lin_v = -lin_v; 
    ang_v = -ang_v; 
  }
  
  float speed_gain = 50.0; 
  float left_vel_rpm = (lin_v - ang_v) * speed_gain;
  float right_vel_rpm = (lin_v + ang_v) * speed_gain;

  // 다이나믹셀에 속도 명령 하달 (우측 모터는 역방향 장착 고려)
  dxl.setGoalVelocity(LEFT_ID, left_vel_rpm, UNIT_RPM);
  dxl.setGoalVelocity(RIGHT_ID, -right_vel_rpm, UNIT_RPM); 
}

void setup() {
  Serial.begin(115200);   // PC 디버깅
  Serial1.begin(115200);  // IMU 센서 통신
  Serial2.begin(115200);  // 상위 제어기(또는 ESP32) 명령어 통신

  // 다이나믹셀 초기화
  dxl.begin(115200);
  dxl.setPortProtocolVersion(DXL_PROTOCOL_VERSION);
  dxl.ping(LEFT_ID);
  dxl.ping(RIGHT_ID);
  
  dxl.torqueOff(LEFT_ID);
  dxl.torqueOff(RIGHT_ID);
  dxl.setOperatingMode(LEFT_ID, OP_VELOCITY);
  dxl.setOperatingMode(RIGHT_ID, OP_VELOCITY);

  prev_time = millis();
}

void loop() {
  // 1. IMU 데이터 수신 및 자세 산출
  while (Serial1.available()) {
    char c = (char)Serial1.read();
    if (c == '\n') {
      String imuString = imuBuffer;
      imuBuffer = ""; 
      
      int startIdx = imuString.indexOf('*');
      if (startIdx != -1) {
        String data = imuString.substring(startIdx + 1);
        float q[4];
        for (int i = 0; i < 3; i++) {
          int commaIdx = data.indexOf(',');
          if (commaIdx != -1) {
            q[i] = data.substring(0, commaIdx).toFloat();
            data = data.substring(commaIdx + 1);
          }
        }
        q[3] = data.toFloat();

        // 쿼터니언을 오일러 각도로 변환
        float qw = q[0], qx = q[1], qy = q[2], qz = q[3];
        float roll  = atan2(2*(qw*qx + qy*qz), 1 - 2*(qx*qx + qy*qy));
        float sinp  = 2*(qw*qy - qz*qx);
        float pitch = (abs(sinp) >= 1) ? copysign(M_PI/2, sinp) : asin(sinp);
        float yaw   = atan2(2*(qw*qz + qx*qy), 1 - 2*(qy*qy + qz*qz));

        current_roll  = roll * 180.0 / M_PI;
        current_pitch = pitch * 180.0 / M_PI;
        
        // 시계 방향(CW) 부호 반전 및 하드웨어 180도 장착 오차 보상 적용
        current_yaw = -(yaw * 180.0 / M_PI) + 180.0;

        // 0 ~ 360도 범위로 정규화
        while (current_yaw < 0.0) current_yaw += 360.0;
        while (current_yaw >= 360.0) current_yaw -= 360.0;

        // Roll 각도가 90도를 초과하면 뒤집힌 상태로 간주
        is_inverted = (abs(current_roll) > 90.0);

        // 상위 제어기로 자세 데이터 전송
        Serial2.print("R:"); Serial2.print(current_roll, 2);
        Serial2.print(",P:"); Serial2.print(current_pitch, 2);
        Serial2.print(",Y:"); Serial2.println(current_yaw, 2);
      }
    } else {
      imuBuffer += c; 
    }
  }

  // 2. 명령 수신 및 모드 결정
  while (Serial2.available()) {
    char c = (char)Serial2.read();
    if (c == '\n') {
      String cmd = cmdBuffer;
      cmdBuffer = ""; 
      cmd.trim(); 
      
      if (cmd == "z") {
        sys_state = CALIBRATING;
        current_mode = STOP;
        dxl.torqueOff(LEFT_ID); 
        dxl.torqueOff(RIGHT_ID);
      } 
      else if (cmd == "x") {
        sys_state = RUNNING;
        dxl.torqueOn(LEFT_ID); 
        dxl.torqueOn(RIGHT_ID);
      } 
      else if (sys_state == RUNNING) {
        if (cmd == "w") { current_mode = MANUAL_LIN; manual_lin_vel = 1.0; }
        else if (cmd == "s") { current_mode = MANUAL_LIN; manual_lin_vel = -1.0; }
        else if (cmd == "a") { current_mode = MANUAL_ANG; manual_ang_vel = 1.0; }
        else if (cmd == "d") { current_mode = MANUAL_ANG; manual_ang_vel = -1.0; }
        else if (cmd == "ww" || cmd == "ss") { 
          current_mode = HEADING_LOCK_LIN; 
          manual_lin_vel = (cmd == "ww") ? 1.0 : -1.0; 
          target_heading = current_yaw; 
          // 제어기 초기화
          integral_err = 0.0; 
          prev_err = 0.0;
        }
        else if (cmd == "q") { 
          current_mode = STOP; 
          integral_err = 0.0; 
        }
        else if (cmd.startsWith("H")) { 
          current_mode = HEADING_TURN; 
          target_heading = cmd.substring(1).toFloat(); 
          // 제어기 초기화
          integral_err = 0.0; 
          prev_err = 0.0;
        }
      }
    } else {
      cmdBuffer += c;
    }
  }

  // 3. 제어 루프 연산 (20ms 고정 주기 실행)
  unsigned long current_time = millis();
  if (current_time - prev_time >= CONTROL_DT_MS) {
    float dt = (current_time - prev_time) / 1000.0; // 초 단위 변환
    prev_time = current_time;

    float cmd_v = 0.0;
    float cmd_w = 0.0;

    if (sys_state == RUNNING) {
      if (current_mode == MANUAL_LIN) { 
        cmd_v = manual_lin_vel; 
        cmd_w = 0.0; 
      } 
      else if (current_mode == MANUAL_ANG) { 
        cmd_v = 0.0; 
        cmd_w = manual_ang_vel; 
      } 
      else if (current_mode == HEADING_LOCK_LIN || current_mode == HEADING_TURN) {
        float err = target_heading - current_yaw;
        
        // 최단 거리 오차 산출 (-180 ~ 180도)
        if (err > 180.0) err -= 360.0;
        if (err < -180.0) err += 360.0;

        // 적분 연산 및 Windup 방지 (Ki가 0일 때는 출력에 영향 없음)
        integral_err += err * dt;
        if (integral_err > INTEGRAL_LIMIT) integral_err = INTEGRAL_LIMIT;
        if (integral_err < -INTEGRAL_LIMIT) integral_err = -INTEGRAL_LIMIT;

        // 미분 연산
        float derivative_err = (err - prev_err) / dt;
        prev_err = err;

        // PID 제어 출력 계산 (음수 부호는 조향 방향을 맞추기 위함)
        cmd_w = -(Kp_yaw * err + Ki_yaw * integral_err + Kd_yaw * derivative_err); 
        
        // 각속도 상/하한 제한
        if (cmd_w > 1.0) cmd_w = 1.0;
        if (cmd_w < -1.0) cmd_w = -1.0;
        
        if (current_mode == HEADING_LOCK_LIN) { 
          cmd_v = manual_lin_vel; 
        } 
        else if (current_mode == HEADING_TURN) {
          cmd_v = 0.0; 
          if (abs(err) <= threshold_deg) { 
            cmd_w = 0.0; 
            // 허용 오차 이내에 도달하더라도 current_mode = STOP을 선언하지 않음.
            // 외부 요인으로 각도가 틀어지면 다시 제어기가 작동하여 복귀함.
          }
        }
      } 
      else if (current_mode == STOP) { 
        cmd_v = 0.0; 
        cmd_w = 0.0; 
      }
    }

    // 4. 모터 제어 명령 하달
    setMotorVelocity(cmd_v, cmd_w);
  }
}