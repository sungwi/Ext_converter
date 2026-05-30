# Extension Converter

A private-environment file format converter supporting image↔image and image↔PDF conversions. Usable via CLI or LINE bot, deployed to Vercel.

## Features

- Convert between JPEG, PNG, WebP, GIF, BMP, TIFF, HEIC, and PDF
- CLI for local use
- LINE bot for on-the-go conversions via chat
- Serverless deployment on Vercel

## Supported Conversions

| Input | Output |
|-------|--------|
| JPEG, PNG, WebP, GIF, BMP, TIFF, HEIC | Any other image format + PDF |
| PDF | JPEG, PNG, WebP, GIF, BMP, TIFF, HEIC |

## Project Structure

```
extention_converter/
├── core/
│   ├── formats.py       # Format validation and supported conversions
│   └── converter.py     # Conversion logic (Pillow, img2pdf, PyMuPDF)
├── interfaces/
│   ├── cli.py           # Click CLI
│   └── line_bot.py      # LINE bot Flask blueprint
├── api/
│   └── index.py         # Vercel serverless entry point
├── main.py              # Local dev runner
├── requirements.txt
├── pyproject.toml
└── vercel.json
```

## Setup

### 1. Clone and install dependencies

```bash
git clone git@github.com:sungwi/Ext_converter.git
cd Ext_converter
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Fill in `.env`:

```
LINE_CHANNEL_ACCESS_TOKEN=<your token>
LINE_CHANNEL_SECRET=<your secret>
APP_BASE_URL=<public URL of your server>
```

## CLI Usage

```bash
# Convert image to another format
extconv convert image.png jpeg

# Convert image to PDF
extconv convert image.png pdf

# Convert PDF to images (one file per page)
extconv convert document.pdf png

# Specify output path
extconv convert image.png webp -o output.webp
```

## LINE Bot

### Local development

```bash
python main.py                                  # starts Flask on :8080
cloudflared tunnel --url http://localhost:8080  # expose via public URL
```

Set the tunnel URL as your LINE webhook:
```
https://<tunnel-url>/webhook
```

### Vercel deployment

```bash
vercel --prod
```

Set environment variables on Vercel:
```bash
vercel env add LINE_CHANNEL_ACCESS_TOKEN production
vercel env add LINE_CHANNEL_SECRET production
vercel env add APP_BASE_URL production
```

Then set the webhook URL in LINE Developers Console:
```
https://<your-vercel-app>.vercel.app/webhook
```

### Bot usage

1. Send an image or PDF file to the bot
2. Tap the output format from the quick-reply buttons
3. Receive a download link for the converted file

## Tech Stack

| Component | Library |
|-----------|---------|
| Image conversion | Pillow |
| HEIC support | pillow-heif |
| Image → PDF | img2pdf |
| PDF → Image | PyMuPDF |
| CLI | Click |
| Web server | Flask |
| LINE integration | line-bot-sdk v3 |
| Deployment | Vercel |
