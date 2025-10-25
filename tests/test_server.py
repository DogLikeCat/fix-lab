import types
import pytest
from fixlab import server
from fixlab.parser import parse_fix_message


class DummyConn:
    def __init__(self):
        self.sent = b""

    def sendall(self, data: bytes):
        self.sent += data


@pytest.fixture
def conn():
    return DummyConn()


@pytest.fixture
def immediate_thread(monkeypatch):
    """Patch server.threading.Thread so targets execute synchronously for tests."""

    class ImmediateThread:
        def __init__(self, target=None, args=(), kwargs=None, daemon=None):
            self._target = target
            self._args = args or ()
            self._kwargs = kwargs or {}

        def start(self):
            self._target(*self._args, **self._kwargs)

    monkeypatch.setattr(
        server, "threading", types.SimpleNamespace(Thread=ImmediateThread)
    )


def test_handle_new_order_single(tmp_path, monkeypatch, conn):
    # Ensure DB file is local test file and stub DB functions
    monkeypatch.setattr(server, "insert_order", lambda *a, **k: None)
    monkeypatch.setattr(server, "update_order_status", lambda *a, **k: None)

    raw = "8=FIX.4.2|35=D|11=CLTEST|55=GME|54=1|38=10|44=100|10=000|"
    ok = server.handle_message(raw, conn)
    assert ok is True
    assert b"35=8" in conn.sent


@pytest.mark.parametrize(
    "exec_id",
    ["MYEXEC", None],
)
def test_send_execution_report_parametrized(conn, exec_id):
    if exec_id:
        server.send_execution_report(
            conn, "CLX", "AAPL", "1", 10, 100.0, "1", "1", exec_id=exec_id
        )
        msg = conn.sent.decode()
        _, fields = parse_fix_message(msg)
        assert fields.get("17") == "MYEXEC"
    else:
        server.send_execution_report(conn, "CLY", "TSLA", "2", 5, 50.0, "1", "1")
        msg = conn.sent.decode()
        _, fields = parse_fix_message(msg)
        assert fields.get("17", "").startswith("EXEC_")


def _patch_time_noop(monkeypatch):
    monkeypatch.setattr(
        server,
        "time",
        types.SimpleNamespace(sleep=lambda s: None, time=server.time.time),
    )


def _patch_db_noop(monkeypatch, updated_list, execs_list):
    monkeypatch.setattr(
        server, "update_order_status", lambda cl, s: updated_list.append((cl, s))
    )
    monkeypatch.setattr(
        server,
        "insert_execution",
        lambda cl, et=None, lq=None, cq=None, ap=None, **kwargs: execs_list.append(
            (cl, et, lq, cq, ap)
        ),
    )


@pytest.mark.parametrize(
    "random_choice,random_uniform,expect_status,expect_exec150",
    [
        pytest.param((False, True), 0, "Rejected", "8", id="rejected"),
        pytest.param((True, False), 0.5, "Filled", "1", id="partial"),
        pytest.param((False, False), 0, "Filled", "2", id="full"),
    ],
)
def test_simulate_fill_variants(
    monkeypatch,
    conn,
    immediate_thread,
    random_choice,
    random_uniform,
    expect_status,
    expect_exec150,
):
    updated = []
    execs = []

    _patch_time_noop(monkeypatch)
    _patch_db_noop(monkeypatch, updated, execs)

    # Build deterministic fake random based on parameters
    choices = iter(random_choice)

    def choice(seq):
        return next(choices)

    def uniform(a, b):
        return random_uniform

    fake_random = types.SimpleNamespace(
        choice=choice, uniform=uniform, randint=lambda a, b: 9999
    )
    monkeypatch.setattr(server, "random", fake_random)

    server.simulate_fill(conn, "CLXVAR", "1", "SYM", 10, 1.0)

    sent = conn.sent.decode()
    # Ensure an execution report was sent and that expected exec type appears
    assert f"150={expect_exec150}" in sent or f"39={expect_exec150}" in sent
    # Ensure status update was called with expected final status
    assert any(s == expect_status for (_cl, s) in updated)
