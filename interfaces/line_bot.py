import json
import os
import uuid
from pathlib import Path

from flask import Blueprint, abort, request, send_file
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import (
    ApiClient,
    Configuration,
    MessagingApi,
    MessagingApiBlob,
    MessageAction,
    QuickReply,
    QuickReplyItem,
    ReplyMessageRequest,
    TextMessage,
)
from linebot.v3.webhooks import (
    FileMessageContent,
    ImageMessageContent,
    MessageEvent,
    TextMessageContent,
)

from core.converter import convert
from core.formats import IMAGE_FORMATS, PDF_FORMAT, get_output_formats

CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN", "")
CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET", "")
BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:8080")
TEMP_DIR = Path(os.environ.get("TEMP_DIR", "/tmp/extention_converter"))

line_bot_bp = Blueprint("line_bot_bp", __name__)

_configuration = Configuration(access_token=CHANNEL_ACCESS_TOKEN)
_handler = WebhookHandler(CHANNEL_SECRET)

_READY_FILES_PATH = "/tmp/linebot_ready_files.json"

def _load_ready_files() -> dict:
    try:
        with open(_READY_FILES_PATH) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def _save_ready_file(token: str, path: str) -> None:
    data = _load_ready_files()
    data[token] = path
    with open(_READY_FILES_PATH, "w") as f:
        json.dump(data, f)

def _job_path(user_id: str) -> str:
    return f"/tmp/linebot_job_{user_id}.json"

def _save_job(user_id: str, job: dict) -> None:
    with open(_job_path(user_id), "w") as f:
        json.dump(job, f)

def _load_job(user_id: str) -> dict | None:
    try:
        with open(_job_path(user_id)) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None

def _clear_job(user_id: str) -> None:
    try:
        os.remove(_job_path(user_id))
    except FileNotFoundError:
        pass


@line_bot_bp.route("/webhook", methods=["POST"])
def webhook():
    signature = request.headers.get("X-Line-Signature", "")
    body = request.get_data(as_text=True)
    try:
        _handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return "OK"


@line_bot_bp.route("/download/<token>")
def download_file(token: str):
    path = _load_ready_files().get(token)
    if path is None or not Path(path).exists():
        abort(404)
    return send_file(path)


def download_line_file(message_id: str, ext: str) -> str:
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    dest = str(TEMP_DIR / f"{uuid.uuid4()}.{ext}")
    with ApiClient(_configuration) as client:
        blob_api = MessagingApiBlob(client)
        content: bytes = blob_api.get_message_content(message_id)
    with open(dest, "wb") as f:
        f.write(content)
    return dest


def reply_with_format_options(reply_token: str, input_ext: str = None, formats: list = None) -> None:
    if formats is None:
        formats = get_output_formats(input_ext)
    quick_reply = QuickReply(
        items=[
            QuickReplyItem(action=MessageAction(label=fmt.upper(), text=fmt))
            for fmt in formats[:13]  # LINE quick reply max 13 items
        ]
    )
    msg = TextMessage(
        text="Select output format:",
        quick_reply=quick_reply,
    )
    with ApiClient(_configuration) as client:
        api = MessagingApi(client)
        api.reply_message(ReplyMessageRequest(reply_token=reply_token, messages=[msg]))



def send_converted_file(
    reply_token: str, result: str | list[str], output_format: str
) -> None:
    paths = result if isinstance(result, list) else [result]
    messages = []

    for path in paths[:5]:  # LINE max 5 messages per reply
        fmt = Path(path).suffix.lstrip(".").lower()
        token = uuid.uuid4().hex
        _save_ready_file(token, path)
        url = f"{BASE_URL}/download/{token}"
        messages.append(TextMessage(text=f"{fmt.upper()} file ready:\n{url}"))

    with ApiClient(_configuration) as client:
        api = MessagingApi(client)
        api.reply_message(
            ReplyMessageRequest(reply_token=reply_token, messages=messages)
        )


@_handler.add(MessageEvent, message=ImageMessageContent)
def _handle_image(event: MessageEvent) -> None:
    # LINE always delivers ImageMessageContent as JPEG regardless of original format.
    # Offer all formats (including jpeg itself) since original format is unknown.
    src_path = download_line_file(event.message.id, "jpg")
    _save_job(event.source.user_id, {"src_path": src_path, "input_ext": "jpeg"})
    reply_with_format_options(event.reply_token, formats=IMAGE_FORMATS + [PDF_FORMAT])


@_handler.add(MessageEvent, message=FileMessageContent)
def _handle_file(event: MessageEvent) -> None:
    ext = Path(event.message.file_name).suffix.lstrip(".").lower() or "pdf"
    src_path = download_line_file(event.message.id, ext)
    _save_job(event.source.user_id, {"src_path": src_path, "input_ext": ext})
    reply_with_format_options(event.reply_token, ext)


@_handler.add(MessageEvent, message=TextMessageContent)
def _handle_text(event: MessageEvent) -> None:
    user_id = event.source.user_id
    job = _load_job(user_id)
    if job is None:
        with ApiClient(_configuration) as client:
            MessagingApi(client).reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text="Please send an image or PDF file first.")],
            ))
        return

    output_format = event.message.text.strip().lower()
    try:
        result = convert(job["src_path"], output_format)
    except Exception as exc:
        with ApiClient(_configuration) as client:
            MessagingApi(client).reply_message(ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=f"Conversion failed: {exc}")],
            ))
        return

    _clear_job(user_id)
    send_converted_file(event.reply_token, result, output_format)
