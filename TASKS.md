# Task Tree — Extension Converter

## Dependency Graph

```
#1  Phase 0: Project Bootstrap
└── #2  Phase 1: core/formats.py
    └── #3  Phase 2: core/converter.py
        ├── #4  Phase 3: interfaces/cli.py ─────────── #8  Phase 7a: CLI smoke tests
        │                                                    (parallel with #5, #6, #7)
        └── #5  Phase 4: interfaces/line_bot.py
            └── #6  Phase 5: api/index.py + vercel.json
                └── #7  Phase 6: main.py
                    └── #9  Phase 7b: LINE bot e2e test
                        └── #10 Phase 7c: Vercel deploy test
```

---

## Parallel Execution Waves

| Wave | Trigger | Parallel Tasks |
|------|---------|----------------|
| 1 | #3 (converter.py) completes | **#4** cli.py ∥ **#5** line_bot.py |
| 2 | #4 (cli.py) completes | **#8** CLI smoke tests ∥ **#6** api/index.py (→ #7) |

---

## Task Details

### #1 — Phase 0: Project Bootstrap
**Blocks:** #2

- Create virtualenv and install dependencies from `requirements.txt`
- Set up directory skeleton: `core/`, `interfaces/`, `api/` with `__init__.py` files
- Create `.env.example` (LINE_CHANNEL_ACCESS_TOKEN, LINE_CHANNEL_SECRET, FLASK_SECRET_KEY)
- Initialize git repo; create branch `feature/bootstrap`

---

### #2 — Phase 1: core/formats.py
**Blocked by:** #1 | **Blocks:** #3

- `IMAGE_FORMATS`, `PDF_FORMAT`, `SUPPORTED_FORMATS` constants
- `get_output_formats(input_ext)` — returns valid targets; raises ValueError if unknown input
- `validate_conversion(input_ext, output_ext)` — raises ValueError if pair unsupported
- Branch: `feature/core-formats`

---

### #3 — Phase 2: core/converter.py
**Blocked by:** #2 | **Blocks:** #4, #5

- `convert_image_to_image()` — Pillow; RGBA/P → RGB for jpeg
- `convert_image_to_pdf()` — img2pdf; accepts list of image paths
- `convert_pdf_to_image()` — pdf2image; saves page_001.ext, page_002.ext, …
- `convert()` — top-level dispatcher; auto-generates dest_path if None
- Branch: `feature/core-converter`

---

### #4 — Phase 3: interfaces/cli.py ⟐ PARALLEL with #5
**Blocked by:** #3 | **Blocks:** #8

- click group `cli`; command `convert` (args: input_file, output_format; option: --output / -o)
- Validates file exists; calls validate_conversion() then core.converter.convert()
- Prints result paths on success; clean error messages on failure
- Entry point: `extconv = interfaces.cli:cli`
- Branch: `feature/cli-interface`

---

### #5 — Phase 4: interfaces/line_bot.py ⟐ PARALLEL with #4
**Blocked by:** #3 | **Blocks:** #6

- Flask Blueprint `line_bot_bp` at `/webhook`
- Handles ImageMessage/FileMessage: download to /tmp, store pending job, reply with quick-reply format buttons
- Handles TextMessage (format selection): look up pending job, convert, send result, clear job
- Helpers: `download_line_file()`, `reply_with_format_options()`, `send_converted_file()`
- Branch: `feature/line-bot`

---

### #6 — Phase 5: api/index.py + vercel.json
**Blocked by:** #5 | **Blocks:** #7

- `api/index.py`: Flask app with `line_bot_bp` registered; expose as `app` for Vercel
- `vercel.json`: build `api/index.py` with `@vercel/python`; route all traffic to it
- Branch: `feature/vercel-deploy`

---

### #7 — Phase 6: main.py
**Blocked by:** #6 | **Blocks:** #9

- Load `.env` via python-dotenv
- Import and run Flask app (`app.run(debug=True, port=5000)`) for local dev
- Branch: `feature/vercel-deploy`

---

### #8 — Phase 7a: CLI smoke tests ⟐ PARALLEL with #6, #7
**Blocked by:** #4

- `extconv image.png jpeg`
- `extconv image.png pdf`
- `extconv doc.pdf png`
- Verify output files are created and openable; fix any bugs

---

### #9 — Phase 7b: LINE bot end-to-end test
**Blocked by:** #7 | **Blocks:** #10

- `python main.py` + `ngrok http 5000`
- Set ngrok URL as LINE webhook
- Send image → verify format buttons; select format → verify converted file returned
- Send PDF → verify image pages returned

---

### #10 — Phase 7c: Vercel deploy test
**Blocked by:** #9

- `vercel --prod`; update LINE webhook URL to Vercel deployment URL
- Repeat full LINE bot e2e test against live deployment
