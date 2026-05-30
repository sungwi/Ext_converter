from pathlib import Path

import fitz  # PyMuPDF
import img2pdf
from PIL import Image

from core.formats import PDF_FORMAT, _normalize, validate_conversion


def convert_image_to_image(src_path: str, output_format: str, dest_path: str) -> str:
    img = Image.open(src_path)
    if output_format.lower() == "jpeg" and img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.save(dest_path, format=output_format.upper())
    return dest_path


def convert_image_to_pdf(src_paths: list[str], dest_path: str) -> str:
    with open(dest_path, "wb") as f:
        f.write(img2pdf.convert(src_paths))
    return dest_path


def convert_pdf_to_image(src_path: str, output_format: str, dest_dir: str) -> list[str]:
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    output_paths = []
    doc = fitz.open(src_path)
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=150)
        out = dest / f"page_{i:03d}.{output_format.lower()}"
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        img.save(str(out), format=output_format.upper())
        output_paths.append(str(out))
    doc.close()
    return output_paths


def convert(
    src_path: str, output_format: str, dest_path: str = None
) -> str | list[str]:
    src = Path(src_path)
    input_ext = _normalize(src.suffix)
    output_format = _normalize(output_format)

    if input_ext != output_format:
        validate_conversion(input_ext, output_format)

    if dest_path is None:
        dest_path = str(src.with_suffix(f".{output_format}"))

    if output_format == PDF_FORMAT:
        return convert_image_to_pdf([src_path], dest_path)

    if input_ext.lower() == PDF_FORMAT:
        dest_dir = dest_path if Path(dest_path).suffix == "" else str(src.stem + "_pages")
        return convert_pdf_to_image(src_path, output_format, dest_dir)

    return convert_image_to_image(src_path, output_format, dest_path)
