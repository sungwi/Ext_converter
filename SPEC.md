# Extension Converter — Project Spec

## Overview

A private-environment file extension converter supporting image-to-image and image-to-PDF conversions. Accessible via CLI and LINE app, with more interfaces potentially added later.

---

## Supported Conversions

- **Image → Image**: jpg, jpeg, png, gif, bmp, tiff, tif, webp, ico, ppm, heic, and other Pillow-supported formats
- **Image → PDF**: one or multiple images bundled into a single PDF
- **PDF → Image**: each PDF page exported as an image file

Out of scope (for now): document-to-document (e.g. docx → pdf), video, SVG.

---

## Interfaces

| Interface | Description |
|---|---|
| CLI | Local command-line tool. `convert <input> <output_format> [--output path]` |
| LINE bot | User sends a file, bot asks for target format, bot replies with converted file |

More interfaces (e.g. Telegram, web API) may be added later.

---

## Tech Stack

| Concern | Choice | Notes |
|---|---|---|
| Language | Python | Best ecosystem for image/PDF tooling |
| Image ↔ Image | Pillow | Handles ~20 formats natively |
| Image → PDF | img2pdf | Lossless, fast |
| PDF → Image | pdf2image | Wraps poppler |
| CLI framework | click | |
| LINE bot server | Flask | Simple, Vercel-compatible |
| Dev tunnel | ngrok | For LINE webhook testing locally |
| Prod hosting | Vercel | Python serverless functions |

### Vercel Constraints
- No persistent filesystem; use `/tmp` for intermediate files (up to 512MB)
- Function timeout: 10s (Hobby) / 60s (Pro) — large PDFs may be tight
- All routes handled by `api/index.py` which mounts the Flask app

---

## Architecture

**Monorepo.** One Python project with a shared core and separate interface modules.

```
extention_converter/
├── core/
│   ├── __init__.py
│   ├── converter.py      # Pillow / img2pdf / pdf2image logic
│   └── formats.py        # Format registry & validation
├── interfaces/
│   ├── __init__.py
│   ├── cli.py            # click CLI
│   └── line_bot.py       # LINE webhook handler (Flask blueprints)
├── api/
│   └── index.py          # Vercel entrypoint (mounts Flask app)
├── main.py               # Local dev runner
├── vercel.json           # Vercel routing config
├── .env.example          # LINE credentials template
└── requirements.txt
```

### Key Design Principles
- `core/converter.py` is **interface-agnostic** — CLI and LINE bot both call the same functions
- `core/formats.py` defines allowed input/output pairs, making it easy to add formats later
- New interfaces only need to call into `core/`; no conversion logic lives in interface code

---

## User Flows

### CLI
```
convert input.jpg png
convert input.jpg --output ./out/result.png
convert document.pdf png --output ./pages/
```

### LINE bot
1. User sends an image or PDF file
2. Bot replies with a list of available target formats
3. User selects a format
4. Bot replies with the converted file

---

## Environment Variables

| Variable | Description |
|---|---|
| `LINE_CHANNEL_SECRET` | LINE Messaging API channel secret |
| `LINE_CHANNEL_ACCESS_TOKEN` | LINE Messaging API access token |
| `PORT` | Server port (default: 5000) |
| `TEMP_DIR` | Temp directory for file processing (default: /tmp/extention_converter) |
| `MAX_FILE_SIZE` | Max upload size in bytes (default: 20MB) |
