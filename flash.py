from unittest import result
import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import subprocess
import os
import re

# Set theme
ctk.set_appearance_mode("dark")  # Dark mode
ctk.set_default_color_theme("green")  # Green theme

# Global variables for process control
running_process = None
stop_flag = False

# Function to run ADB/Fastboot commands with stop capability
def run_command(command, update_progress=None):
    global running_process, stop_flag
    try:
        process = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        running_process = process
        output = ""
        for line in process.stdout:
            if stop_flag:
                process.terminate()
                stop_flag = False
                return "Operation stopped by user\n"
            output += line
            if update_progress:
                update_progress()
        output += process.stderr.read()
        running_process = None
        return output
    except Exception as e:
        running_process = None
        return f"Error: {str(e)}"

# Function to stop ongoing operation
def stop_operation():
    global stop_flag
    stop_flag = True
    stop_button.configure(state="disabled")
    progressbar.stop()

# Function to fetch partition size
def get_partition_size(partition):
    output = run_command(f"adb shell blockdev --getsize64 /dev/block/bootdevice/by-name/{partition}")
    if output and output.strip().isdigit():
        size_bytes = int(output.strip())
        if size_bytes < 1024**2:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024**3:
            return f"{size_bytes / (1024**2):.1f} MB"
        else:
            return f"{size_bytes / (1024**3):.1f} GB"
    return "Unknown"

# Function to detect devices and update dropdown
def check_devices():
    adb_output = run_command("adb devices")
    fastboot_output = run_command("fastboot devices")
    
    devices = []
    if "List of devices attached" in adb_output:
        for line in adb_output.splitlines()[1:]:
            if line.strip() and "device" in line:
                devices.append(f"ADB: {line.split()[0]}")
    if fastboot_output.strip():
        for line in fastboot_output.splitlines():
            if line.strip():
                devices.append(f"Fastboot: {line.split()[0]}")
    
    device_dropdown.configure(values=devices if devices else ["No devices detected"])
    device_dropdown.set(devices[0] if devices else "No devices detected")
    result_text.delete("1.0", ctk.END)
    #result_text.insert(ctk.END, "ADB Devices:\n" + adb_output + "\nFastboot Devices:\n" + fastboot_output)

# Xiaomi-Specific Functions (example implementation)
def xiaomi_adb_sideload():
    file_path = filedialog.askopenfilename(title="Select Firmware File", filetypes=[("ZIP files", "*.zip")])
    if file_path:
        progressbar.start()
        stop_button.configure(state="normal")
        output = run_command(f"adb sideload {file_path}")
        progressbar.stop()
        stop_button.configure(state="disabled")
        result_text.delete("1.0", ctk.END)
        result_text.insert(ctk.END, output)
    else:
        messagebox.showwarning("Warning", "No file selected!")

def xiaomi_recovery_populate_partitions():
    recovery_partition_table.delete(*recovery_partition_table.get_children())
    dir_path = load_dir_entry.get()
    files = [f for f in os.listdir(dir_path) if os.path.isfile(os.path.join(dir_path, f))] if dir_path and os.path.isdir(dir_path) else []
    
    adb_devices = run_command("adb devices")
    partitions = []
    if "device" in adb_devices:
        output = run_command("adb shell ls -l /dev/block/bootdevice/by-name/")
        if "No such file" not in output and output.strip():
            partitions = [line.split()[-1] for line in output.splitlines() if line.strip() and not line.startswith("total")]
    
    if not partitions:
        partitions = [
            "aboot", "boot", "cache", "cust", "devcfg", "dsp", "frp", "fsc", "fsg",
            "hyp", "keymaster", "misc", "modem", "oem", "odm", "persist", "recovery",
            "rpm", "sbl1", "sec", "splash", "ssd", "system", "tz", "userdata", "vendor",
            "xbl", "xbl_config", "cmnlib", "cmnlib64", "devinfo", "dip", "dpo", "msadp",
            "apdp", "limits", "logfs", "rawdump", "sti", "storsec", "toolsfv"
        ]

    for i, partition in enumerate(sorted(partitions), start=1):
        serial = f"R{i:03d}"
        size = get_partition_size(partition) if "device" in adb_devices else "Unknown"
        hex_addr = "0x{:08x}".format(i * 0x1000000)
        location = f"/dev/block/bootdevice/by-name/{partition}"
        file = next((f for f in files if partition in f.lower()), "") if files else ""
        recovery_partition_table.insert("", "end", values=(False, serial, partition, size, hex_addr, location, file))

