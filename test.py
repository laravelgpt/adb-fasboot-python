import sys
import os
import subprocess
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit, QLabel, QTabWidget, QFileDialog, QGridLayout, QComboBox
import customtkinter as ctk
import serial.tools.list_ports

# Set theme
ctk.set_appearance_mode("system")  # Changed to Dark mode
ctk.set_default_color_theme("green")  # Changed to green theme

# Command execution helper
def run_command(command, timeout=30):
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=timeout)
        return result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return "Error: Command timed out"
    except Exception as e:
        return f"Error: {str(e)}"

class DeviceManager(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Android Multi V1')
        self.setGeometry(100, 100, 800, 600)

        main_layout = QVBoxLayout()

        # Add top toolbar with port selection and scan button
    

        # Add device selection and refresh button
        device_layout = QHBoxLayout()
        self.device_combo = QComboBox()
        self.refresh_device_list()
        refresh_button = QPushButton('Refresh Devices')
        refresh_button.clicked.connect(self.refresh_device_list)
        device_layout.addWidget(QLabel('Select Device:'))
        device_layout.addWidget(self.device_combo)
        device_layout.addWidget(refresh_button)
        main_layout.addLayout(device_layout)

        tabs = QTabWidget()
        tabs.addTab(self.create_adb_tab(), 'ADB')
        tabs.addTab(self.create_fastboot_tab(), 'Fastboot')
        tabs.addTab(self.create_recovery_tab(), 'Recovery')
        tabs.addTab(self.create_mtk_tab(), 'MTK')
        tabs.addTab(self.create_xiaomi_tab(), 'Xiaomi')
        main_layout.addWidget(tabs)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        main_layout.addWidget(self.output)

        self.setLayout(main_layout)

    def refresh_ports(self):
        self.port_combo.clear()
        ports = serial.tools.list_ports.comports()
        for port in ports:
            self.port_combo.addItem(port.device)

    def get_connected_devices(self):
        try:
            # Run the ADB command to list devices
            result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
            output = result.stdout

            # Parse the output to extract device IDs
            devices = []
            for line in output.splitlines():
                if "\tdevice" in line:
                    devices.append(line.split("\t")[0])

            return devices
        except Exception as e:
            return [f"Error: {e}"]

    def refresh_device_list(self):
        # Get the list of connected devices
        devices = self.get_connected_devices()

        # Update the values in the Combobox
        self.device_combo.clear()
        self.device_combo.addItems(devices)

        # Set the default value to the first device (if any)
        if devices:
            self.device_combo.setCurrentIndex(0)

    def create_adb_tab(self):
        tab = QWidget()
        layout = QGridLayout()

        buttons = [
            ('Read Info', 'adb devices -l'),
            ('Read HW Info', 'adb shell getprop'),
            ('Read HW Info 2', 'adb shell cat /system/build.prop'),
            ('Read HW Info 3', 'adb shell cat /system/etc/build.prop'),
            ('Reboot Fastboot', 'adb reboot bootloader'),
            ('Reboot FastbootD', 'adb reboot fastboot'),
            ('Reboot EDL', 'adb reboot edl'),
            ('Reboot Download', 'adb reboot download'),
            ('Reboot Assistant', 'adb reboot assistant'),
            ('Reboot System', 'adb reboot system'),
            ('Reboot', 'adb reboot'),
            ('Reboot Recovery', 'adb reboot recovery'),
            ('Install APK', self.install_apk),
            ('Sideload ZIP', self.sideload_zip),
            ('Wipe Data', 'adb shell recovery --wipe_data'),
            ('Enable Diag Xiaomi', 'adb shell setprop sys.usb.config diag,adb'),
            ('Enable Diag Oppo', 'adb shell diag_mode'),
            ('Enable Diag Vivo', 'adb shell diag_mode'),
            ('Enable Diag Realme', 'adb shell diag_mode'),
            ('Enable Diag Oneplus', 'adb shell diag_mode'),
            ('Mi Assistant Mode', 'adb shell recovery --sideload_auto_reboot'),
            ('Format Data', 'adb shell format data'),
            ('Format Storage', 'adb shell format storage'),
            ('Format Data and Storage', 'adb shell format data && adb shell format storage'),
            ('Wipe Data and Storage', 'adb shell wipe data && adb shell wipe storage'),
            ('Reboot', 'adb reboot'),
            ('Reboot to EDL', 'adb reboot edl'),
            ('Reboot to Recovery', 'adb reboot recovery'),
            ('Reboot to Bootloader', 'adb reboot bootloader'),
            ('Get Device Infos', 'adb shell getprop'),
            ('Shutdown', 'adb shell reboot -p'),
            ('Wipe EFS', 'adb shell wipe efs'),
            ('MTP Mode On', 'adb shell setprop persist.sys.usb.config mtp,adb'),
            ('MTP Mode Off', 'adb shell setprop persist.sys.usb.config none'),
            ('Get Dump', 'adb shell dumpsys'),
            ('Install APK from MTP', 'adb shell pm install -r /sdcard/Download/app.apk'),
            ('Remove FRP', 'adb shell am broadcast -a android.intent.action.MASTER_CLEAR')
        ]

        num_columns = 3  # Adjust the number of columns as needed
        for i, (text, command) in enumerate(buttons):
            row, col = divmod(i, num_columns)
            if isinstance(command, str):
                button = QPushButton(text)
                button.clicked.connect(lambda _, cmd=command: self.output.setText(run_command(cmd)))
            else:
                button = QPushButton(text)
                button.clicked.connect(command)
            layout.addWidget(button, row, col)

        tab.setLayout(layout)
        return tab

    def create_fastboot_tab(self):
        tab = QWidget()
        layout = QGridLayout()

        buttons = [
            ('Read devices', 'fastboot devices'),
            ('Read info', 'fastboot getvar all'),
            ('Read Model', 'fastboot getvar product'),
            ('Read Bootloader', 'fastboot getvar bootloader'),
            ('Read firmware-version', 'fastboot getvar oem firmware-version'),
            ('Read version-baseband', 'fastboot getvar version-baseband'),
            ('Read serialno', 'fastboot getvar serialno'),
            ('Read token', 'fastboot oem get_identifier_token'),
            ('Reboot Bootloader', 'fastboot reboot-bootloader'),
            ('Reboot Recovery', 'fastboot reboot recovery'),
            ('Reboot Fastboot', 'fastboot reboot fastboot'),
            ('Reboot', 'fastboot reboot'),
            ('Slot A', 'fastboot --set-active=a'),
            ('Slot B', 'fastboot --set-active=b'),
            ('Erase NVDATA', 'fastboot erase nvdata'),
            ('Erase NVRAM', 'fastboot erase nvram'),
            ('Erase EFS', 'fastboot erase efs'),
            ('Remove FRP', 'fastboot oem frp-erase'),
            ('Bootloader Unlock', 'fastboot oem unlock'),
            ('Bootloader Lock', 'fastboot oem lock'),
            ('Flash Recovery', lambda: self.flash_file("recovery")),
            ('Flash Boot', lambda: self.flash_file("boot"))
        ]

        num_columns = 3  # Adjust the number of columns as needed
        for i, (text, command) in enumerate(buttons):
            row, col = divmod(i, num_columns)
            if isinstance(command, str):
                button = QPushButton(text)
                button.clicked.connect(lambda _, cmd=command: self.output.setText(run_command(cmd)))
            else:
                button = QPushButton(text)
                button.clicked.connect(command)
            layout.addWidget(button, row, col)

        tab.setLayout(layout)
        return tab

    def create_recovery_tab(self):
        tab = QWidget()
        layout = QGridLayout()

        buttons = [
            ('Reboot to Recovery', 'adb reboot recovery'),
            ('Sideload ZIP', self.sideload_zip),
            ('Wipe Data', 'adb shell recovery --wipe_data'),
            ('Reboot from Recovery', 'adb shell reboot')
        ]

        num_columns = 3  # Adjust the number of columns as needed
        for i, (text, command) in enumerate(buttons):
            row, col = divmod(i, num_columns)
            if isinstance(command, str):
                button = QPushButton(text)
                button.clicked.connect(lambda _, cmd=command: self.output.setText(run_command(cmd)))
            else:
                button = QPushButton(text)
                button.clicked.connect(command)
            layout.addWidget(button, row, col)

        tab.setLayout(layout)
        return tab

    def create_mtk_tab(self):
        tab = QWidget()
        layout = QGridLayout()

        buttons = [
            ('Flash Preloader', lambda: self.flash_file("preloader")),
            ('Read IMEI', lambda: self.output.setText("MTK IMEI Read - Requires MTK Tools"))
        ]

        num_columns = 3  # Adjust the number of columns as needed
        for i, (text, command) in enumerate(buttons):
            row, col = divmod(i, num_columns)
            button = QPushButton(text)
            button.clicked.connect(command)
            layout.addWidget(button, row, col)

        tab.setLayout(layout)
        return tab

    def create_xiaomi_tab(self):
        tab = QWidget()
        layout = QGridLayout()

        buttons = [
            ('Check Properties', lambda: self.check_properties()),
            ('RSA Info', 'adb shell getprop | grep rsa'),
            ('Mi Account Patch V1', lambda: self.output.setText("Xiaomi Patch V1 - Processing...")),
            ('Mi Account Patch V2', lambda: self.output.setText("Xiaomi Patch V2 - Processing...")),
            ('Mi Account Patch V3', lambda: self.output.setText("Xiaomi Patch V3 - Processing...")),
            ('Hardware Version Info', 'adb shell getprop ro.hardware'),
            ('Platform Info', 'adb shell getprop ro.board.platform'),
            ('CIT Check Version Info', 'adb shell getprop ')
            
        ]
        

        num_columns = 3  # Adjust the number of columns as needed
        for i, (text, command) in enumerate(buttons):
            row, col = divmod(i, num_columns)
            if isinstance(command, str):
                button = QPushButton(text)
                button.clicked.connect(lambda _, cmd=command: self.output.setText(run_command(cmd)))
            else:
                button = QPushButton(text)
                button.clicked.connect(command)
            layout.addWidget(button, row, col)

        tab.setLayout(layout)
        return tab

    def install_apk(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(self, "Select APK file", "", "APK Files (*.apk);;All Files (*)", options=options)
        if file_path:
            self.output.setText(run_command(f'adb install "{file_path}"'))

    def flash_file(self, partition):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(self, f"Select {partition} image", "", "Image Files (*.img);;All Files (*)", options=options)
        if file_path:
            self.output.setText(run_command(f'fastboot flash {partition} "{file_path}"'))

    def sideload_zip(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(self, "Select ZIP file", "", "ZIP Files (*.zip);;All Files (*)", options=options)
        if file_path:
            self.output.setText(run_command(f'adb sideload "{file_path}"'))

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = DeviceManager()
    ex.show()
    sys.exit(app.exec_())
