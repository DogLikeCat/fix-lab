import socket
from loguru import logger
import threading
import time
import random
from fixlab.parser import build_fix_message, parse_fix_message
from fixlab.fixlab_db import (
    insert_order,
    update_order_status,
    insert_execution,
    init_db,
)

HOST = "127.0.0.1"
PORT = 5001


def send_execution_report(
    conn, cl_ord_id, symbol, side, qty, price, exec_type, ord_status, exec_id=None
):
    """Helper: Build + send ExecutionReport message."""
    if not exec_id:
        exec_id = f"EXEC_{int(time.time() * 1000)}"
    exec_report = build_fix_message(
        "8",  # ExecutionReport
        {
            "150": exec_type,  # ExecType
            "39": ord_status,  # OrdStatus
            "11": cl_ord_id,
            "17": exec_id,
            "55": symbol,
            "54": side,
            "38": qty,
            "44": price,
        },
        sender="SERVER",
        target="CLIENT",
    )
    conn.sendall(exec_report.encode())
    logger.info(
        f"Sent ExecutionReport ({exec_type}/{ord_status}) for order {cl_ord_id}"
    )


def simulate_fill(conn, cl_ord_id, side, symbol, qty, price):
    """Simulate a delayed execution report (partial/full fill)."""

    def _fill():
        time.sleep(random.uniform(1, 3))  # Simulate network/market delay

        # Randomly choose full or partial fill
        is_partial = random.choice([True, False])
        failed = random.choice([False, False, False, True])  # 25% chance to fail
        filled_qty = (
            int(qty) if not is_partial else int(int(qty) * random.uniform(0.3, 0.7))
        )
        if failed:
            # ------------- FAILURE SIMULATION ----------------
            exec_type = "8"  # ExecType=8 (Rejected)
            ord_status = "8"  # OrdStatus=Rejected

            exec_report = build_fix_message(
                "8",
                {
                    "150": exec_type,
                    "39": ord_status,
                    "11": cl_ord_id,
                    "17": f"EXEC{random.randint(1000,9999)}",
                    "55": symbol,
                    "54": side,
                    "38": qty,
                    "44": price,
                    "58": "Order rejected by simulator (random fail)",
                },
                sender="SERVER",
                target="CLIENT",
            )
            conn.sendall(exec_report.encode())
            update_order_status(cl_ord_id, "Rejected")
            logger.warning(f"Simulated order rejection for {cl_ord_id}")
            return

        exec_type = "1" if is_partial else "2"  # 1 = Partial, 2 = Filled
        ord_status = "1" if is_partial else "2"

        exec_report = build_fix_message(
            "8",  # ExecutionReport
            {
                "150": exec_type,
                "39": ord_status,
                "11": cl_ord_id,
                "17": f"EXEC{random.randint(1000,9999)}",
                "55": symbol,
                "54": side,
                "38": qty,
                "14": str(filled_qty),
                "44": price,
            },
            sender="SERVER",
            target="CLIENT",
        )

        conn.sendall(exec_report.encode())
        insert_execution(
            cl_ord_id,
            exec_type,
            int(qty) - filled_qty,  # leaves_qty
            filled_qty,  # cum_qty
            float(price),  # avg_price
        )
        update_order_status(cl_ord_id, "PartiallyFilled" if is_partial else "Filled")

        logger.info(
            f"Sent simulated {'partial' if is_partial else 'full'} fill for {cl_ord_id}"
        )

        # If it was partial, send final fill later
        if is_partial:
            time.sleep(random.uniform(1, 2))
            final_report = build_fix_message(
                "8",
                {
                    "150": "2",  # ExecType=Filled
                    "39": "2",  # OrdStatus=Filled
                    "11": cl_ord_id,
                    "17": f"EXEC{random.randint(1000,9999)}",
                    "55": symbol,
                    "54": side,
                    "38": qty,
                    "14": qty,  # total filled qty
                    "44": price,
                },
                sender="SERVER",
                target="CLIENT",
            )
            conn.sendall(final_report.encode())
            insert_execution(
                cl_ord_id,
                exec_type="2",  # Filled
                leaves_qty=0,
                cum_qty=int(qty),
                avg_price=float(price),
            )
            update_order_status(cl_ord_id, "Filled")
            logger.info(f"Sent final fill for {cl_ord_id}")

    threading.Thread(target=_fill, daemon=True).start()


def handle_message(raw, conn):
    msg_type, msg_fields = parse_fix_message(raw)
    print(f"Received message type: {msg_type}")
    print(f"Received message: {raw}")

    if msg_type == "A":  # Logon
        logger.info("Received Logon")
        response = build_fix_message(
            "A", {"98": 0, "108": 30}, sender="SERVER", target="CLIENT"
        )
        conn.sendall(response.encode())
    elif msg_type == "D":  # NewOrderSingle
        logger.info("NewOrderSingle")
        cl_ord_id = msg_fields.get("11", "UNKNOWN")
        logger.info(f"cl_ord_id: {cl_ord_id}")
        side = msg_fields.get("54", "")
        symbol = msg_fields.get("55", "")
        qty = int(msg_fields.get("38", "0"))
        price = float(msg_fields.get("44", "0"))
        ord_type = msg_fields.get("40", "2")

        # Insert and acknowledge new order
        insert_order(cl_ord_id, side, symbol, qty, price, ord_type)
        # Send initial NEW ExecutionReport
        exec_report = build_fix_message(
            "8",
            {
                "150": "0",  # ExecType=New
                "39": "0",  # OrdStatus=New
                "11": cl_ord_id,
                "17": f"EXEC{random.randint(1000,9999)}",
                "55": symbol,
                "54": side,
                "38": qty,
                "44": price,
            },
            sender="SERVER",
            target="CLIENT",
        )
        conn.sendall(exec_report.encode())
        update_order_status(cl_ord_id, "New")

        # Start fill simulation
        simulate_fill(conn, cl_ord_id, side, symbol, qty, price)
    elif msg_type == "F":  # Order Cancel Request
        cl_ord_id = msg_fields.get("11")
        update_order_status(cl_ord_id, "Cancelled")
        send_execution_report(
            conn, cl_ord_id, "", "", 0, 0.0, exec_type="4", ord_status="4"
        )

    elif msg_type == "5":  # Logout
        logger.info("Logout received, closing connection")
        conn.close()
        return False
    return True


def main():
    logger.info(f"Server starting on {HOST}:{PORT}")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT))
        s.listen(1)
        conn, addr = s.accept()
        logger.info(f"Connection from {addr}")
        with conn:
            buffer = ""
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                buffer += data.decode()
                # Process messages delimited by SOH
                if buffer.endswith("|"):
                    keep_going = handle_message(buffer, conn)
                    buffer = ""
                    if not keep_going:
                        break


if __name__ == "__main__":
    init_db()
    main()
