## A compact selfie camera project built around the ESP32-S3, designed for capturing quick photos on portable or wearable builds using a Capture_V2 camera workflow.
## Features

    ESP32-S3 microcontroller support (dual-core processing with PSRAM support for image buffers)

    Capture_V2 camera pipeline for smoother photo capture, exposure/white-balance setup, and frame handling

    Selfie button / trigger support with hardware debounce and optional countdown/LED indicator


    Optional Wi-Fi image transfer for wireless photo download or preview

    Portable and wearable ready with low-power sleep/standby options

    IDE & firmware note: Configured for MicroPython workflows (including setup notes for IDE/board manager links and firmware flashing)

## Requirements

    ESP32-S3 development board (preferably with PSRAM)

    Compatible camera module (supported by Capture_V2 / MicroPython camera driver)

    Camera ribbon/jumper cable and battery/power cable

    USB-C or micro-USB data cable (capable of data transfer, not charge-only)

    Optional: microSD card and breakout/slot for higher-capacity photo storage

## Capture_V2 Usage Overview

    Initialize the Capture_V2 camera module and apply resolution, pixel format (such as JPEG), and orientation/mirror settings for selfies.

    Wait for the selfie trigger button press (with debounce) and optional shutter feedback.

    Capture a frame via Capture_V2 and write the image buffer to microSD or internal storage (or send over Wi-Fi if enabled).

    Release/reset frame buffers cleanly so consecutive captures do not run out of memory.- Camera and power cables
- USB-C or micro-USB data cable
- Arduino IDE or PlatformIO
- Optional: microSD card and SD card module

