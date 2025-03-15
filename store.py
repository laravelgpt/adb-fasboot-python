def xiaomi_adb_read_info():
    output = run_command("adb shell getprop")
    result_text.delete("1.0", ctk.END)
    result_text.insert(ctk.END, output)

xiaomi_info_adb_button = ctk.CTkButton(xiaomi_adb_tab, text="Read Info", command=xiaomi_adb_read_info)
xiaomi_info_adb_button.grid(row=0, column=1, padx=5, pady=5, sticky="w")