def xiaomi_recovery_read_info():
    xiaomi_recovery_populate_partitions()
    result_text.delete("1.0", ctk.END)
    result_text.insert(ctk.END, "Xiaomi Recovery partition info updated in Treeview with all partitions.\n")

def xiaomi_fastboot_populate_partitions():
    fastboot_partition_table.delete(*fastboot_partition_table.get_children())
    dir_path = load_dir_entry.get()
    files = [f for f in os.listdir(dir_path) if os.path.isfile(os.path.join(dir_path, f))] if dir_path and os.path.isdir(dir_path) else []
    
    fastboot_devices = run_command("fastboot devices")
    partitions = []
    if fastboot_devices.strip():
        output = run_command("fastboot getvar all")
        for line in output.splitlines():
            match = re.search(r"partition-(size|type):(\w+):?\s*(0x[0-9a-fA-F]+)?", line)
            if match and match.group(2) not in [p[0] for p in partitions]:
                partition = match.group(2)
                size_hex = match.group(3) if match.group(3) else None
                size = (f"{int(size_hex, 16) / (1024**2):.1f} MB" if int(size_hex, 16) < 1024**3 else f"{int(size_hex, 16) / (1024**3):.1f} GB") if size_hex else "Unknown"
                partitions.append((partition, size))
    
    if not partitions:
        partitions = [
            ("aboot", "32 MB"), ("boot", "32 MB"), ("cache", "256 MB"), ("cust", "512 MB"),
            ("devcfg", "1 MB"), ("dsp", "16 MB"), ("frp", "1 MB"), ("fsc", "1 MB"),
            ("fsg", "2 MB"), ("hyp", "1 MB"), ("keymaster", "1 MB"), ("misc", "1 MB"),
            ("modem", "128 MB"), ("oem", "64 MB"), ("odm", "1 GB"), ("persist", "32 MB"),
            ("recovery", "64 MB"), ("rpm", "1 MB"), ("sbl1", "1 MB"), ("sec", "1 MB"),
            ("splash", "8 MB"), ("ssd", "1 MB"), ("system", "4 GB"), ("tz", "1 MB"),
            ("userdata", "16 GB"), ("vendor", "2 GB"), ("xbl", "4 MB"), ("xbl_config", "1 MB"),
            ("cmnlib", "1 MB"), ("cmnlib64", "1 MB"), ("devinfo", "1 MB"), ("dip", "1 MB"),
            ("dpo", "1 MB"), ("msadp", "1 MB"), ("apdp", "1 MB")
        ]
    
    for i, (partition, size) in enumerate(sorted(partitions, key=lambda x: x[0]), start=1):
        serial = f"F{i:03d}"
        hex_addr = "0x{:08x}".format(i * 0x1000000)
        location = partition
        file = next((f for f in files if partition in f.lower()), "") if files else ""
        fastboot_partition_table.insert("", "end", values=(False, serial, partition, size, hex_addr, location, file))

def xiaomi_fastboot_read_info():
    xiaomi_fastboot_populate_partitions()
    result_text.delete("1.0", ctk.END)
    result_text.insert(ctk.END, "Xiaomi Fastboot partition info updated in Treeview with all partitions.\n")

# Placeholder functions for other brands
def placeholder_function():
    result_text.delete("1.0", ctk.END)
    result_text.insert(ctk.END, "Functionality not yet implemented for this brand.\n")

# Load Directory Function
def load_directory():
    dir_path = filedialog.askdirectory(title="Select Directory")
    if dir_path:
        load_dir_entry.delete(0, ctk.END)
        load_dir_entry.insert(0, dir_path)
        brand = brand_notebook.tab(brand_notebook.get())
        mode = mode_notebooks[brand].tab(mode_notebooks[brand].get())
        if brand == "Xiaomi":
            if mode == "Recovery":
                xiaomi_recovery_read_info()
            elif mode == "Fastboot":
                xiaomi_fastboot_read_info()

