import base64

from app.services.gmail_sync import parse_gmail_message


def _gmail_data(value: str) -> str:
    return base64.urlsafe_b64encode(value.encode("utf-8")).rstrip(b"=").decode("ascii")


def test_parse_gmail_message_extracts_plain_text_body() -> None:
    parsed = parse_gmail_message(
        {
            "id": "message-1",
            "threadId": "thread-1",
            "labelIds": ["INBOX", "UNREAD"],
            "internalDate": "1735689600000",
            "snippet": "Hello support",
            "payload": {
                "headers": [
                    {"name": "Subject", "value": "Need help"},
                    {"name": "From", "value": "Customer Name <customer@example.com>"},
                ],
                "mimeType": "multipart/alternative",
                "parts": [
                    {
                        "mimeType": "text/plain",
                        "body": {"data": _gmail_data("Hello support team")},
                    }
                ],
            },
        }
    )

    assert parsed.gmail_message_id == "message-1"
    assert parsed.gmail_thread_id == "thread-1"
    assert parsed.sender_name == "Customer Name"
    assert parsed.sender_email == "customer@example.com"
    assert parsed.subject == "Need help"
    assert parsed.body_text == "Hello support team"
    assert not parsed.is_read


def test_parse_gmail_message_falls_back_to_html_text() -> None:
    parsed = parse_gmail_message(
        {
            "id": "message-2",
            "threadId": "thread-2",
            "labelIds": ["INBOX"],
            "internalDate": "1735689600000",
            "payload": {
                "headers": [{"name": "From", "value": "customer@example.com"}],
                "mimeType": "text/html",
                "body": {"data": _gmail_data("<p>Hello <strong>support</strong></p>")},
            },
        }
    )

    assert parsed.subject == "(No subject)"
    assert parsed.body_html == "<p>Hello <strong>support</strong></p>"
    assert parsed.body_text == "Hello support"
    assert parsed.is_read
