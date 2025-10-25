import pytest

from fixlab.parser import build_fix_message, parse_fix_message


@pytest.mark.parametrize(
    "fields,seq",
    [
        pytest.param(
            {"11": "TEST1", "55": "AAPL", "38": "100"}, 42, id="standard order"
        ),
        pytest.param(
            {"11": "ID2", "55": "TSLA", "38": "0", "40": "2"}, 1, id="zero qty"
        ),
        pytest.param({}, 999, id="no fields"),
    ],
)
def test_build_and_parse_roundtrip_param(fields, seq):
    """Ensure build_fix_message and parse_fix_message round-trip for several cases."""
    raw = build_fix_message("D", fields, sender="CLIENT", target="SERVER", seq=seq)
    msg_type, parsed = parse_fix_message(raw)
    assert msg_type == "D"
    # Check that provided fields are present in parsed output
    for k, v in fields.items():
        assert parsed.get(k) == str(v)


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param("8=FIX.4.2\x0135=D\x0111=SOHTEST\x01", id="\x01 is SOH character"),
        pytest.param("8=FIX.4.2|35=D|11=SOHTEST|", id="| is SOH character"),
        pytest.param(
            "8=FIX.4.2|35=D|11=SOHTEST|10=000|",
            id="| is SOH character with checksum-like tag",
        ),
    ],
)
def test_parse_fix_message(raw):
    """Parser should accept both \x01 and pipe-delimited messages."""
    msg_type, parsed = parse_fix_message(raw)
    assert msg_type == "D"
    assert parsed.get("11") == "SOHTEST"
