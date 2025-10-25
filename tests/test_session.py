import pytest
from fixlab.session import FIXSession


class DummyConn:
    def __init__(self):
        self.sent = b""

    def sendall(self, data: bytes):
        self.sent += data


def test_send_logon():
    conn = DummyConn()
    sess = FIXSession(conn, heartbeat_interval=1)
    sess.send_logon()
    assert b"35=A" in conn.sent  # Logon


def test_send_message():
    conn = DummyConn()
    sess = FIXSession(conn, heartbeat_interval=1)
    conn.sent = b""
    sess.send_message("8=FIX.4.2|35=D|11=1|10=000|")
    assert b"35=D" in conn.sent


@pytest.mark.parametrize(
    "reason,expected_bytes",
    [
        pytest.param("Unknown Reason", b"58=Unknown Reason", id="with reason"),
        pytest.param(None, b"58=User requested", id="default reason"),
    ],
)
def test_send_logout_parametrized(reason, expected_bytes):
    conn = DummyConn()
    sess = FIXSession(conn, heartbeat_interval=1)
    conn.sent = b""
    if reason is None:
        sess.send_logout()
    else:
        sess.send_logout(reason=reason)
    assert expected_bytes in conn.sent


def test_send_heartbeat():
    conn = DummyConn()
    sess = FIXSession(conn)
    sess.send_heartbeat()
    assert b"35=0" in conn.sent


def test_handle_incoming_logon_starts_heartbeat(monkeypatch):
    conn = DummyConn()
    sess = FIXSession(conn)
    called = {"started": False}

    def fake_start():
        called["started"] = True

    monkeypatch.setattr(sess, "start_heartbeat_loop", fake_start)
    sess.handle_incoming("A", {})
    assert sess.logged_in is True
    assert called["started"] is True


@pytest.mark.parametrize(
    "msg_type,fields,expect_logged_in,expect_running,expected_out,expect_start_called",
    [
        pytest.param("A", {}, True, True, "Received Logon Ack", True, id="logon"),
        pytest.param("0", {}, False, True, "Received Heartbeat", False, id="heartbeat"),
        pytest.param(
            "5", {"58": "bye"}, False, False, "Received Logout: bye", False, id="logout"
        ),
        pytest.param(
            "8",
            {"150": "2"},
            False,
            True,
            "Execution Report: Fill",
            False,
            id="exec report fill",
        ),
        pytest.param(
            "8",
            {"150": "1"},
            False,
            True,
            "Execution Report: Partial Fill",
            False,
            id="exec report partial fill",
        ),
        pytest.param(
            "Z",
            {},
            False,
            True,
            "Received app message (Z)",
            False,
            id="unknown message",
        ),
    ],
)
def test_handle_incoming(
    monkeypatch,
    capsys,
    msg_type,
    fields,
    expect_logged_in,
    expect_running,
    expected_out,
    expect_start_called,
):
    conn = DummyConn()
    sess = FIXSession(conn)

    started = {"val": False}

    def fake_start():
        started["val"] = True

    # Patch start_heartbeat_loop on the instance so we don't spawn threads in tests
    monkeypatch.setattr(sess, "start_heartbeat_loop", fake_start)

    sess.handle_incoming(msg_type, fields)

    captured = capsys.readouterr()
    assert expected_out in captured.out
    assert sess.logged_in is expect_logged_in
    assert sess.running is expect_running
    assert started["val"] is expect_start_called
