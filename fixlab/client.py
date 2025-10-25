import dearpygui.dearpygui as dpg
import socket
import threading
import time
from loguru import logger
from fixlab.parser import build_fix_message, parse_fix_message
from fixlab.session import FIXSession
from fixlab.api_wrapper import get_tickers, get_profile, get_quote

HOST = "127.0.0.1"
PORT = 5001

# ----------------------------
# Network / FIX session
# ----------------------------

session = None


def start_connection():
    global session
    try:
        conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        conn.connect((HOST, PORT))
        logger.info(f"Connected to FIX server at {HOST}:{PORT}")

        session = FIXSession(conn)
        session.send_logon()

        threading.Thread(target=receive_messages, daemon=True).start()
    except Exception as e:
        logger.error(f"Connection failed: {e}")


def receive_messages():
    while session.running:
        try:
            data = session.connection.recv(4096).decode()
            if not data:
                break
            msg_type, fields = parse_fix_message(data)
            session.handle_incoming(msg_type, fields)
        except Exception as e:
            logger.error(f"Error receiving messages: {e}")
            break


# ----------------------------
# GUI Callbacks
# ----------------------------


def toggle_ordtype(sender, app_data, user_data):
    """Toggle between limit and market and show/hide price input"""
    if dpg.get_value(sender):
        dpg.show_item("price_container")
        dpg.hide_item("market")
    else:
        dpg.hide_item("price_container")
        dpg.show_item("market")


def submit_order(sender, app_data, user_data):
    if not session or not session.logged_in:
        logger.warning("Not connected or not logged in yet")
        return

    order = {
        "Ticker": dpg.get_value("ticker"),
        "Side": dpg.get_value("side"),
        "Quantity": dpg.get_value("quantity"),
        "OrderType": dpg.get_value("ordtype_toggle"),
        "Price": dpg.get_value("price")
        if dpg.get_value("ordtype") == "limit"
        else "Market",
    }

    side_conv = {"buy": "1", "sell": "2"}
    ordType_conv = {True: "2", False: "1"}  # Limit (2) | Market (1)
    clordid = f"ORDER{threading.get_ident()}_{int(time.time_ns())}"  # unique order ID

    fix_msg = build_fix_message(
        "D",
        {
            "11": clordid,
            "21": "1",
            "55": order["Ticker"],
            "54": side_conv[order["Side"]],
            "38": order["Quantity"],
            "40": ordType_conv[order["OrderType"]],
            "44": order["Price"] if order["OrderType"] == "limit" else "0",
        },
    )

    session.send_message(fix_msg)


# ----------------------------
# GUI Setup
# ----------------------------
def on_ticker_change(sender, app_data, user_data):
    stock = app_data  # new ticker symbol

    profile = get_profile(stock)
    quote = get_quote(stock)
    dpg.set_value(
        "stock_info",
        f"Name: {profile.get('name', 'N/A')} | Price: {quote.get('c', 'N/A')}",
    )
    dpg.set_value(
        "day_range", f"Day High: {quote.get('h', 'N/A')} | Low: {quote.get('l', 'N/A')}"
    )
    dpg.set_value("price", quote.get("c", 0))
    dpg.set_value("market_price", f"Market Price: {quote.get('c', 0)}")


def on_ticker_search(sender, app_data, user_data):
    """Filter ticker list dynamically as user types"""
    query = app_data.upper()
    all_tickers = user_data

    # Filter by prefix match
    filtered = [t for t in all_tickers if t.startswith(query)] if query else all_tickers

    # Update list items
    dpg.configure_item("ticker_list", items=filtered)

    # Dynamically adjust visible items (max 6)
    dpg.configure_item("ticker_list", num_items=min(len(filtered), 6))


def on_ticker_select(sender, app_data, user_data):
    """User selected a ticker from the list"""
    dpg.set_value("ticker_search", app_data)
    dpg.configure_item("ticker_list", items=[], num_items=0)  # hide after select
    on_ticker_change(None, app_data, None)


def ticker_selector():
    all_tickers = get_stocks()

    dpg.add_text("Ticker:")
    dpg.add_input_text(
        tag="ticker_search",
        hint="Type ticker (e.g. AAPL, ACME...)",
        callback=on_ticker_search,
        user_data=all_tickers,
    )

    # Start hidden (0 items, empty list)
    dpg.add_listbox(
        items=[],
        num_items=0,
        tag="ticker_list",
        callback=on_ticker_select,
        user_data=all_tickers,
    )


def get_stocks():
    df = get_tickers()
    return sorted(df["symbol"].tolist())


def setup_gui():
    dpg.create_context()
    with dpg.window(label="Mini FIX Trader", width=400, height=475):
        # Ticker dropdown
        ticker_selector()

        stock = dpg.get_value("ticker")
        profile = get_profile(stock)
        quote = get_quote(stock)

        dpg.add_text(
            f"Name: {profile.get('name', 'N/A')} | Price: {quote.get('c', 'N/A')}",
            tag="stock_info",
        )
        dpg.add_text(
            f"Day High: {quote.get('h', 'N/A')} | Low: {quote.get('l', 'N/A')}",
            tag="day_range",
        )

        # Side radio buttons
        dpg.add_text("Side:")
        with dpg.group(horizontal=True):
            dpg.add_radio_button(items=["buy", "sell"], default_value="buy", tag="side")

        # Quantity input
        dpg.add_text("Quantity:")
        dpg.add_input_text(tag="quantity", default_value="1")

        # Limit/Market toggle
        dpg.add_text("Order Type:")
        dpg.add_checkbox(
            label="Limit Order",
            default_value=True,
            callback=toggle_ordtype,
            tag="ordtype_toggle",
        )
        dpg.set_value("ordtype_toggle", True)  # initial value

        # Price input inside a container to show/hide
        with dpg.group(tag="price_container"):
            dpg.add_text("Price:")
            dpg.add_input_text(tag="price", default_value=quote.get("c", 0))

        with dpg.group(tag="market"):
            dpg.add_text(f"Market Price: {quote.get('c', 0)}", tag="market_price")

        # Submit button
        dpg.add_button(label="Submit Order", callback=submit_order)
        dpg.hide_item("market")

    dpg.create_viewport(title="Mini FIX Trader", width=400, height=475)
    dpg.setup_dearpygui()
    dpg.show_viewport()
    dpg.start_dearpygui()
    dpg.destroy_context()


def main():
    start_connection()
    setup_gui()


if __name__ == "__main__":
    main()