# Toggle radio button in Treeview
def toggle_selection(event):
    item = event.widget.identify_row(event.y)
    if item:
        current_value = event.widget.item(item, "values")[0]
        new_value = not current_value
        values = list(event.widget.item(item, "values"))
        values[0] = new_value
        event.widget.item(item, values=values)

# GUI Setup
root = ctk.CTk()
root.title("Mobile Management Tool")
root.geometry("1500x1000")

# Configure root grid for responsiveness
root.grid_rowconfigure(0, weight=1)
root.grid_columnconfigure(0, weight=1)

# Main Frame
main_frame = ctk.CTkFrame(root)
main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
main_frame.grid_rowconfigure(0, weight=1)
main_frame.grid_columnconfigure(0, weight=1)  # Left frame
main_frame.grid_columnconfigure(1, weight=2)  # Right frame (larger weight for log)

# Left Side: Brand and Mode Tabs Frame
left_frame = ctk.CTkFrame(main_frame)
left_frame.grid(row=0, column=0, sticky="nsew", padx=5)
left_frame.grid_rowconfigure(0, weight=1)  # Brand tabs
left_frame.grid_rowconfigure(1, weight=3)  # Partition table
left_frame.grid_rowconfigure(2, weight=0)  # Directory footer
left_frame.grid_columnconfigure(0, weight=1)    # Partition table

# Right Side: Device Check and Log Frame
right_frame = ctk.CTkFrame(main_frame)
right_frame.grid(row=0, column=1, sticky="nsew", padx=5)
right_frame.grid_rowconfigure(0, weight=0)  # Device check
right_frame.grid_rowconfigure(1, weight=1)  # Log area
right_frame.grid_rowconfigure(2, weight=0)  # Progress footer
right_frame.grid_columnconfigure(0, weight=1)   # Log area

# Brand Notebook (Main Tabs)
brand_notebook = ctk.CTkTabview(left_frame)
brand_notebook.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
brand_notebook.grid_rowconfigure(10, weight=1)   # Brand tabs
brand_notebook.grid_columnconfigure(10, weight=1)    # Brand tabs

# Dictionary to store mode notebooks for each brand
mode_notebooks = {}

# Brands and their sub-tabs
brands = ["Android","ASUS","HUAWEI","INFINIX","IPHONE","ITEL","LENOVO","MEDIATEK","MEIZU","NOKIA","ONE PLUS","OPPO","REALME","SAMSUNG","TECNO","VIVO","XIAOMI","XIAOMI AUTH"]

for brand in brands:
    brand_tab = brand_notebook.add(brand)
    mode_notebooks[brand] = ctk.CTkTabview(brand_tab)
    mode_notebooks[brand].grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
    mode_notebooks[brand].grid_rowconfigure(0, weight=1)
    mode_notebooks[brand].grid_columnconfigure(0, weight=1)
    
    # Add sub-tabs: ADB, Fastboot, Recovery
    mode_notebooks[brand].add("ADB")
    mode_notebooks[brand].add("Fastboot")
    mode_notebooks[brand].add("Recovery")
    if brand == "INFINIX" or brand == "Tecno":
        mode_notebooks[brand].add("MTK")
        mode_notebooks[brand].add("SPD")
        
    if brand == "Android":
        mode_notebooks[brand].add("MTP")

# Populate Xiaomi tabs with controls
# Xiaomi ADB Tab
xiaomi_adb_tab = mode_notebooks["XIAOMI"].tab("ADB")
xiaomi_adb_tab.grid_rowconfigure(0, weight=0)
xiaomi_adb_tab.grid_rowconfigure(1, weight=0)
xiaomi_adb_tab.grid_rowconfigure(2, weight=1)  # Spacer
xiaomi_adb_tab.grid_columnconfigure(12, weight=1)

def get_devices():
    try:
        result = subprocess.run(['adb', 'devices'], capture_output=True, text=True)
        output = result.stdout
        devices = []
        for line in output.splitlines():
            if "\tdevice" in line:
                devices.append(line.split("\t")[0])
        return devices
    except Exception:
        return []

