# Extension Converter — Implementation Plan

## Phase 0: Project Bootstrap

- Create virtualenv: `python -m venv .venv && source .venv/bin/activate`
- Install dependencies: `pip install -r requirements.txt`
- Set up directory skeleton:
  ```
  extention_converter/
  ├── core/
  │   ├── __init__.py
  │   ├── formats.py
  │   └── converter.py
  ├── interfaces/
  │   ├── __init__.py
  │   ├── cli.py
  │   └── line_bot.py
  ├── api/
  │   └── index.py
  ├── main.py
  ├── requirements.txt
  ├── vercel.json
  └── .env.example
  ```
- Create `.env.example` with all required env vars:
  ```
  LINE_CHANNEL_ACCESS_TOKEN=
  LINE_CHANNEL_SECRET=
  FLASK_SECRET_KEY=
  ```
- Initialize git repo: `git init`

---

## Phase 1: core/formats.py

- Define `IMAGE_FORMATS = ["jpeg", "png", "webp", "gif", "bmp", "tiff"]`
- Define `PDF_FORMAT = "pdf"`
- Define `SUPPORTED_FORMATS` dict mapping each input format to valid output formats:
  - Each image format → all other image formats + pdf
  - `pdf` → all image formats
- Implement `get_output_formats(input_ext: str) -> list[str]`
  - Normalizes input_ext (lowercase, strip dot)
  - Returns list from `SUPPORTED_FORMATS`, raises `ValueError` if unsupported input
- Implement `validate_conversion(input_ext: str, output_ext: str) -> None`
  - Raises `ValueError` with descriptive message if the pair is not in `SUPPORTED_FORMATS`

---

## Phase 2: core/converter.py

- `convert_image_to_image(src_path: str, output_format: str, dest_path: str) -> str`
  - Opens image with Pillow
  - Converts RGBA or P mode → RGB when output is jpeg
  - Saves to dest_path in the target format
  - Returns dest_path

- `convert_image_to_pdf(src_paths: list[str], dest_path: str) -> str`
  - Accepts one or more image paths
  - Uses `img2pdf.convert()` to produce a single PDF
  - Writes bytes to dest_path
  - Returns dest_path

- `convert_pdf_to_image(src_path: str, output_format: str, dest_dir: str) -> list[str]`
  - Uses `pdf2image.convert_from_path()`
  - Saves each page as `page_001.ext`, `page_002.ext`, …
  - Returns list of output file paths

- `convert(src_path: str, output_format: str, dest_path: str = None) -> str | list[str]`
  - Top-level dispatcher
  - Calls `validate_conversion()` before dispatching
  - Auto-generates dest_path from src stem + output_format if None
  - Routes to the three functions above based on input/output format
  - Returns path or list of paths

---

## Phase 3: interfaces/cli.py

- Define click group `cli`
- Command `convert`:
  - Arguments: `input_file` (path), `output_format` (string)
  - Option: `--output` / `-o` (optional destination path)
  - Validates input file exists; exits with error if not
  - Calls `validate_conversion()` before calling `core.converter.convert()`
  - Prints result path(s) on success
  - Prints clear error messages on failure (no tracebacks to user)
- Register entry point in `setup.cfg` or `pyproject.toml`:
  ```
  [options.entry_points]
  console_scripts =
      extconv = interfaces.cli:cli
  ```

---

## Phase 4: interfaces/line_bot.py

- Flask Blueprint `line_bot_bp` mounted at `/webhook`

- `POST /webhook`:
  - Verifies LINE signature using `linebot.WebhookHandler`
  - Parses events; ignores non-message events

- Handles `MessageEvent` with `ImageMessage` or `FileMessage` (PDF):
  - Downloads file to `/tmp/<message_id>.<ext>` via `download_line_file()`
  - Stores pending job metadata: `{user_id: {"tmp_path": ..., "input_ext": ...}}` (in-memory dict or `/tmp/<user_id>.json`)
  - Replies using `reply_with_format_options(reply_token, input_ext)`

- Handles `MessageEvent` with `TextMessage` (format selection):
  - Looks up pending job by `event.source.user_id`
  - If no pending job, replies with usage instructions
  - Validates selected format via `validate_conversion()`
  - Calls `core.converter.convert()`
  - Calls `send_converted_file(reply_token, file_path)`
  - Clears the pending job entry

- Helper `download_line_file(message_id: str) -> str`:
  - Calls LINE Content API
  - Writes response bytes to `/tmp/<message_id>`
  - Returns the tmp path

- Helper `reply_with_format_options(reply_token: str, input_ext: str) -> None`:
  - Gets valid output formats via `get_output_formats(input_ext)`
  - Builds LINE quick-reply button items (one per format)
  - Sends reply message with quick-reply

- Helper `send_converted_file(reply_token: str, file_path: str) -> None`:
  - For images: sends `ImageSendMessage` with the file URL or uploads to LINE
  - For PDF: sends `FileSendMessage`

---

## Phase 5: api/index.py + vercel.json

- `api/index.py`:
  ```python
  from flask import Flask
  from interfaces.line_bot import line_bot_bp

  app = Flask(__name__)
  app.register_blueprint(line_bot_bp)

  if __name__ == "__main__":
      app.run()
  ```

- `vercel.json`:
  ```json
  {
    "builds": [{"src": "api/index.py", "use": "@vercel/python"}],
    "routes": [{"src": "/(.*)", "dest": "api/index.py"}]
  }
  ```

---

## Phase 6: main.py

- Loads `.env` via `python-dotenv`
- Imports and runs the Flask app from `api/index.py` for local development
- Provides a CLI entry point alias that delegates to `interfaces/cli.py`

```python
from dotenv import load_dotenv
load_dotenv()

from api.index import app

if __name__ == "__main__":
    app.run(debug=True, port=5000)
```

---

## Phase 7: Testing

- **CLI smoke tests** (run locally after Phase 3):
  - `extconv image.png jpeg`
  - `extconv image.png pdf`
  - `extconv doc.pdf png`
  - Verify output files are created and openable

- **LINE bot end-to-end test** (after Phase 4–5):
  - Start local server: `python main.py`
  - Expose with ngrok: `ngrok http 5000`
  - Set ngrok URL as LINE webhook in LINE Developers Console
  - Send an image → verify format buttons appear
  - Select a format → verify converted file is returned
  - Send a PDF → verify image pages are returned

- **Vercel preview deploy test**:
  - `vercel --prod` (or push to connected git branch)
  - Update LINE webhook URL to Vercel deployment URL
  - Repeat end-to-end bot test against live deployment

---

## Files to Create (in order)

| Phase | Files |
|-------|-------|
| 0 | `.env.example`, directory `__init__.py` files |
| 1 | `core/formats.py` |
| 2 | `core/converter.py` |
| 3 | `interfaces/cli.py` |
| 4 | `interfaces/line_bot.py` |
| 5 | `api/index.py`, `vercel.json` |
| 6 | `main.py` |
| 7 | (no new files — testing only) |
