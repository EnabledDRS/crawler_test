# Invertible Crawler Robot - ROS2 Architecture

## System Overview

This is a ROS2-based software stack for an **Invertible Crawler** robot that uses quaternion-based orientation estimation for robust navigation, even when flipped.

### Key Features:
- **Quaternion-Based Navigation**: Uses IMU quaternion data to track absolute heading, enabling self-righting behavior
- **Self-Righting Capability**: Recognizes when flipped and continues toward goal heading
- **Distributed Architecture**: Designed for PC + Jetson Orin Nano distributed control
- **ROS2 DDS Communication**: Automatic node discovery and seamless network communication

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      INVERTIBLE CRAWLER ROS2 SYSTEM             │
└─────────────────────────────────────────────────────────────────┘

┌─── CURRENT SETUP (PC Direct) ──────────────────────────────────┐

    ┌──────────┐      ┌──────────────────────────────────┐
    │   PC     │◄─USB/Serial─►│   OpenCR Board           │
    │          │              │  (Arduino-compatible)    │
    └──────────┘              │                          │
        │                     │  ├─ Dynamixel Motors (x2)│
        │                     │  └─ EBIMU IMU Sensor     │
        │                     └──────────────────────────┘
        │
        ├─► ebimu_node        (IMU driver)
        ├─► crawler_node      (Dynamixel motor control)
        ├─► crawler_brain     (High-level control loop)
        └─► crawler_gui       (Manual teleoperation UI)

┌─── FUTURE SETUP (With Jetson Orin Nano) ─────────────────────┐

    ┌──────────┐                  ┌──────────────────────┐
    │   PC     │◄────ROS2 DDS────►│  Jetson Orin Nano   │
    │ (HW Node)│      (Network)    │  (Control Nodes)    │
    └──────────┘                  └──────────────────────┘
        │                               │
        │                               ├─► crawler_brain
        │                               ├─► crawler_gui
        │                               └─► SLAM/Localization (future)
        │
        ├─► ebimu_node       ◄─ ROS2 Topic ─ /imu/data
        ├─► crawler_node     
        │
        └─ USB/Serial to OpenCR

    OpenCR Board:
    ├─ Dynamixel Motors (x2)  ◄─ ROS2: /motor_command
    └─ EBIMU IMU Sensor       ◄─ ROS2: /imu/data
```

---

## Node Descriptions

### Hardware Nodes (Run on PC)

#### 1. **ebimu_node**
- **Purpose**: Read IMU quaternion data from EBIMU sensor
- **Publishes**:
  - `/imu/data` (sensor_msgs::msg::Imu)
    - Contains: quaternion orientation (w,x,y,z)
    - Accelerometer data converted from g to m/s²
- **Parameters**:
  - `port`: Serial port for EBIMU (default: /dev/ttyACM0)
  - `baudrate`: Serial baudrate (default: 115200)
  - `frame_id`: ROS frame name (default: imu_link)

#### 2. **crawler_node** (CrawlerController)
- **Purpose**: Control Dynamixel motors via USB/Serial
- **Subscribes**:
  - `/cmd_vel` (geometry_msgs::msg::Twist) - velocity commands (v, w)
- **Publishes**:
  - `/joint_states` (sensor_msgs::msg::JointState) - motor positions/velocities
- **Parameters**:
  - `device_name`: Dynamixel USB port (default: /dev/ttyUSB0)
  - `wheel_radius`: Motor wheel radius in meters
  - `wheel_separation`: Distance between left and right wheels

### Control Nodes (Can run on PC or Jetson)

#### 3. **crawler_brain**
- **Purpose**: High-level control logic using quaternion-based navigation
- **Subscribes**:
  - `/imu/data` (sensor_msgs::msg::Imu) - quaternion orientation
  - `/target_heading` (std_msgs::msg::Float32) - goal direction in degrees
- **Publishes**:
  - `/motor_command` - raw motor commands to motors
- **Algorithm**:
  - Uses quaternion to compute robot's body-frame vectors
  - Calculates error between target heading and current orientation
  - Applies PID control to generate motor commands
  - Handles self-righting when robot is flipped

#### 4. **crawler_gui**
- **Purpose**: Manual teleoperation and monitoring (Qt5 GUI)
- **Features**:
  - Real-time IMU display (accel/orientation)
  - Speed slider control
  - Keyboard control (WASD)
  - Direct motor command publishing

---

## Data Flow

### Motor Control Loop

```
1. IMU Data (EBIMU via serial)
   ↓
2. ebimu_node reads → /imu/data topic
   ↓
3. crawler_brain subscribes to /imu/data
   ↓