def get_property(prop):
    try:
        result = subprocess.check_output(['adb', 'shell', 'getprop', prop], universal_newlines=True).strip()
        return result if result else None
    except subprocess.CalledProcessError:
        return None

def check_info():
    info = {
        "ro.product.vendor.manufacturer": "Manufacturer",
        "ro.product.vendor_dlkm.brand": "Brand",
        "ro.product.vendor.model": "Model",
        "ro.product.vendor.name": "VendorName",
        "ro.product.marketname": "MarketName",
        "ro.miui.build.region": "Region",
        "ro.boot.hardware": "Hardware",
        "ro.soc.manufacturer": "SOCManufacturer",
        "ro.soc.model": "SOCModel",
        "ro.soc.platform": "SOCPlatform",
        "ro.board.platform": "BoardPlatform",
        "ro.boot.serialno": "SerialNo",
        "ro.snowflake.deviceid": "DeviceID",
        "ro.ril.oem.psno": "PSNO",
        "ro.ril.oem.sno": "SNO",
        "ro.ril.oem.sw_ver": "SWVer",
        "ro.boot.hwc": "HWC",
        "ro.boot.hwlevel": "HW Level",
        "ro.boot.hwversion": "HW Version",
        "ro.boot.cid": "CID",
        "ro.boot.mid": "MID",
        "ro.boot.carrier": "Carrier",
        "ro.boot.carrierid": "CarrierID",
        "ro.bootimage.build.version.incremental": "IncrementalVersion",
        "ro.bootimage.build.version.release": "ReleaseVersion",
        "ro.bootimage.build.version.release_or_codename": "ReleaseOrCodename",
        "ro.product.vendor.device": "VendorDevice",
        "ro.bootimage.build.version.sdk": "SDK Version",
        "ro.build.version.security_patch": "Security Patch",
        "persist.sys.timezone": "Time zone",
        "ro.product.cpu.abi": "CPU",
        "ro.ril.miui.imei0": "IMEI0",
        "ro.ril.miui.imei1": "IMEI1",
        "ro.ril.oem.imei": "OEM IMEI",
        "ro.ril.oem.imei1": "OEM IMEI1",
        "ro.ril.oem.imei2": "OEM IMEI2",
        "gsm.sim.operator.iso-country": "ISO Country",
        "gsm.sim.operator.numeric": "Operator Numeric",
        "gsm.sim.operator.alpha": "Operator Alpha",
        "gsm.sim.operator.alpha-short": "Operator Alpha Short",
        "gsm.sim.operator.numeric": "Operator Numeric",
        "gsm.sim.state": "SIM State",
        "gsm.operator.alpha": "Operator Roming",
        "ro.rom.zone": "ROM Zone",
        "ro.secure": "Secure",
        "ro.secureboot.devicelock": "Device Lock",
        "ro.secureboot.lockstate": "Lock State",
        "ro.crypto.state": "Crypto State",
        "gsm.version.baseband": "Baseband",
        "ro.system_ext.build.version.release": "SystemExtRelease",
        "ro.boot.flash.locked": "FlashLocked",
        "ro.boot.force_normal_boot": "ForceNormalBoot",
        "ro.boot.meta_log_disable": "MetaLogDisable",
        "ro.boot.mode": "BootMode",
        "ro.boot.product.hardware.sku": "Product Hardware SKU",
        "ro.boot.product.name": "Product Name",
        "ro.boot.slot_suffix": "Slot",
        "ro.boot.verifiedbootstate": "VerifiedBootState",
        "ro.boot.vbmeta.device_state": "VBMetaDeviceState",
        "ro.boot.vbmeta.avb_version": "VBMetaAVBVersion",
        "ro.frp.pst": "FRP PST",
        "ro.frp.pst.version": "FRP PST Version",
        "ro.bootimage.build.date": "BuildDate",
        "ro.bootimage.build.fingerprint": "Fingerprint",
        "ro.bootimage.build.host": "BuildHost",
    }
    output = []
    for prop, name in info.items():
        value = get_property(prop)
        if value:
            output.append(f"{name}: {value}")

    result_text.delete("1.0", ctk.END)
    result_text.insert(ctk.END, "\n".join(output))
   
    
