import sqlite3
from fixlab import fixlab_db


def test_db_init_and_insert(tmp_path, monkeypatch):
    """Verify DB is created and insert_order stores a pending order."""
    dbfile = tmp_path / "test.db"
    monkeypatch.setattr(fixlab_db, "DB_FILE", str(dbfile))
    fixlab_db.init_db()
    fixlab_db.insert_order("CL123", "1", "AAPL", 10, 100.0, "2")
    conn = sqlite3.connect(str(dbfile))
    cur = conn.cursor()
    cur.execute("SELECT cl_ord_id, status FROM orders WHERE cl_ord_id=?", ("CL123",))
    row = cur.fetchone()
    assert row[0] == "CL123"
    assert row[1] == "Pending"
    conn.close()


def test_update_order_status(tmp_path, monkeypatch):
    """Verify update_order_status updates the status column."""
    dbfile = tmp_path / "test_update.db"
    monkeypatch.setattr(fixlab_db, "DB_FILE", str(dbfile))
    fixlab_db.init_db()
    fixlab_db.insert_order("CL999", "2", "TSLA", 5, 10.0, "1")

    # Update status
    fixlab_db.update_order_status("CL999", "New")

    conn = sqlite3.connect(str(dbfile))
    cur = conn.cursor()
    cur.execute("SELECT status FROM orders WHERE cl_ord_id=?", ("CL999",))
    row = cur.fetchone()
    assert row[0] == "New"
    conn.close()


def test_insert_execution(tmp_path, monkeypatch):
    """Verify insert_execution inserts a row into executions table."""
    dbfile = tmp_path / "test_exec.db"
    monkeypatch.setattr(fixlab_db, "DB_FILE", str(dbfile))
    fixlab_db.init_db()
    # Insert an order first (not strictly required but realistic)
    fixlab_db.insert_order("CL888", "1", "GME", 2, 20.0, "2")
    fixlab_db.insert_execution("CL888", "1", 1, 1, 20.0)
    conn = sqlite3.connect(str(dbfile))
    cur = conn.cursor()
    cur.execute(
        "SELECT exec_type, leaves_qty, cum_qty, avg_price FROM executions WHERE cl_ord_id=?",
        ("CL888",),
    )
    exec_row = cur.fetchone()
    assert exec_row is not None
    assert exec_row[0] == "1"  # exec_type
    assert exec_row[1] == 1  # leaves_qty
    assert exec_row[2] == 1  # cum_qty
    assert abs(exec_row[3] - 20.0) < 1e-6  # avg_price
    conn.close()
