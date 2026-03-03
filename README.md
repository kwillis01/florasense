# FloraSense

A plant environment monitoring application that displays temperature and humidity readings using circular gauges and status indicators.

## Overview

FloraSense reads temperature and humidity data from an SHT40 sensor via I2C and displays real-time readings on an LVGL-based graphical interface. The application is designed for embedded Linux platforms, specifically the BeagleBone Badge with AM62L SoC.

## Features

- Real-time temperature and humidity monitoring
- Circular gauge displays with color-coded status indicators
- Plant health status based on configurable optimal ranges
- Low-power operation using suspend-to-RAM between readings
- Clean, responsive LVGL-based UI

## Hardware Requirements

- BeagleBone Badge (or compatible AM62L-based board)
- SHT40 temperature/humidity sensor connected to `/dev/i2c-0`
- Display supported by LVGL

## Default Configuration

| Parameter | Value |
|-----------|-------|
| I2C Device | `/dev/i2c-0` |
| SHT40 Address | `0x44` |
| Update Interval | 3 seconds |
| Optimal Temperature | 18-28°C |
| Optimal Humidity | 40-80% |

## Status Indicators

The gauges use color-coded indicators:

- **Green**: Optimal conditions
- **Orange**: Needs attention (slightly outside optimal range)
- **Red**: Critical (significantly outside optimal range)

## Usage

### Standalone

```python
python florasense_app.py
```

### As a Module

```python
from florasense_app import FloraSenseApp

app = FloraSenseApp()
app.enter(on_exit=callback_function)
```

## Controls

- **ESC**: Exit the application

## Dependencies

- LVGL (Light and Versatile Graphics Library)
- Python 3
- `core.app` module (application framework)
- Linux I2C support (`fcntl`, `/dev/i2c-*`)

## License

This project is licensed under the GNU General Public License v3.0. See the [GPL v3 License](https://www.gnu.org/licenses/gpl-3.0.html) for details.
