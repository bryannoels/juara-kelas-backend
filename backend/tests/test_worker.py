import base64
import json

from services.queue import decode_envelope


def _push(payload: dict, message_id: str = "m1") -> dict:
    data = base64.b64encode(json.dumps(payload).encode()).decode()
    return {"message": {"data": data, "messageId": message_id}}


def test_decode_envelope_reads_payload_and_message_id():
    out = decode_envelope(_push({"student_id": "s1", "quiz_date": "2026-11-11"}, "abc"))
    assert out["student_id"] == "s1"
    assert out["quiz_date"] == "2026-11-11"
    assert out["message_id"] == "abc"


def test_decode_envelope_rejects_bad_base64():
    try:
        decode_envelope({"message": {"data": "!!!not-base64", "messageId": "x"}})
    except Exception:
        return
    raise AssertionError("expected an error for malformed data")