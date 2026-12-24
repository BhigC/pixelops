from scripts.smoke_test_m1 import build_visionpsy_payload


def test_build_visionpsy_payload_enforces_image_first_and_no_thinking():
    payload = build_visionpsy_payload(b"\x89PNG\r\n\x1a\nstub", "Read dialog")
    content = payload["messages"][0]["content"]
    assert content[0]["type"] == "image_url"
    assert content[0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert content[1] == {"type": "text", "text": "Read dialog"}
    assert payload["chat_template_kwargs"] == {"enable_thinking": False}
    assert payload["temperature"] == 0.0