check_button = ctk.CTkButton(xiaomi_adb_tab, text="Check Device Info", command=check_info)
check_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")

reboot_recovery_button = ctk.CTkButton(xiaomi_adb_tab, text="Reboot Recovery", command=lambda: run_command("adb reboot recovery"))
reboot_recovery_button.grid(row=0, column=1, padx=5, pady=5, sticky="w")

reboot_bootloader_button = ctk.CTkButton(xiaomi_adb_tab, text="Reboot Bootloader", command=lambda: run_command("adb reboot bootloader"))
reboot_bootloader_button.grid(row=0, column=1, padx=5, pady=5, sticky="w")
reboot_bootloader_button.grid(row=0, column=2, padx=5, pady=5, sticky="w")

reboot_system_button = ctk.CTkButton(xiaomi_adb_tab, text="Reboot System", command=lambda: run_command("adb reboot system"))
reboot_system_button.grid(row=0, column=2, padx=5, pady=5, sticky="w")
reboot_system_button.grid(row=0, column=3, padx=5, pady=5, sticky="w")

reboot_fastboot_button = ctk.CTkButton(xiaomi_adb_tab, text="Reboot Fastboot", command=lambda: run_command("adb reboot fastboot"))
reboot_fastboot_button.grid(row=0, column=2, padx=5, pady=5, sticky="w")
reboot_fastboot_button.grid(row=1, column=0, padx=5, pady=5, sticky="w")

reboot_fastbootd_button = ctk.CTkButton(xiaomi_adb_tab, text="Reboot Fastbootd", command=lambda: run_command("adb shell reboot fastboot"))
reboot_fastbootd_button.grid(row=0, column=2, padx=5, pady=5, sticky="w")
reboot_fastbootd_button.grid(row=1, column=1, padx=5, pady=5, sticky="w")

reboot_modem_button = ctk.CTkButton(xiaomi_adb_tab, text="Reboot Modem", command=lambda: run_command("adb shell reboot modem"))
reboot_modem_button.grid(row=0, column=2, padx=5, pady=5, sticky="w")
reboot_modem_button.grid(row=1, column=2, padx=5, pady=5, sticky="w")

enable_diag_button = ctk.CTkButton(xiaomi_adb_tab, text="Enable Diag", command=lambda: run_command("adb shell setprop sys.usb.config diag,adb"))
enable_diag_button.grid(row=1, column=0, padx=5, pady=5, sticky="w")
enable_diag_button.grid(row=2, column=0, padx=5, pady=5, sticky="w")

enable_diag_new_button = ctk.CTkButton(xiaomi_adb_tab, text="Enable Diag (New)", command=lambda: run_command("adb shell setprop sys.usb.config diag,adb"))
enable_diag_new_button.grid(row=1, column=1, padx=5, pady=5, sticky="w")
enable_diag_new_button.grid(row=2, column=1, padx=5, pady=5, sticky="w")

enable_diag_no_root_button = ctk.CTkButton(xiaomi_adb_tab, text="Enable Diag (No Root)", command=lambda: run_command("adb shell setprop sys.usb.config diag,adb"))
enable_diag_no_root_button.grid(row=1, column=2, padx=5, pady=5, sticky="w")
enable_diag_no_root_button.grid(row=2, column=2, padx=5, pady=5, sticky="w")

read_info_diag_button = ctk.CTkButton(xiaomi_adb_tab, text="Read Info (Diag)", command=lambda: run_command("adb shell getprop"))
read_info_diag_button.grid(row=1, column=3, padx=5, pady=5, sticky="w")
read_info_diag_button.grid(row=3, column=0, padx=5, pady=5, sticky="w")

# Xiaomi Fastboot Tab
xiaomi_fastboot_tab = mode_notebooks["XIAOMI"].tab("Fastboot")
xiaomi_fastboot_tab.grid_rowconfigure(0, weight=0)
xiaomi_fastboot_tab.grid_rowconfigure(1, weight=1)  # Spacer
xiaomi_fastboot_tab.grid_columnconfigure(0, weight=1)
read_info_fastboot_button = ctk.CTkButton(xiaomi_fastboot_tab, text="Read Info", command=xiaomi_fastboot_read_info)
read_info_fastboot_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")

