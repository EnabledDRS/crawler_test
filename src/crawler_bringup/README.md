# Crawler Bringup Package

## Overview

This package provides launch files and configuration for the Invertible Crawler Robot system. It orchestrates all ROS2 nodes and configures hardware/network parameters.

## Package Structure

```
crawler_bringup/
├── CMakeLists.txt
├── package.xml
├── ARCHITECTURE.md              # System architecture documentation
├── launch/
│   ├── bringup.launch.py        # Full system (all nodes)
│   ├── hardware_only.launch.py  # Hardware drivers only
│   └── control_only.launch.py   # Control nodes only
└── config/
    ├── hardware_params.yaml     # IMU, motor, port configs
    ├── robot_params.yaml        # Control gains, navigation params
    └── network_params.yaml      # DDS and network config
```

## Launch Files

### `bringup.launch.py`
Starts the complete system with all nodes.

```bash
ros2 launch crawler_bringup bringup.launch.py
```

**Nodes started:**
- `ebimu_node` - IMU driver
- `crawler_controller` - Dynamixel motor control
- `crawler_brain` - High-level navigation control
- `crawler_gui` - Manual teleoperation

### `hardware_only.launch.py`
Starts only hardware driver nodes (for Jetson remote control).

```bash
ros2 launch crawler_bringup hardware_only.launch.py
```

**Nodes started:**
- `ebimu_node`
- `crawler_controller`

Topics available on network for remote control:
- `/imu/data` (published)
- `/cmd_vel` (subscribe)
- `/joint_states` (published)

### `control_only.launch.py`
Starts only control nodes (runs on Jetson, connects via DDS).

```bash
ros2 launch crawler_bringup control_only.launch.py
```

**Nodes started:**
- `crawler_brain`
- `crawler_gui`

Assumes hardware nodes are running on PC via ROS2 DDS.

## Configuration Parameters

### hardware_params.yaml

**EBIMU Configuration:**
- `hardware.ebimu.port` - Serial port (/dev/ttyACM0, /dev/ttyACM1, etc.)
- `hardware.ebimu.baudrate` - Serial speed (115200)
- `hardware.ebimu.frame_id` - TF frame name

**Dynamixel Configuration:**
- `hardware.dynamixel.port` - Motor control USB port
- `hardware.dynamixel.baudrate` - Motor bus speed (57600)
- `hardware.dynamixel.motors.left.id` - Left motor ID (1)
- `hardware.dynamixel.motors.right.id` - Right motor ID (2)
- `hardware.dynamixel.wheel_radius` - Wheel size in meters (0.03m)
- `hardware.dynamixel.wheel_separation` - Distance between wheels (0.16m)

### robot_params.yaml

**Motor Control:**
- `robot.orientation_control.kp_turn` - Rotation PID gain (600.0)
- `robot.orientation_control.max_speed` - Motor command limit (200)
- `robot.orientation_control.base_speed` - Forward speed (100.0)

**Self-Righting:**
- `robot.orientation_control.self_righting.enabled` - Enable/disable
- `robot.orientation_control.self_righting.flip_detection_threshold` - Quaternion threshold (0.7)

**Navigation:**
- `robot.navigation.control_loop_rate` - Update frequency (20 Hz)

## Custom Configuration

To use custom parameters, edit the YAML files:

```bash
gedit src/crawler_bringup/config/hardware_params.yaml
gedit src/crawler_bringup/config/robot_params.yaml
```

Or pass parameters on command line:

```bash
ros2 launch crawler_bringup bringup.launch.py \
  robot_config:=$(pwd)/src/crawler_bringup/config/robot_params.yaml
```

## Network Setup for Jetson Integration

### Prerequisites
- PC and Jetson on same network (WiFi or Ethernet)
- ROS2 installed on both machines
- CycloneDDS or FastDDS configured

### Configuration

1. **PC side** - Run hardware drivers:
```bash
ros2 launch crawler_bringup hardware_only.launch.py
```

2. **Jetson side** - Run control nodes:
```bash
export ROS_DOMAIN_ID=0  # Must match ROS_DOMAIN_ID on PC
ros2 launch crawler_bringup control_only.launch.py
```

3. **Verify connection:**
```bash
# On Jetson
ros2 topic list  # Should see /imu/data and /joint_states from PC

# On Jetson, send command to PC motors
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.1, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.5}}"
```

## Troubleshooting

### Hardware nodes won't start
- Check USB ports: `ls -la /dev/tty*`
- Verify permissions: `sudo usermod -a -G dialout $USER`
- Check config YAML for correct port names

### Motors not responding
- Test Dynamixel connection: Verify USB dongle is detected
- Check motor IDs in `hardware_params.yaml`
- Verify Dynamixel SDK is installed correctly

### Jetson can't see PC topics
- Check network connectivity: `ping <pc-ip>`
- Verify DDS domain ID matches: `echo $ROS_DOMAIN_ID`
- Check firewall rules (disable for testing)
- Try slower DDS: Add CycloneDDS config files

### IMU data not updating
- Check serial connection to IMU
- Verify baud rate matches EBIMU settings
- Check for data format changes in EBIMU output

## Building

```bash
cd ~/crawler_ws
colcon build --packages-select crawler_bringup
source install/setup.bash
```

## Dependencies

- **Direct**: crawler_controller, crawler_hardware, crawler_description
- **ROS2**: ros2launch, ros2cli
- **Hardware**: Dynamixel SDK, pyserial

## Future Extensions

- Add hardware simulation with Gazebo
- Add visualization (RViz) launch
- Add diagnostic nodes
- Add bag recording launch
- Add performance monitoring