4. crawler_brain calculates target motor commands using:
   - Current quaternion (from IMU)
   - Target heading (from topic or GUI)
   - Quaternion-to-vector conversion
   - PID control loop
   ↓
5. crawler_brain publishes motor commands
   ↓
6. crawler_node receives motor commands → sends to Dynamixel
   ↓
7. Motors respond → send position/velocity feedback
   ↓
8. crawler_node reads feedback → publishes /joint_states
```

### Quaternion-Based Self-Righting

```
When robot is flipped (detected via Quaternion):
1. Quaternion orientation flips (z component inverts)
2. crawler_brain detects flip (checks quaternion threshold)
3. Applies recovery motor commands to self-right
4. Continues toward target heading using corrected quaternion
5. Maintains navigation goal despite flip orientation
```

---

## Launch Configurations

### 1. Full System (All nodes on PC)
```bash
ros2 launch crawler_bringup bringup.launch.py
```
Starts: ebimu_node, crawler_node, crawler_brain, crawler_gui

### 2. Hardware Only (PC)
```bash
ros2 launch crawler_bringup hardware_only.launch.py
```
Starts: ebimu_node, crawler_node
(For Jetson to connect remotely)

### 3. Control Only (Jetson, future)
```bash
ros2 launch crawler_bringup control_only.launch.py
```
Starts: crawler_brain, crawler_gui
(Hardware nodes run on PC via DDS network)

---

## Configuration Files

### `hardware_params.yaml`
- Serial port settings (EBIMU, Dynamixel)
- Motor IDs and specifications
- Physical parameters (wheel radius, separation)
- Topic names

### `robot_params.yaml`
- Quaternion control gains (Kp, Ki, Kd)
- Self-righting thresholds
- Navigation target topics
- Frame names (base_link, imu_link, etc.)

### `network_params.yaml`
- ROS2 DDS domain ID
- Network topology (future)
- PC/Jetson hostname mapping

---

## Coordinate Frames

```
base_link       - Robot center, ground plane
  ├─ imu_link   - IMU sensor location
  ├─ left_sprocket_link  - Left wheel center
  └─ right_sprocket_link - Right wheel center
```

---

## Migration to Jetson Orin Nano

Future connectivity via ROS2 DDS:

1. **Current (PC Direct)**
   - PC → USB/Serial → OpenCR → Motors/IMU

2. **Future (With Jetson + Network)**
   - PC (Hardware Drivers) ←DDS→ Jetson (Control Logic)
   - PC: ebimu_node, crawler_node
   - Jetson: crawler_brain, GUI, SLAM, Path Planning
   - Network: WiFi or Ethernet

### Setup Steps for Jetson Integration:
1. Configure ROS2 DDS on both machines (same domain ID)
2. Ensure both can reach each other on network
3. Launch hardware nodes on PC
4. Launch control nodes on Jetson
5. All topics auto-discover via DDS

---

## Common Commands

```bash
# Build the workspace
cd ~/crawler_ws
colcon build

# Source the workspace
source install/setup.bash

# Run full system
ros2 launch crawler_bringup bringup.launch.py

# View active topics
ros2 topic list

# Subscribe to motor commands
ros2 topic echo /motor_command

# Subscribe to motor states
ros2 topic echo /joint_states

# Subscribe to IMU data
ros2 topic echo /imu/data

# Send manual target heading (90 degrees)
ros2 topic pub /target_heading std_msgs/msg/Float32 "{data: 90.0}"

# View active nodes
ros2 node list
```

---

## Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| `ebimu_node` fails to connect | Wrong USB port | Check `hardware_params.yaml` port setting |
| Motors not responding | Dynamixel not initialized | Verify motor IDs match config |
| Robot spins instead of moving forward | Quaternion sign error | Check quaternion body-vector calculation |
| Flipped robot doesn't self-right | Threshold not met | Adjust `flip_detection_threshold` |
| Jetson can't see PC topics | Different DDS domain | Check `ROS_DOMAIN_ID` matches |

---

## Future Enhancements

- [ ] SLAM with Jetson (VSLAM + IMU fusion)
- [ ] Autonomous path planning
- [ ] Improved self-righting algorithm
- [ ] Terrain adaptation control
- [ ] Battery monitoring
- [ ] Wireless teleoperation
- [ ] Multi-robot coordination

---

## References

- ROS2 Documentation: https://docs.ros.org
- Dynamixel SDK: https://github.com/ROBOTIS-GIT/DynamixelSDK
- Quaternion navigation: Quaternion-based rotations
- OpenCR Firmware: https://github.com/ROBOTIS-OpenManipulator/OpenCR