# Xiaomi Recovery Tab
xiaomi_recovery_tab = mode_notebooks["XIAOMI"].tab("Recovery")
xiaomi_recovery_tab.grid_rowconfigure(0, weight=0)
xiaomi_recovery_tab.grid_rowconfigure(1, weight=1)  # Spacer
xiaomi_recovery_tab.grid_columnconfigure(0, weight=1)
read_info_recovery_button = ctk.CTkButton(xiaomi_recovery_tab, text="Read Info", command=xiaomi_recovery_read_info)
read_info_recovery_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")
sideload_button = ctk.CTkButton(xiaomi_recovery_tab, text="Start Sideload", command=xiaomi_adb_sideload)
sideload_button.grid(row=1, column=0, padx=5, pady=5, sticky="w")

# Placeholder controls for other brands
for brand in brands[1:]:  # Skip Xiaomi
    for mode in ["ADB", "Fastboot", "Recovery"]:
        tab = mode_notebooks[brand].tab(mode)
        tab.grid_rowconfigure(0, weight=0)
        tab.grid_rowconfigure(1, weight=1)  # Spacer
        tab.grid_columnconfigure(0, weight=1)
        placeholder_button = ctk.CTkButton(tab, text=f"{mode} Placeholder", command=placeholder_function)
        placeholder_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        # Populate Infinix | Tecno tabs with controls
        # Infinix | Tecno MTK Tab
        infinix_tecnomtk_tab = mode_notebooks["INFINIX"].tab("MTK")
        infinix_tecnomtk_tab.grid_rowconfigure(0, weight=0)
        infinix_tecnomtk_tab.grid_rowconfigure(1, weight=1)  # Spacer
        infinix_tecnomtk_tab.grid_columnconfigure(0, weight=1)
        mtk_placeholder_button = ctk.CTkButton(infinix_tecnomtk_tab, text="MTK Placeholder", command=placeholder_function)
        mtk_placeholder_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")

        # Infinix | Tecno SPD Tab
        infinix_tecnospd_tab = mode_notebooks["INFINIX"].tab("SPD")
        infinix_tecnospd_tab.grid_rowconfigure(0, weight=0)
        infinix_tecnospd_tab.grid_rowconfigure(1, weight=1)  # Spacer
        infinix_tecnospd_tab.grid_columnconfigure(0, weight=1)
        spd_placeholder_button = ctk.CTkButton(infinix_tecnospd_tab, text="SPD Placeholder", command=placeholder_function)
        spd_placeholder_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        # Populate Android tabs with controls
        # Android MTP Tab
        android_mtp_tab = mode_notebooks["Android"].tab("MTP")
        android_mtp_tab.grid_rowconfigure(0, weight=0)
        android_mtp_tab.grid_rowconfigure(1, weight=1)  # Spacer
        android_mtp_tab.grid_columnconfigure(0, weight=1)
        mtp_browser_button = ctk.CTkButton(android_mtp_tab, text="Open Browser", command=lambda: run_command("adb shell am start -a android.intent.action.VIEW -d file:///sdcard/"))
        mtp_samsung_browser_button = ctk.CTkButton(android_mtp_tab, text="Open Samsung Browser", command=lambda: run_command("adb shell am start -n com.sec.android.app.sbrowser/.SBrowserMainActivity"))
        mtp_google_maps_button = ctk.CTkButton(android_mtp_tab, text="Open Google Maps", command=lambda: run_command("adb shell am start -a android.intent.action.VIEW -d geo:0,0?q=Google"))
        mtp_youtube_button = ctk.CTkButton(android_mtp_tab, text="Open YouTube", command=lambda: run_command("adb shell am start -a android.intent.action.VIEW -d https://www.youtube.com"))

        mtp_browser_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        mtp_samsung_browser_button.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        mtp_google_maps_button.grid(row=0, column=2, padx=5, pady=5, sticky="w")
        mtp_youtube_button.grid(row=0, column=3, padx=5, pady=5, sticky="w")
        mtp_browser_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        mtp_dialog_button = ctk.CTkButton(android_mtp_tab, text="Open Dialog", command=lambda: run_command("adb shell am start -a android.intent.action.GET_CONTENT"))
        mtp_dialog_button.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        # Android ADB Tab
        android_adb_tab = mode_notebooks["Android"].tab("ADB")
        android_adb_tab.grid_rowconfigure(0, weight=0)
        android_adb_tab.grid_rowconfigure(1, weight=1)  # Spacer
        android_adb_tab.grid_columnconfigure(0, weight=1)
        adb_placeholder_button = ctk.CTkButton(android_adb_tab, text="ADB Placeholder", command=placeholder_function)
        adb_placeholder_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")

        # Android Fastboot Tab
        android_fastboot_tab = mode_notebooks["Android"].tab("Fastboot")
        android_fastboot_tab.grid_rowconfigure(0, weight=0)
        android_fastboot_tab.grid_rowconfigure(1, weight=1)  # Spacer
        android_fastboot_tab.grid_columnconfigure(0, weight=1)
        fastboot_placeholder_button = ctk.CTkButton(android_fastboot_tab, text="Fastboot Placeholder", command=placeholder_function)
        fastboot_placeholder_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")

        # Android Recovery Tab
        android_recovery_tab = mode_notebooks["Android"].tab("Recovery")
        android_recovery_tab.grid_rowconfigure(0, weight=0)
        android_recovery_tab.grid_rowconfigure(1, weight=1)  # Spacer
        android_recovery_tab.grid_columnconfigure(0, weight=1)
        recovery_placeholder_button = ctk.CTkButton(android_recovery_tab, text="Recovery Placeholder", command=placeholder_function)
        recovery_placeholder_button.grid(row=0, column=0, padx=5, pady=5, sticky="w")

