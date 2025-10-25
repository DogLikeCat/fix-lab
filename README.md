# fix-lab
A small, educational FIX 4.2 testbed: a lightweight Python FIX server and a DearPyGui-based client that implement basic session behavior, message parsing/building, and simulated execution reports. Useful for learning FIX, reproducing message flows, and demonstrating trade-support scenarios.

## Features
- Minimal FIX parser and builder (SOH replaced by `|` for readability)
- Session handling with Logon/Heartbeat/Logout
- Simulated order lifecycle: NewOrderSingle -> ExecutionReports (partial + fill + failure)
- DearPyGui client for interactive order entry
- SQLite persistence for orders and executions

## Requirements
- Python 3.12 recommended
- See `requirements.txt` for pinned runtime and dev dependencies

Quick runtime dependencies (installed via pip):
- loguru
- dearpygui
- requests
- pandas

Dev tools included (also in `requirements.txt`): pytest, mypy, ruff, black

## Initial Setup
1. Run install Script

```bash
bash scripts/initial_setup.sh
```

2. Update API Key:
- Go to https://finnhub.io/register and register
- Find API key: https://finnhub.io/dashboard
- Update scripts/secrets.sh with API key

## Subsequent Running of the Application
1. Initialize the DB and start the server (in one terminal):

```bash
source server.sh
```

2. In another terminal start the GUI client:

```bash
source client.sh
```

The GUI will attempt to connect to `127.0.0.1:5001` and you can submit orders. The server simulates partial and final fills and writes events to `fixlab.db`. It also simulates failure to fill.

## Examining the Database
1. In a terminal go into sqlite:

```bash
sqlite3 fixlab.db
```

2. Run queries on the database
```sql
select * from executions;
select * from orders;
```

3. Exit

```bash
.exit
```

## Running tests

```bash
pytest -q
```

## Development notes
- The FIX 'SOH' character is represented by `|` in the code for readability; the parser accepts `\x01` as well.
- `fixlab/parser.py` contains `build_fix_message` and `parse_fix_message`
- `fixlab/session.py` contains `FIXSession` with `send_logon`, `send_heartbeat`, `send_logout`, and `send_message`.
- `fixlab/server.py` contains simulated fills and uses `fixlab_db.py` for persistence.
