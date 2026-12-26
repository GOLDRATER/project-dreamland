cmake_minimum_required(VERSION 3.13)

set(PICO_PLATFORM rp2350 CACHE STRING "Target RP2350 silicon for HW-02D 3-lane PIO PDM bridge")
set(PICO_BOARD pico2 CACHE STRING "Default RP2350 board target")

include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)

project(rp2350_tetra_pdm_bridge C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

pico_sdk_init()

add_executable(rp2350_tetra_pdm_bridge
    rp2350_tetra_pdm_bridge.cpp
)

pico_generate_pio_header(rp2350_tetra_pdm_bridge
    ${CMAKE_CURRENT_LIST_DIR}/tetra_pdm_3lane.pio
)

target_include_directories(rp2350_tetra_pdm_bridge PRIVATE
    ${CMAKE_CURRENT_LIST_DIR}
)

target_link_libraries(rp2350_tetra_pdm_bridge
    pico_stdlib
    hardware_pio
    hardware_dma
    hardware_pwm
    hardware_adc
    hardware_clocks
)

pico_enable_stdio_usb(rp2350_tetra_pdm_bridge 1)
pico_enable_stdio_uart(rp2350_tetra_pdm_bridge 0)
pico_add_extra_outputs(rp2350_tetra_pdm_bridge)