# Partition Table Frame
partition_frame = ctk.CTkFrame(left_frame)
partition_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
partition_frame.grid_rowconfigure(0, weight=1)
partition_frame.grid_columnconfigure(0, weight=1)
partition_frame.grid_columnconfigure(1, weight=0)  # Scrollbar

# Recovery Partition Table
recovery_partition_table = ttk.Treeview(partition_frame, 
                                        columns=("Select", "Serial", "Partition", "Size", "Hex Address", "Location", "File"), 
                                        show="headings", 
                                        height=15, 
                                        selectmode="none")
recovery_partition_table.heading("Select", text="Select")
recovery_partition_table.heading("Serial", text="Serial")
recovery_partition_table.heading("Partition", text="Partition Name")
recovery_partition_table.heading("Size", text="Partition Size")
recovery_partition_table.heading("Hex Address", text="Hex Address")
recovery_partition_table.heading("Location", text="Partition Location")
recovery_partition_table.heading("File", text="File")
recovery_partition_table.column("Select", width=50, anchor="center")
recovery_partition_table.column("Serial", width=80)
recovery_partition_table.column("Partition", width=150)
recovery_partition_table.column("Size", width=100)
recovery_partition_table.column("Hex Address", width=150)
recovery_partition_table.column("Location", width=200)
recovery_partition_table.column("File", width=200)
recovery_partition_table.grid(row=0, column=0, sticky="nsew")
recovery_partition_table.bind("<Button-1>", toggle_selection)

scrollbar_recovery = ttk.Scrollbar(partition_frame, orient="vertical", command=recovery_partition_table.yview)
scrollbar_recovery.grid(row=0, column=1, sticky="ns")
recovery_partition_table.configure(yscrollcommand=scrollbar_recovery.set)

# Fastboot Partition Table
fastboot_partition_table = ttk.Treeview(partition_frame, 
                                        columns=("Select", "Serial", "Partition", "Size", "Hex Address", "Location", "File"), 
                                        show="headings", 
                                        height=15, 
                                        selectmode="none")
