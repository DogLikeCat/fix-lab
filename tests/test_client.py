from fixlab import client


class DummySession:
    def __init__(self, conn=None):
        self.sent = []
        self.connection = conn
        self.logged_in = False
        # controls receive_messages loop
        self.running = False
        # captured incoming messages
        self.handled = []

    def send_message(self, msg):
        self.sent.append(msg)

    def send_logon(self):
        self.logged_in = True

    def handle_incoming(self, msg_type, fields):
        self.handled.append((msg_type, fields))


class DummyConn:
    def __init__(self, responses):
        self._data = responses

    def recv(self, n):
        if not self._data:
            return b""
        return self._data.pop(0).encode()


def test_submit_order(monkeypatch):
    # Mock DearPyGui getters
    monkeypatch.setattr(
        client.dpg,
        "get_value",
        lambda tag: {
            "ticker": "GME",
            "side": "buy",
            "quantity": "5",
            "ordtype_toggle": True,
            "ordtype": "limit",
            "price": "50",
        }[tag],
    )

    # Replace global session with dummy (and mark logged in)
    dummy = DummySession()
    dummy.logged_in = True
    monkeypatch.setattr(client, "session", dummy)

    # Call submit_order (it takes sender/app_data/user_data args from DPG)
    client.submit_order(None, None, None)

    assert len(dummy.sent) == 1
    assert "35=D" in dummy.sent[0]
    assert "55=GME" in dummy.sent[0]


def test_get_stocks(monkeypatch):
    # Create a fake dataframe returned by get_tickers
    import pandas as pd

    df = pd.DataFrame([{"symbol": "AAA"}, {"symbol": "BBB"}])

    monkeypatch.setattr(client, "get_tickers", lambda: df)

    stocks = client.get_stocks()
    assert stocks == ["AAA", "BBB"]


def test_receive_messages(monkeypatch):
    # Prepare a dummy session instance with connection that returns a FIX logon
    dummy_conn = DummyConn(["8=FIX.4.2|9=12|35=A|10=000|"])
    s = DummySession(conn=dummy_conn)
    s.running = True

    monkeypatch.setattr(client, "session", s)

    # Run receive_messages; it will read one message then exit when recv returns empty
    client.receive_messages()

    assert len(s.handled) == 1
    assert s.handled[0][0] == "A"


def test_start_connection(monkeypatch):
    # Mock socket to prevent a real connection
    class FakeSocket:
        def __init__(self):
            self._connected = False

        def connect(self, addr):
            self._connected = True

        def recv(self, n):
            return b""

    fake_sock = FakeSocket()

    monkeypatch.setattr(client.socket, "socket", lambda *a, **k: fake_sock)
    monkeypatch.setattr(client, "FIXSession", DummySession)

    # Prevent the background thread from actually starting
    class DummyThread:
        def __init__(self, target=None, daemon=None):
            self._target = target

        def start(self):
            # do not run the target in the test
            return None

    monkeypatch.setattr(client.threading, "Thread", DummyThread)

    # Call start_connection and assert global session is set and logon sent
    client.start_connection()
    assert isinstance(client.session, DummySession)
    assert client.session.logged_in is True
