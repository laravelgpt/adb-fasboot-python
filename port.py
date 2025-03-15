import subprocess
import tkinter as tk
from tkinter import ttk, messagebox

def get_connected_devices():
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
        messagebox.showerror("Error", f"Failed to detect devices: {e}")
        return []

def refresh_device_list():
    # Get the list of connected devices
    devices = get_connected_devices()

    # Update the values in the Combobox
    device_combobox["values"] = devices

    # Set the default value to the first device (if any)
    if devices:
        device_combobox.set(devices[0])
    else:
        device_combobox.set("No devices found")

# Create the main application window
root = tk.Tk()
root.title("Android Device Detector")

# Create a label for the dropdown
label = tk.Label(root, text="Select an Android Device:")
label.pack(pady=10)

# Create a Combobox (dropdown) to display the devices
device_combobox = ttk.Combobox(root, width=50, state="readonly")
device_combobox.pack(pady=10)

# Create a refresh button
refresh_button = tk.Button(root, text="Refresh", command=refresh_device_list)
refresh_button.pack(pady=10)

# Initial refresh to populate the dropdown
refresh_device_list()

# Run the application
root.mainloop()