fastboot_partition_table.heading("Select", text="Select")
fastboot_partition_table.heading("Serial", text="Serial")
fastboot_partition_table.heading("Partition", text="Partition Name")
fastboot_partition_table.heading("Size", text="Partition Size")
fastboot_partition_table.heading("Hex Address", text="Hex Address")
fastboot_partition_table.heading("Location", text="Partition Location")
fastboot_partition_table.heading("File", text="File")
fastboot_partition_table.column("Select", width=50, anchor="center")
fastboot_partition_table.column("Serial", width=80)
fastboot_partition_table.column("Partition", width=150)
fastboot_partition_table.column("Size", width=100)
fastboot_partition_table.column("Hex Address", width=150)
fastboot_partition_table.column("Location", width=200)
fastboot_partition_table.column("File", width=200)
fastboot_partition_table.bind("<Button-1>", toggle_selection)

# Footer: Directory Input in Left Frame
footer_frame_left = ctk.CTkFrame(left_frame)
footer_frame_left.grid(row=2, column=0, sticky="sew", padx=5, pady=5)
footer_frame_left.grid_columnconfigure(0, weight=0)  # Label
footer_frame_left.grid_columnconfigure(1, weight=1)  # Entry
footer_frame_left.grid_columnconfigure(2, weight=0)  # Button

load_dir_label = ctk.CTkLabel(footer_frame_left, text="Load Directory:")
load_dir_label.grid(row=0, column=0, padx=5, pady=5, sticky="w")
load_dir_entry = ctk.CTkEntry(footer_frame_left)
load_dir_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
load_dir_button = ctk.CTkButton(footer_frame_left, text="Browse", command=load_directory)
load_dir_button.grid(row=0, column=2, padx=5, pady=5, sticky="w")

# Right Side: Device Check Frame
device_frame = ctk.CTkFrame(right_frame)
device_frame.grid(row=0, column=0, sticky="new", padx=5, pady=5)
device_frame.grid_columnconfigure(0, weight=0)  # Label
device_frame.grid_columnconfigure(1, weight=1)  # Dropdown
device_frame.grid_columnconfigure(2, weight=0)  # Button

device_label = ctk.CTkLabel(device_frame, text="Detected Devices:")
device_label.grid(row=0, column=0, padx=5, pady=5, sticky="w")
device_dropdown = ctk.CTkComboBox(device_frame, state="readonly")
device_dropdown.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
check_devices_button = ctk.CTkButton(device_frame, text="Check Devices", command=check_devices)
check_devices_button.grid(row=0, column=2, padx=5, pady=5, sticky="w")

# Log Area
log_area = ctk.CTkFrame(right_frame)
log_area.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
log_area.grid_rowconfigure(0, weight=1)
log_area.grid_columnconfigure(0, weight=1)

result_text = ctk.CTkTextbox(log_area)
result_text.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)

# Footer: Progressbar and Stop Button in Right Frame
footer_frame_right = ctk.CTkFrame(right_frame)
footer_frame_right.grid(row=2, column=0, sticky="sew", padx=5, pady=5)
footer_frame_right.grid_columnconfigure(0, weight=1)  # Progressbar
footer_frame_right.grid_columnconfigure(1, weight=0)  # Button

progressbar = ctk.CTkProgressBar(footer_frame_right)
progressbar.grid(row=0, column=0, padx=5, pady=5, sticky="ew")
stop_button = ctk.CTkButton(footer_frame_right, text="Stop", command=stop_operation, state="disabled", fg_color="red")
stop_button.grid(row=0, column=1, padx=5, pady=5, sticky="w")

# Tab Switch Logic
def switch_table(event):
    brand = brand_notebook.tab(brand_notebook.get())
    mode = mode_notebooks[brand].tab(mode_notebooks[brand].get())
    if mode == "Recovery":
        recovery_partition_table.grid(row=0, column=0, sticky="nsew")
        fastboot_partition_table.grid_forget()
    elif mode == "Fastboot":
        fastboot_partition_table.grid(row=0, column=0, sticky="nsew")
        recovery_partition_table.grid_forget()
    else:
        recovery_partition_table.grid_forget()
        fastboot_partition_table.grid_forget()

# Bind tab change events


# Initial setup
check_devices()  # Initial device check

# Start the application
root.mainloop()