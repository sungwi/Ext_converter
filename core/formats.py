IMAGE_FORMATS = ["jpeg", "png", "webp", "gif", "bmp", "tiff", "heic"]
PDF_FORMAT = "pdf"

SUPPORTED_FORMATS: dict[str, list[str]] = {
    fmt: [other for other in IMAGE_FORMATS if other != fmt] + [PDF_FORMAT]
    for fmt in IMAGE_FORMATS
}
SUPPORTED_FORMATS[PDF_FORMAT] = IMAGE_FORMATS


def _normalize(ext: str) -> str:
    ext = ext.lower().lstrip(".")
    return "jpeg" if ext == "jpg" else ext


def get_output_formats(input_ext: str) -> list[str]:
    ext = _normalize(input_ext)
    if ext not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported input format: '{ext}'")
    return SUPPORTED_FORMATS[ext]


def validate_conversion(input_ext: str, output_ext: str) -> None:
    input_ext = _normalize(input_ext)
    output_ext = _normalize(output_ext)
    valid = get_output_formats(input_ext)
    if output_ext not in valid:
        raise ValueError(
            f"Cannot convert '{input_ext}' to '{output_ext}'. "
            f"Valid targets: {', '.join(valid)}"
        )
