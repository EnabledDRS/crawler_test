cmake_minimum_required(VERSION 3.8)
project(crawler_description)

# 컴파일 옵션 설정
if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# 의존성 패키지 불러오기
find_package(ament_cmake REQUIRED)
find_package(urdf REQUIRED)
find_package(xacro REQUIRED)

# -----------------------------------------------------------------------------
# 리소스 설치(Install) 설정
# urdf, meshes, launch, config 폴더를 share/crawler_description 경로로 복사합니다.
# -----------------------------------------------------------------------------
install(
  DIRECTORY 
    urdf 
    meshes 
    launch
  DESTINATION share/${PROJECT_NAME}
)

# -----------------------------------------------------------------------------
# ament 관련 환경 설정 (다른 패키지에서 이 패키지를 찾을 수 있게 함)
# -----------------------------------------------------------------------------
ament_package()