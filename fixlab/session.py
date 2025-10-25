import time
import threading
from fixlab.parser import build_fix_message


class FIXSession:
    def __init__(self, connection, heartbeat_interval=30):
        self.connection = connection
        self.heartbeat_interval = heartbeat_interval
        self.logged_in = False
        self.running = True
        self.last_heartbeat = time.time()

    def send_logon(self):
        msg = build_fix_message(
            "A",
            {
                "98": "0",  # Encryption: None
                "108": str(self.heartbeat_interval),
            },
        )
        self.connection.sendall(msg.encode())
        print("→ Sent Logon")

    def send_heartbeat(self):
        msg = build_fix_message("0", {})
        self.connection.sendall(msg.encode())
        print("→ Sent Heartbeat")

    def send_logout(self, reason="User requested"):
        msg = build_fix_message("5", {"58": reason})
        self.connection.sendall(msg.encode())
        print("→ Sent Logout")

    def start_heartbeat_loop(self):
        def loop():
            while self.running:
                if time.time() - self.last_heartbeat > self.heartbeat_interval:
                    self.send_heartbeat()
                    self.last_heartbeat = time.time()
                time.sleep(1)

        t = threading.Thread(target=loop, daemon=True)
        t.start()

    def handle_incoming(self, msg_type, fields):
        if msg_type == "A":
            print("← Received Logon Ack")
            self.logged_in = True
            self.start_heartbeat_loop()
        elif msg_type == "0":
            print("← Received Heartbeat")
        elif msg_type == "5":
            print(f"← Received Logout: {fields.get('58', '')}")
            self.running = False
        elif msg_type == "8":
            exec_type_conversion = {
                "0": "New",
                "1": "Partial Fill",
                "2": "Fill",
                "4": "Cancelled",
                "8": "Rejected",
            }
            ExecType = exec_type_conversion[fields.get("150", "")]
            print(f"← Received Execution Report: {ExecType}")
        else:
            print(f"← Received app message ({msg_type})")

    def send_message(self, msg):
        self.connection.sendall(msg.encode())
        # print(f"Sent: {msg.strip()}")
