# Selfie Micro (ESP32-S3)

**Selfie Micro** is a high-performance, low-latency embedded camera firmware engineered specifically for the **Espressif ESP32-S3** dual-core Xtensa LX7 microcontroller. Built to transform compact ESP32-S3 camera hardware into a reliable standalone selfie and snapshot system, this project manages parallel DVP sensor interfacing, PSRAM frame buffering, image signal tuning, and persistent/networked output pipelines.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Capture Pipeline: Why `capture_V2` is Active](#capture-pipeline-why-capture_v2-is-active)
- [Repository Architecture](#repository-architecture)
- [Hardware Specifications & Compatibility](#hardware-specifications--compatibility)
- [Complete GPIO & Camera Pinout](#complete-gpio--camera-pinout)
- [Firmware Setup & Compilation](#firmware-setup--compilation)
- [Deep Dive: Inside `capture_V2`](#deep-dive-inside-capture_v2)
- [Sensor Tuning & Image Quality Parameters](#sensor-tuning--image-quality-parameters)
- [Memory & PSRAM Architecture](#memory--psram-architecture)
- [Power Management & Battery Operation](#power-management--battery-operation)
- [Serial Commands & Runtime Controls](#serial-commands--runtime-controls)
- [Troubleshooting & Diagnostics](#troubleshooting--diagnostics)
- [Roadmap (`super_max` & Future Releases)](#roadmap-super_max--future-releases)
- [Contributing & License](#contributing--license)

---

## Project Overview

Standard ESP32 camera examples often suffer from washed-out first frames, unstable auto-exposure, DMA buffer overflows, or severe JPEG compression artifacts when capturing close-up portraits. **Selfie Micro** solves these issues by dedicating hardware DMA channels, external Octal/Quad PSRAM buffers, and multi-stage sensor settling routines specifically tuned for close-to-mid-range human subjects.

### Core Capabilities
- **Dedicated `capture_V2` Engine:** Multi-frame stabilization and tuned JPEG quantization for sharp, natural-looking selfies.
- **Zero-Copy DMA Transfer:** Uses ESP32-S3 LCD/CAM peripheral DMA engines to stream pixel data directly into PSRAM without stalling CPU cores.
- **Dual-Core Task Separation:** Isolates real-time camera interrupts and sensor polling on Core 1 while handling storage writes, UI/LED feedback, or Wi-Fi/serial transfers on Core 0.
- **Modular Sensor Abstraction:** Supports popular OmniVision sensors (`OV2640`, `OV3660`, `OV5640`) via SCCB (I2C) register configuration.

---

## Capture Pipeline: Why `capture_V2` is Active

Currently, the entire firmware routes all photo triggers through the **`capture_V2`** pipeline.

- **Why We Use `capture_V2`:** We are actively using `capture_V2` because it delivers significantly better image quality—producing sharper facial details, cleaner edge definition, more accurate white balance, and fewer compression artifacts than earlier implementations.
- **Status of `super_max`:** The experimental **`super_max`** capture pipeline is currently undergoing architectural rework and sensor register calibration. **Do not worry—`super_max` will be updated soon.** Until the upgraded `super_max` branch is finalized and verified for frame stability, `capture_V2` remains the default and recommended engine for all daily captures.

| Feature / Metric | `capture_V2` (Current Default) | `super_max` (Updating Soon) |
| :--- | :--- | :--- |
| **Status** | **Active & Production Ready** | **In Development / Updating Soon** |
| **Image Quality** | **Superior clarity, balanced exposure & rich color** | Targeted for ultra-high-resolution uncompressed/raw-assisted output |
| **Frame Stability** | High (zero DMA tearing under normal lighting) | Undergoing PSRAM bandwidth & clock timing optimization |
| **Exposure Settling** | Multi-frame AEC/AWB warm-up flush enabled | Custom manual + hybrid exposure curve in progress |
| **Memory Footprint** | Optimized for 8MB OPI PSRAM | Requires extended frame buffer allocation |
| **Recommended Use** | All standard selfies, portraits, and daily testing | Reserved for upcoming release once update ships |

---

## Repository Architecture

```text
Selfie_Micro_ESP-32-s3/
├── src/
│   ├── main.cpp / .ino          # Entry point, hardware init, main event loop & trigger handling
│   ├── capture_v2.cpp           # Active high-quality capture routine, warm-up flush & buffer handler
│   ├── super_max.cpp            # Placeholder / WIP high-res pipeline (scheduled for update)
│   ├── camera_config.cpp        # Sensor initialization, XCLK setup, and OV-series register tuning
│   └── storage_manager.cpp      # SD card (SPI/SDMMC) and SPIFFS/LittleFS file writer
├── include/
│   ├── pins_config.h            # Board-specific GPIO definitions for ESP32-S3 variants
│   ├── capture_modes.h          # Function prototypes and mode enums for capture_V2 / super_max
│   └── app_settings.h           # Default resolution, JPEG quality, flash LED, and debounce constants
├── lib/                         # Local sensor patches or custom helper libraries
├── partitions.csv               # Custom flash partition table maximizing APP and storage space
├── platformio.ini               # PlatformIO build flags, PSRAM mode, and SDK configurations
└── README.md                    # Complete project documentation
