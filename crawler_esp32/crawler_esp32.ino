#include <WiFi.h>
#include <WiFiUdp.h>

const char* ssid = "Surveillance";
const char* password = "0987654321";
const char* pc_ip = "10.225.53.45";
const int udp_port = 5005;

WiFiUDP udp;

void setup() {
  Serial.begin(115200);
  Serial2.begin(115200, SERIAL_8N1, 16, 17);

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) { delay(500); }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi Connected.");
    Serial.print("ESP32 IP Address: ");
    Serial.println(WiFi.localIP()); // 할당받은 IP 출력
}
  
  udp.begin(udp_port);
}

void loop() {
  // 1. 역방향: PC(UDP) 수신 -> OpenCR(Serial2)로 송신 (기존과 동일)
  int packetSize = udp.parsePacket();
  if (packetSize) {
    while (udp.available()) {
      Serial2.write(udp.read());
    }
  }

  // 2. 순방향: OpenCR(Serial2) 수신 -> PC(UDP)로 송신 (하나의 패킷으로 묶기)
  if (Serial2.available()) {
    uint8_t temp_buffer[512]; // 데이터를 임시로 담을 버퍼
    int index = 0;

    // 현재 UART 버퍼에 있는 데이터를 최대한 읽어옴
    while (Serial2.available() > 0 && index < 512) {
      temp_buffer[index++] = Serial2.read();
      
      // UART 전송 속도와 CPU 처리 속도 차이를 고려하여 
      // 아주 짧은 대기 시간을 주면 연속된 데이터를 더 잘 묶을 수 있음
      delayMicroseconds(100); 
    }

    // 수집된 데이터를 하나의 패킷으로 전송
    if (index > 0) {
      udp.beginPacket(pc_ip, udp_port);
      udp.write(temp_buffer, index);
      udp.endPacket();
    }
  }
}