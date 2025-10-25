import sqlite3

DB_FILE = "fixlab.db"


def get_connection():
    return sqlite3.connect(DB_FILE)


def init_db():
    conn = get_connection()
    c = conn.cursor()

    # Create tables if they don't exist
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cl_ord_id TEXT UNIQUE,
            side TEXT,
            symbol TEXT,
            qty INTEGER,
            price REAL,
            ord_type TEXT,
            status TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """
    )

    c.execute(
        """
        CREATE TABLE IF NOT EXISTS executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cl_ord_id TEXT,
            exec_type TEXT,
            leaves_qty INTEGER,
            cum_qty INTEGER,
            avg_price REAL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """
    )

    conn.commit()
    conn.close()


def insert_order(cl_ord_id, side, symbol, qty, price, ord_type):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO orders (cl_ord_id, side, symbol, qty, price, ord_type, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
        (cl_ord_id, side, symbol, qty, price, ord_type, "Pending"),
    )
    conn.commit()
    conn.close()


def update_order_status(cl_ord_id, new_status):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        """
        UPDATE orders SET status=? WHERE cl_ord_id=?
    """,
        (new_status, cl_ord_id),
    )
    conn.commit()
    conn.close()


def insert_execution(cl_ord_id, exec_type, leaves_qty, cum_qty, avg_price):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO executions (cl_ord_id, exec_type, leaves_qty, cum_qty, avg_price)
        VALUES (?, ?, ?, ?, ?)
    """,
        (cl_ord_id, exec_type, leaves_qty, cum_qty, avg_price),
    )
    conn.commit()
    conn.close()
