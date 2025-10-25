from datetime import datetime, UTC

SOH = "|"


def build_fix_message(msg_type, fields, sender="CLIENT", target="SERVER", seq=1):
    now = datetime.now(UTC).strftime("%Y%m%d-%H:%M:%S")
    header = [
        ("8", "FIX.4.2"),
        ("35", msg_type),
        ("49", sender),
        ("56", target),
        ("34", str(seq)),
        ("52", now),
    ]
    body = [(str(k), str(v)) for k, v in fields.items()]
    msg = header + body
    raw = SOH.join(f"{k}={v}" for k, v in msg) + SOH
    checksum = sum(ord(c) for c in raw) % 256
    raw += f"10={checksum:03}{SOH}"
    return raw


def parse_fix_message(raw_msg: str):
    """
    Parse a raw FIX string like:
      8=FIX.4.2|35=D|55=AAPL|38=100|10=123|
    Returns: (msg_type, fields_dict)
    """
    # Normalize separators
    raw_msg = raw_msg.replace("\x01", "|").strip()

    # Split into tag-value pairs
    pairs = raw_msg.split("|")
    fields = {}
    for p in pairs:
        if "=" not in p:
            continue
        tag, val = p.split("=", 1)
        fields[tag] = val

    msg_type = fields.get("35", None)
    return msg_type, fields
