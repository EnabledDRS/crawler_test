cmake_minimum_required(VERSION 3.8)
project(crawler_interfaces)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)

# Create msg directory if it doesn't exist
file(MAKE_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/msg")
file(MAKE_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/srv")

rosidl_generate_interfaces(${PROJECT_NAME}
  # Add .msg files here when needed
  # msg/CustomMessage.msg
  # Add .srv files here when needed
  # srv/CustomService.srv
  DEPENDENCIES std_msgs sensor_msgs geometry_msgs
)

ament_package()
