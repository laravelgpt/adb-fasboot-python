import tkinter as tk
from tkinter import ttk
import subprocess as subprocess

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

    results = []
    for prop, name in info.items():
        value = get_property(prop)
        if value:
            results.append(f"{name}: {value}")

    log_results(results)

def log_results(results):
    log_box.delete(1.0, tk.END)
    log_box.insert(tk.END, "\n".join(results))

# Create the main window
root = tk.Tk()
root.title("Device Info Checker")

# Create a button to trigger the check
check_button = tk.Button(root, text="Check Device Info", command=check_info)
check_button.pack(pady=20)

# Create a text box to display the results
log_box = tk.Text(root, wrap='word', height=30, width=80)
log_box.pack(pady=20)

# Run the application
root.mainloop()
