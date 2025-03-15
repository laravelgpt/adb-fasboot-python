import sys
import os
import subprocess
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit, QLabel, QTabWidget, QFileDialog, QGridLayout, QComboBox, QToolBar, QAction
import customtkinter as ctk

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
        self.setWindowTitle('Device Manager V1')
        self.setGeometry(100, 100, 800, 600)

        main_layout = QHBoxLayout()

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

    def create_adb_tab(self):
        tab = QWidget()
        layout = QGridLayout()

        buttons = [
            ('Read Info', 'adb devices -l'),
            ('Reboot Fastboot', 'adb reboot bootloader'),
            ('Reboot FastbootD', 'adb reboot fastboot'),
            ('Enable Diag Xiaomi', 'adb shell diag_mode'),
            ('Read HW Info', 'adb shell getprop'),
            ('Install APK', self.install_apk),
            ('Reboot Recovery', 'adb reboot recovery'),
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

    def create_fastboot_tab(self):
        tab = QWidget()
        layout = QGridLayout()

        buttons = [
            ('Read Info', 'fastboot devices'),
            ('Reboot Bootloader', 'fastboot reboot-bootloader'),
            ('Reboot', 'fastboot reboot'),
            ('Reboot Recovery', 'fastboot reboot recovery'),
            ('Reboot Fastboot', 'fastboot reboot fastboot'),
            ('Reboot Bootloader', 'fastboot reboot-bootloader'),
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
            ('RSA Info', 'adb shell getprop | grep rsa'),
            ('Mi Account Patch V1', lambda: self.output.setText("Xiaomi Patch V1 - Processing...")),
            ('Mi Account Patch V2', lambda: self.output.setText("Xiaomi Patch V2 - Processing...")),
            ('Mi Account Patch V3', lambda: self.output.setText("Xiaomi Patch V3 - Processing..."))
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
