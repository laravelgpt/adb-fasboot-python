import subprocess
import time
import threading
import sys
import os
import platform

# Try importing dependencies
try:
    import usb.core
    import usb.util
except ImportError:
    print("Error: 'pyusb' module is not installed. Install it with: pip install pyusb")
    sys.exit(1)

try:
    import customtkinter as ctk
    from tkinter import messagebox
except ImportError:
    print("Error: 'customtkinter' module is not installed. Install it with: pip install customtkinter")
    sys.exit(1)

# Vendor IDs for Android brands (MTP-capable devices)
MTP_VENDOR_IDS = {
    0x04e8: "Samsung",      # Samsung
    0x2717: "Xiaomi",       # Xiaomi
    0x2e04: "Vivo",         # Vivo
    0x0e8d: "Tecno",       # Tecno (MediaTek-based)
    0x231d: "Infinix",      # Infinix
    0x0bb4: "HTC",          # HTC
    0x18d1: "Google",       # Google (Nexus/Pixel)
    0x19d2: "ZTE",          # ZTE
    0x1004: "LG",           # LG
    0x22b8: "Motorola"      # Motorola
}

# App intents for launching
APP_INTENTS = {
    "Browser": "am start -a android.intent.action.VIEW -d 'https://www.google.com'",
    "YouTube": "am start -a android.intent.action.VIEW -d 'https://www.youtube.com'",
    "Maps": "am start -a android.intent.action.VIEW -d 'geo:0,0?q=map'"
}

