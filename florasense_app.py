"""FloraSense - Plant Temperature & Humidity Monitor.

Displays temperature and humidity readings for plant monitoring
using circular gauges and status indicators.
"""

import lvgl as lv
import sys
import os
import time
import struct
import fcntl
if "core" not in sys.path:
    sys.path.append("core")
from core import app

# Linux I2C ioctl constants
I2C_SLAVE = 0x0703


class FloraSenseApp(app.App):
    """Plant monitoring application displaying temperature and humidity."""

    def __init__(self):
        super().__init__("FloraSense")
        self.screen = None
        self.on_exit_cb = None
        self.running = False
        self.sleep_seconds = 3  # Sleep duration in seconds

        # I2C and SHT40 configuration (Linux I2C on AM62L)
        self.i2c_fd = None
        self.i2c_dev = "/dev/i2c-0"  # main_i2c0 on Beagle Badge
        self.sht40_addr = 0x44

        # Sensor data
        self.temperature = 0.0  # Celsius
        self.humidity = 0.0    # Percentage

        # Acceptable ranges for plant health
        self.temp_min = 18.0
        self.temp_max = 28.0
        self.humidity_min = 40.0
        self.humidity_max = 80.0

        # UI elements
        self.temp_arc = None
        self.humidity_arc = None
        self.temp_label = None
        self.humidity_label = None
        self.status_label = None

    def enter(self, on_exit=None):
        """Initialize and display the app screen."""
        self.on_exit_cb = on_exit

        # Initialize Linux I2C for SHT40
        self.i2c_fd = os.open(self.i2c_dev, os.O_RDWR)
        fcntl.ioctl(self.i2c_fd, I2C_SLAVE, self.sht40_addr)

        # Initial sensor read
        self.read_sensors()

        self.screen = lv.obj()
        self.screen.set_style_bg_color(lv.color_hex(0xF5F5F5), 0)
        lv.screen_load(self.screen)

        # Set up input handling
        try:
            import input
            if input.driver and input.driver.group:
                input.driver.group.remove_all_objs()
                input.driver.group.add_obj(self.screen)
                lv.group_focus_obj(self.screen)
        except ImportError:
            pass

        self.screen.add_event_cb(self.on_key, lv.EVENT.KEY, None)

        self.build_ui()
        self.run_loop()

    def build_ui(self):
        """Build the main UI layout."""
        # Header
        header = lv.label(self.screen)
        header.set_text("FloraSense")
        header.set_style_text_color(lv.color_hex(0x2E7D32), 0)
        header.align(lv.ALIGN.TOP_MID, 0, 10)
        try:
            header.set_style_text_font(lv.font_montserrat_22, 0)
        except AttributeError:
            pass

        # Subtitle
        subtitle = lv.label(self.screen)
        subtitle.set_text("Plant Environment Monitor")
        subtitle.set_style_text_color(lv.color_hex(0x666666), 0)
        subtitle.align(lv.ALIGN.TOP_MID, 0, 38)
        try:
            subtitle.set_style_text_font(lv.font_montserrat_12, 0)
        except AttributeError:
            pass

        # Create temperature gauge (left side)
        self.create_temp_gauge()

        # Create humidity gauge (right side)
        self.create_humidity_gauge()

        # Status indicator at bottom
        self.status_label = lv.label(self.screen)
        self.status_label.set_style_text_color(lv.color_hex(0x333333), 0)
        self.status_label.align(lv.ALIGN.BOTTOM_MID, 0, -35)
        try:
            self.status_label.set_style_text_font(lv.font_montserrat_14, 0)
        except AttributeError:
            pass

        # Navigation hint
        nav_hint = lv.label(self.screen)
        nav_hint.set_text("Press ESC to exit")
        nav_hint.set_style_text_color(lv.color_hex(0x999999), 0)
        nav_hint.align(lv.ALIGN.BOTTOM_MID, 0, -10)
        try:
            nav_hint.set_style_text_font(lv.font_montserrat_10, 0)
        except AttributeError:
            pass

        self.update_display()

    def create_temp_gauge(self):
        """Create the temperature gauge on the left side."""
        # Container for temperature
        temp_container = lv.obj(self.screen)
        temp_container.set_size(150, 180)
        temp_container.set_pos(30, 60)
        temp_container.set_style_bg_color(lv.color_white(), 0)
        temp_container.set_style_border_width(0, 0)
        temp_container.set_style_radius(15, 0)
        temp_container.set_style_shadow_width(10, 0)
        temp_container.set_style_shadow_color(lv.color_hex(0xCCCCCC), 0)
        temp_container.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)

        # Temperature arc
        self.temp_arc = lv.arc(temp_container)
        self.temp_arc.set_size(110, 110)
        self.temp_arc.align(lv.ALIGN.TOP_MID, 0, 15)
        self.temp_arc.set_bg_angles(135, 405)
        self.temp_arc.set_rotation(0)
        self.temp_arc.set_range(0, 50)  # 0-50 Celsius range
        self.temp_arc.set_value(int(self.temperature))

        # Arc styling
        self.temp_arc.set_style_arc_width(10, lv.PART.MAIN)
        self.temp_arc.set_style_arc_color(lv.color_hex(0xE0E0E0), lv.PART.MAIN)
        self.temp_arc.set_style_arc_width(10, lv.PART.INDICATOR)
        self.temp_arc.set_style_arc_color(lv.color_hex(0xFF7043), lv.PART.INDICATOR)
        self.temp_arc.set_style_bg_opa(0, lv.PART.KNOB)
        self.temp_arc.set_style_pad_all(0, lv.PART.KNOB)

        # Temperature value label (inside arc)
        self.temp_label = lv.label(temp_container)
        self.temp_label.set_style_text_color(lv.color_hex(0xFF7043), 0)
        self.temp_label.set_style_text_align(lv.TEXT_ALIGN.CENTER, 0)
        self.temp_label.align(lv.ALIGN.TOP_MID, 0, 55)
        try:
            self.temp_label.set_style_text_font(lv.font_montserrat_22, 0)
        except AttributeError:
            pass

        # Temperature title
        temp_title = lv.label(temp_container)
        temp_title.set_text("Temperature")
        temp_title.set_style_text_color(lv.color_hex(0x666666), 0)
        temp_title.align(lv.ALIGN.BOTTOM_MID, 0, -30)
        try:
            temp_title.set_style_text_font(lv.font_montserrat_12, 0)
        except AttributeError:
            pass

        # Temperature range indicator
        temp_range = lv.label(temp_container)
        temp_range.set_text(f"{int(self.temp_min)}-{int(self.temp_max)}C ideal")
        temp_range.set_style_text_color(lv.color_hex(0x999999), 0)
        temp_range.align(lv.ALIGN.BOTTOM_MID, 0, -10)
        try:
            temp_range.set_style_text_font(lv.font_montserrat_10, 0)
        except AttributeError:
            pass

    def create_humidity_gauge(self):
        """Create the humidity gauge on the right side."""
        # Container for humidity
        humidity_container = lv.obj(self.screen)
        humidity_container.set_size(150, 180)
        humidity_container.set_pos(220, 60)
        humidity_container.set_style_bg_color(lv.color_white(), 0)
        humidity_container.set_style_border_width(0, 0)
        humidity_container.set_style_radius(15, 0)
        humidity_container.set_style_shadow_width(10, 0)
        humidity_container.set_style_shadow_color(lv.color_hex(0xCCCCCC), 0)
        humidity_container.set_scrollbar_mode(lv.SCROLLBAR_MODE.OFF)

        # Humidity arc
        self.humidity_arc = lv.arc(humidity_container)
        self.humidity_arc.set_size(110, 110)
        self.humidity_arc.align(lv.ALIGN.TOP_MID, 0, 15)
        self.humidity_arc.set_bg_angles(135, 405)
        self.humidity_arc.set_rotation(0)
        self.humidity_arc.set_range(0, 100)  # 0-100% range
        self.humidity_arc.set_value(int(self.humidity))

        # Arc styling
        self.humidity_arc.set_style_arc_width(10, lv.PART.MAIN)
        self.humidity_arc.set_style_arc_color(lv.color_hex(0xE0E0E0), lv.PART.MAIN)
        self.humidity_arc.set_style_arc_width(10, lv.PART.INDICATOR)
        self.humidity_arc.set_style_arc_color(lv.color_hex(0x42A5F5), lv.PART.INDICATOR)
        self.humidity_arc.set_style_bg_opa(0, lv.PART.KNOB)
        self.humidity_arc.set_style_pad_all(0, lv.PART.KNOB)

        # Humidity value label (inside arc)
        self.humidity_label = lv.label(humidity_container)
        self.humidity_label.set_style_text_color(lv.color_hex(0x42A5F5), 0)
        self.humidity_label.set_style_text_align(lv.TEXT_ALIGN.CENTER, 0)
        self.humidity_label.align(lv.ALIGN.TOP_MID, 0, 55)
        try:
            self.humidity_label.set_style_text_font(lv.font_montserrat_22, 0)
        except AttributeError:
            pass

        # Humidity title
        humidity_title = lv.label(humidity_container)
        humidity_title.set_text("Humidity")
        humidity_title.set_style_text_color(lv.color_hex(0x666666), 0)
        humidity_title.align(lv.ALIGN.BOTTOM_MID, 0, -30)
        try:
            humidity_title.set_style_text_font(lv.font_montserrat_12, 0)
        except AttributeError:
            pass

        # Humidity range indicator
        humidity_range = lv.label(humidity_container)
        humidity_range.set_text(f"{int(self.humidity_min)}-{int(self.humidity_max)}% ideal")
        humidity_range.set_style_text_color(lv.color_hex(0x999999), 0)
        humidity_range.align(lv.ALIGN.BOTTOM_MID, 0, -10)
        try:
            humidity_range.set_style_text_font(lv.font_montserrat_10, 0)
        except AttributeError:
            pass

    def update_display(self):
        """Update the display with current sensor values."""
        # Update temperature
        self.temp_arc.set_value(int(self.temperature))
        self.temp_label.set_text(f"{self.temperature:.1f}C")

        # Update humidity
        self.humidity_arc.set_value(int(self.humidity))
        self.humidity_label.set_text(f"{self.humidity:.0f}%")

        # Update arc colors based on values
        self.update_temp_color()
        self.update_humidity_color()

        # Update status
        self.update_status()

    def update_temp_color(self):
        """Update temperature arc color based on value."""
        if self.temp_min <= self.temperature <= self.temp_max:
            color = lv.color_hex(0x4CAF50)  # Green - optimal
        elif self.temperature < self.temp_min - 5 or self.temperature > self.temp_max + 5:
            color = lv.color_hex(0xF44336)  # Red - critical
        else:
            color = lv.color_hex(0xFF9800)  # Orange - warning
        self.temp_arc.set_style_arc_color(color, lv.PART.INDICATOR)
        self.temp_label.set_style_text_color(color, 0)

    def update_humidity_color(self):
        """Update humidity arc color based on value."""
        if self.humidity_min <= self.humidity <= self.humidity_max:
            color = lv.color_hex(0x4CAF50)  # Green - optimal
        elif self.humidity < self.humidity_min - 10 or self.humidity > self.humidity_max + 10:
            color = lv.color_hex(0xF44336)  # Red - critical
        else:
            color = lv.color_hex(0xFF9800)  # Orange - warning
        self.humidity_arc.set_style_arc_color(color, lv.PART.INDICATOR)
        self.humidity_label.set_style_text_color(color, 0)

    def update_status(self):
        """Update the plant health status message."""
        temp_ok = self.temp_min <= self.temperature <= self.temp_max
        humidity_ok = self.humidity_min <= self.humidity <= self.humidity_max

        if temp_ok and humidity_ok:
            status = "Plant conditions: Optimal"
            color = lv.color_hex(0x4CAF50)
        elif temp_ok or humidity_ok:
            status = "Plant conditions: Needs attention"
            color = lv.color_hex(0xFF9800)
        else:
            status = "Plant conditions: Critical"
            color = lv.color_hex(0xF44336)

        self.status_label.set_text(status)
        self.status_label.set_style_text_color(color, 0)

    def read_sensors(self):
        """Read temperature and humidity from SHT40 sensor via Linux I2C."""
        try:
            # Send high precision measurement command (0xFD)
            os.write(self.i2c_fd, bytes([0xFD]))

            # Wait for measurement to complete (10ms for high precision)
            time.sleep(0.01)

            # Read 6 bytes: temp_msb, temp_lsb, temp_crc, hum_msb, hum_lsb, hum_crc
            data = os.read(self.i2c_fd, 6)

            # Parse temperature (first 2 bytes)
            temp_raw = (data[0] << 8) | data[1]
            self.temperature = -45.0 + 175.0 * (temp_raw / 65535.0)

            # Parse humidity (bytes 3-4)
            hum_raw = (data[3] << 8) | data[4]
            self.humidity = -6.0 + 125.0 * (hum_raw / 65535.0)

            # Clamp humidity to valid range
            self.humidity = max(0.0, min(100.0, self.humidity))

        except OSError as e:
            # I2C communication error - keep previous values
            print(f"SHT40 read error: {e}")

    def suspend_to_ram(self):
        """Suspend the SoC to low-power state using rtcwake.

        Uses rtcwake to put the system into suspend-to-RAM (S3) state
        and wake after the configured sleep duration.
        """
        os.system(f"rtcwake -m mem -s {self.sleep_seconds}")

    def run_loop(self):
        """Main loop using low-power sleep between updates."""
        self.running = True

        while self.running:
            # Read sensors and update display
            self.read_sensors()
            self.update_display()

            # Process any pending LVGL tasks before sleep
            lv.task_handler()

            # Suspend to low-power state
            if self.running:
                self.suspend_to_ram()

            # Process LVGL events after wake
            lv.task_handler()

        # Clean up when loop exits
        self.exit()

    def on_key(self, e):
        """Handle key events."""
        key = e.get_key()

        if key == lv.KEY.ESC:
            self.running = False

    def exit(self):
        """Clean up and exit the app."""
        self.running = False
        if self.screen:
            self.screen.delete()
            self.screen = None
        self.temp_arc = None
        self.humidity_arc = None
        self.temp_label = None
        self.humidity_label = None
        self.status_label = None
        if self.i2c_fd is not None:
            os.close(self.i2c_fd)
            self.i2c_fd = None
        if self.on_exit_cb:
            self.on_exit_cb()


# For standalone testing
if __name__ == "__main__":
    # Initialize LVGL display (platform-specific)
    try:
        import display_driver
    except ImportError:
        pass

    app = FloraSenseApp()
    app.enter()
