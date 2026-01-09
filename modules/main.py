import machine
import _thread
import time
import json
import os
import network
import bluetooth
import gc

# --- SYSTEM SETTINGS ---
CONFIG_FILE = "pass.cfg" 
OS_NAME = "Pico_w_OS-Pico"
VERSION = "0.3-Vault"

# --- DATABASE & VAULT FUNCTIONS ---
def load_data():
    if CONFIG_FILE not in os.listdir():
        return {"users": {}, "vault": {}}
    
    with open(CONFIG_FILE, "r") as f:
        try:
            data = json.load(f)
            # FIX: If the old file doesn't have "users", wrap it in the new format
            if "users" not in data:
                print("Updating system file format...")
                return {"users": data, "vault": {}}
            return data
        except:
            return {"users": {}, "vault": {}}

def save_data(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f)

def first_time_setup():
    print(f"--- {OS_NAME} INITIAL SETUP ---")
    user = input("Create Admin Username: ")
    pw = input("Create Admin Password: ")
    # Structure to hold both users and their secret notes
    database = {"users": {user: pw}, "vault": {}}
    save_data(database)
    print("System Initialized. Rebooting...")
    time.sleep(1)
    machine.reset()

# --- BACKGROUND HEARTBEAT ---
def background_task():
    # Pico W LED
    led = machine.Pin("LED", machine.Pin.OUT)
    while True:
        led.toggle()
        time.sleep(0.8)

# --- STARTUP ---
if CONFIG_FILE not in os.listdir():
    first_time_setup()

_thread.start_new_thread(background_task, ())

# --- LOGIN ---
db = load_data()
logged_in = False
current_user = ""
while not logged_in:
    print(f"\n--- {OS_NAME} LOGIN ---")
    u = input("Username: ")
    p = input("Password: ")
    if u in db["users"] and db["users"][u] == p:
        print("\nACCESS GRANTED")
        logged_in = True
        current_user = u
    else:
        print("Invalid login credentials.")

# --- MAIN OS SHELL ---
print(f"\nWelcome to PicoWOS v{VERSION}")
print("Type 'help' for commands.")

while True:
    cmd = input(f"{current_user}@Pico_w_os:~$ ").strip().lower()

    if cmd == "help":
        print("BT: ble (start bluetooth advertising)")
        print("Vault: store (save a secret), view (see secrets)")
        print("System: wifi, info, adduser, logout, reboot, wipe")

    elif cmd == "ble":
        print("Starting Bluetooth...")
        ble = bluetooth.BLE()
        ble.active(True)
        # The name 'Pico-Home-Smart' converted to BLE advertising bytes
        # 
        name = "Pico-Home-Smart"
        adv_name = b'\x02\x01\x06' + bytes([len(name) + 1, 0x09]) + name.encode()
        ble.gap_advertise(100, adv_name)
        print(f"Bluetooth is ON as '{name}'")

    elif cmd == "store":
        key = input("Enter Label (e.g. Gmail): ")
        secret = input("Enter Secret/Password: ")
        db = load_data()
        db["vault"][key] = secret
        save_data(db)
        print("Saved to secure vault.")
        
    elif cmd == "wipe":
        # Security check: Make sure they really want to do this
        confirm = input("!!! WARNING !!! This will delete all users and the vault. Proceed? (y/n): ").lower()
        
        if confirm == "y":
            try:
                # Remove the database file
                os.remove(CONFIG_FILE)
                print("Wiping system data...")
                time.sleep(1)
                
                # Restart the Pico to trigger 'First Time Setup'
                print("Rebooting to setup mode...")
                time.sleep(1)
                machine.reset()
            except OSError:
                print("Error: System file not found or already deleted.")
        else:
            print("Wipe cancelled.")

    elif cmd == "view":
        db = load_data()
        if not db["vault"]:
            print("Vault is empty.")
        else:
            print("--- SECURE VAULT ---")
            for k, v in db["vault"].items():
                print(f"{k}: {v}")

    elif cmd == "wifi":
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        ssid = input("WiFi SSID: ")
        pw = input("WiFi Pass: ")
        wlan.connect(ssid, pw)
        print("Connecting...")
        # Give it a moment to connect
        t = 10
        while not wlan.isconnected() and t > 0:
            time.sleep(1)
            t -= 1
        print("Connected!" if wlan.isconnected() else "Failed.")

    elif cmd == "info":
        print(f"OS: {OS_NAME} | Hardware: Pico W")
        print(f"Memory Free: {gc.mem_free()} bytes")

    elif cmd == "adduser":
        new_u = input("Username: ")
        new_p = input("Password: ")
        db = load_data()
        db["users"][new_u] = new_p
        save_data(db)
        print(f"User '{new_u}' added.")

    elif cmd == "logout" or cmd == "reboot":
        print("Rebooting...")
        time.sleep(0.5)
        machine.reset()

    elif cmd == "":
        continue
    else:
        print(f"Command '{cmd}' not found.")