# GUI Class
class MTPBypassApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window setup
        self.title("MTP FRP Bypass Tool - All Brands (No Permissions)")
        self.geometry("450x500")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # USB Port/Device Label
        self.usb_label = ctk.CTkLabel(self, text="Select MTP Device", font=("Arial", 14))
        self.usb_label.pack(pady=10)

        # USB Dropdown
        self.usb_var = ctk.StringVar(value="Scan to detect devices")
        self.usb_dropdown = ctk.CTkOptionMenu(self, variable=self.usb_var, width=350, dynamic_resizing=False)
        self.usb_dropdown.pack(pady=10)

        # Scan Button
        self.scan_button = ctk.CTkButton(self, text="Scan USB Ports", command=self.start_scan_thread, width=150)
        self.scan_button.pack(pady=10)

        # Install Drivers Button
        self.driver_button = ctk.CTkButton(self, text="Install Missing Drivers", command=self.install_drivers, width=150)
        self.driver_button.pack(pady=10)

        # Manual USB Input
        self.manual_label = ctk.CTkLabel(self, text="Or enter Vendor:Product (e.g., 0x04e8:0x1234)", font=("Arial", 12))
        self.manual_label.pack(pady=5)
        self.manual_entry = ctk.CTkEntry(self, width=200)
        self.manual_entry.pack(pady=5)

        # App Selection Label
        self.app_label = ctk.CTkLabel(self, text="Select App to Launch", font=("Arial", 14))
        self.app_label.pack(pady=10)

        # App Dropdown
        self.app_var = ctk.StringVar(value="YouTube")
        self.app_dropdown = ctk.CTkOptionMenu(
            self, values=["Browser", "YouTube", "Maps"], variable=self.app_var, width=200
        )
        self.app_dropdown.pack(pady=10)

        # Start Button
        self.start_button = ctk.CTkButton(self, text="Start", command=self.start_bypass_thread, width=150, height=40)
        self.start_button.pack(pady=20)

        # Status Label
        self.status_label = ctk.CTkLabel(self, text="Status: Ready", font=("Arial", 12))
        self.status_label.pack(pady=10)

        # Initial scan
        self.start_scan_thread()

    # Threaded scan to prevent GUI freeze
    def start_scan_thread(self):
        threading.Thread(target=self.scan_usb_devices, daemon=True).start()

    # Scan USB devices with fixed MTP detection logic
    def scan_usb_devices(self):
        self.status_label.configure(text="Status: Scanning USB devices for MTP...")
        self.scan_button.configure(state="disabled")
        drivers_needed = False
        debug_info = []
        try:
            devices = list(usb.core.find(find_all=True))
            device_list = []

            if not devices:
                device_list = ["No devices detected"]
                self.usb_var.set("No devices detected")
                self.status_label.configure(text="Status: No USB devices found. Connect a device in MTP mode.")
                messagebox.showwarning("No Devices", "No USB devices detected. Ensure your phone is connected and in MTP mode (File Transfer).")
            else:
                mtp_found = False
                drivers_installed = self.check_drivers_installed()
                for dev in devices:
                    brand = MTP_VENDOR_IDS.get(dev.idVendor, "Unknown")
                    dev_str = f"{brand} - Vendor: {hex(dev.idVendor)} Product: {hex(dev.idProduct)}"
                    device_list.append(dev_str)
                    
                    # Simplified MTP detection for devices already in Device Manager
                    mtp_detected = False
                    debug_str = f"{dev_str}: "
                    try:
                        if dev.idVendor in MTP_VENDOR_IDS:
                            # Minimal check: Vendor ID match + any config available
                            if dev.bNumConfigurations > 0:
                                mtp_detected = True
                                debug_str += "MTP detected (Vendor match)"
                            else:
                                debug_str += "No configurations"
                            # Optional deeper check if accessible
                            for cfg in dev:
                                for intf in cfg:
                                    debug_str += f" Class={intf.bInterfaceClass}, Sub={intf.bInterfaceSubClass}, Proto={intf.bInterfaceProtocol}"
                                    if (intf.bInterfaceClass == 6 and intf.bInterfaceSubClass == 1) or \
                                       (intf.bInterfaceProtocol in [0, 1, 2]):
                                        mtp_detected = True
                                        break
                                if mtp_detected:
                                    break
                        else:
                            debug_str += "Unknown vendor"
                    except usb.core.USBError as e:
                        debug_str += f" Error: {str(e)}"
                        if "access denied" in str(e).lower():
                            self.status_label.configure(text=f"Status: Limited detection for {dev_str}")
                            messagebox.showinfo("Permissions Optional", "Running without admin/root limits details. For full detection:\n"
                                                                       "Windows: Run as Administrator\n"
                                                                       "Linux: Use 'sudo' or configure udev rules")
                        elif "not found" in str(e).lower() or "no backend" in str(e).lower():
                            drivers_needed = True
                            self.status_label.configure(text=f"Status: Driver issue detected for {dev_str}")
                        continue

                    debug_info.append(debug_str)
                    if mtp_detected:
                        self.usb_var.set(dev_str)
                        self.status_label.configure(text=f"Status: MTP Device Detected: {dev_str}")
                        mtp_found = True
                    else:
                        self.status_label.configure(text=f"Status: Device found but not confirmed as MTP: {dev_str}")

                if not mtp_found:
                    self.usb_var.set(device_list[0])
                    if drivers_needed and not drivers_installed:
                        self.status_label.configure(text="Status: Scan complete. Drivers missing - install them.")
                        messagebox.showwarning("Driver Issue", "Drivers may be missing. Click 'Install Missing Drivers'.")
                    elif drivers_installed:
                        self.status_label.configure(text="Status: Scan complete. Drivers installed but no MTP detected.")
                        debug_msg = "\n".join(debug_info)
                        messagebox.showinfo("Troubleshooting", f"Device Manager shows MTP, but not detected here. Try:\n"
                                                              "1. Ensure phone is in MTP mode (USB → File Transfer).\n"
                                                              "2. Use a different USB cable/port.\n"
                                                              "3. Reconnect device and rescan.\n"
                                                              "4. Run with admin/root for full detection.\n"
                                                              f"Debug Info:\n{debug_msg}")
                    else:
                        self.status_label.configure(text="Status: Scan complete. No MTP detected - check MTP mode.")
                        messagebox.showinfo("MTP Check", "No MTP devices confirmed. Ensure your phone is in MTP mode (File Transfer).")

            self.usb_dropdown.configure(values=device_list)
            if drivers_needed and not drivers_installed:
                self.driver_button.configure(fg_color="red", text="Install Missing Drivers (Recommended)")
            else:
                self.driver_button.configure(fg_color="green", text="Drivers Detected - Troubleshoot if Needed")
        except Exception as e:
            self.status_label.configure(text=f"Status: Scan error - {str(e)}")
            messagebox.showerror("Error", f"USB Scan Failed: {e}\nCheck drivers or run with admin/root.")
        finally:
            self.scan_button.configure(state="normal")

    # Check if MTP drivers are installed
    def check_drivers_installed(self):
        os_name = platform.system()
        if os_name == "Windows":
            try:
                result = subprocess.run("pnputil /enum-drivers", shell=True, capture_output=True, text=True)
                return "mtp" in result.stdout.lower()
            except subprocess.CalledProcessError:
                return False
        elif os_name == "Linux":
            try:
                result = subprocess.run("mtp-detect", shell=True, capture_output=True, text=True)
                return "libmtp" in result.stdout or result.returncode == 0
            except subprocess.CalledProcessError:
                return False
        elif os_name == "Darwin":  # macOS
            return os.path.exists("/Applications/Android File Transfer.app")
        return False

    # Install missing drivers only if needed
    def install_drivers(self):
        self.status_label.configure(text="Status: Checking and installing MTP drivers if needed...")
        os_name = platform.system()

        if self.check_drivers_installed():
            self.status_label.configure(text="Status: MTP drivers already installed.")
            messagebox.showinfo("Driver Check", "MTP drivers are detected. If no device is found, ensure MTP mode or try admin/root.")
            return

        if os_name == "Windows":
            try:
                subprocess.run("pnputil /scan-devices", shell=True, check=True)
                self.status_label.configure(text="Status: Driver scan triggered. Reconnect device and rescan.")
                messagebox.showinfo("Driver Update", "Windows is scanning for drivers. Reconnect your device and click 'Scan USB Ports'.")
            except subprocess.CalledProcessError:
                driver_urls = {
                    "Samsung": "https://www.samsung.com/us/support/downloads/",
                    "Xiaomi": "https://www.mi.com/global/support/usb-driver",
                    "Vivo": "https://www.vivo.com/en/support/usb-driver",
                    "Tecno/Infinix": "https://www.mediatek.com/products/smartphones/usb-drivers"
                }
                self.status_label.configure(text="Status: Auto-install failed. Manual driver install needed.")
                messagebox.showinfo("Manual Install", f"Download drivers:\nSamsung: {driver_urls['Samsung']}\nXiaomi: {driver_urls['Xiaomi']}\nVivo: {driver_urls['Vivo']}\nTecno/Infinix: {driver_urls['Tecno/Infinix']}\nThen reconnect and rescan.")
        elif os_name == "Linux":
            try:
                subprocess.run("sudo apt-get install -y mtp-tools libmtp-dev", shell=True, check=True)
                self.status_label.configure(text="Status: MTP tools installed. Reconnect device and rescan.")
                messagebox.showinfo("Driver Update", "MTP tools installed. Reconnect your device and click 'Scan USB Ports'.")
            except subprocess.CalledProcessError:
                self.status_label.configure(text="Status: Driver install failed. Run manually.")
                messagebox.showinfo("Manual Install", "Run: sudo apt-get install mtp-tools libmtp-dev\nThen reconnect and rescan.")
        elif os_name == "Darwin":  # macOS
            self.status_label.configure(text="Status: Install Android File Transfer manually.")
            messagebox.showinfo("Manual Install", "Download Android File Transfer: https://www.android.com/filetransfer/\nInstall, reconnect, and rescan.")
        else:
            self.status_label.configure(text="Status: Unsupported OS for auto-install.")
            messagebox.showerror("Error", "Auto-install not supported on this OS. Install drivers manually.")

    # Find selected or manually entered MTP device
    def find_mtp_device(self):
        selected_device = self.usb_var.get()
        manual_input = self.manual_entry.get().strip()

        if manual_input:
            try:
                vendor_id, product_id = map(lambda x: int(x, 16), manual_input.split(":"))
                dev = usb.core.find(idVendor=vendor_id, idProduct=product_id)
                if dev:
                    brand = MTP_VENDOR_IDS.get(dev.idVendor, "Unknown")
                    self.status_label.configure(text=f"Status: Manual device selected: {brand} ({manual_input})")
                    return dev
                else:
                    self.status_label.configure(text="Status: Manual device not found.")
                    return None
            except ValueError:
                self.status_label.configure(text="Status: Invalid manual input format.")
                return None

        if "No devices detected" in selected_device or "Scan" in selected_device:
            self.status_label.configure(text="Status: No valid device selected.")
            return None

        try:
            vendor_id = int(selected_device.split("Vendor: ")[1].split(" ")[0], 16)
            product_id = int(selected_device.split("Product: ")[1], 16)
            dev = usb.core.find(idVendor=vendor_id, idProduct=product_id)
            if dev and dev.idVendor in MTP_VENDOR_IDS:
                brand = MTP_VENDOR_IDS.get(dev.idVendor, "Unknown")
                self.status_label.configure(text=f"Status: MTP Device Selected: {brand} ({selected_device})")
                return dev
            else:
                self.status_label.configure(text="Status: Selected device not recognized as MTP.")
                return None
        except Exception as e:
            self.status_label.configure(text=f"Status: Device selection error - {e}")
            return None

    # Trigger selected app
    def trigger_app(self, device, app_name):
        self.status_label.configure(text=f"Status: Attempting to launch {app_name}...")

        # Use ADB (no USB permission needed)
        adb_command = f"adb shell {APP_INTENTS[app_name]}"
        try:
            subprocess.run(adb_command, shell=True, check=True, timeout=10)
            self.status_label.configure(text=f"Status: {app_name} launched via ADB.")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            self.status_label.configure(text="Status: ADB failed or timed out. Ensure ADB is set up.")
            messagebox.showinfo("ADB Issue", "ADB failed. Ensure USB debugging is enabled and ADB is installed.")

        # Placeholder for MTP command
        print(f"Simulating MTP command to open {app_name} (not implemented).")

    # Threaded start to prevent GUI freeze
    def start_bypass_thread(self):
        threading.Thread(target=self.start_bypass, daemon=True).start()

    # Start bypass process
    def start_bypass(self):
        self.status_label.configure(text="Status: Validating device...")
        self.start_button.configure(state="disabled")
        mtp_device = self.find_mtp_device()
        if not mtp_device:
            self.start_button.configure(state="normal")
            return

        selected_app = self.app_var.get()
        self.trigger_app(mtp_device, selected_app)
        time.sleep(5)
        self.status_label.configure(text=f"Status: Check device for {selected_app} popup.")
        self.start_button.configure(state="normal")

    # Clean up on close
    def on_closing(self):
        self.quit()
        self.destroy()

# Main execution
if __name__ == "__main__":
    app = MTPBypassApp()
    app.mainloop()