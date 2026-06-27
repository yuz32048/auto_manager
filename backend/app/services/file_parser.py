from pathlib import Path

from docx import Document
from pypdf import PdfReader


def parse_file_text(path: Path, content_type: str) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf" or content_type == "application/pdf":
        return parse_pdf(path)
    if suffix in {".docx", ".doc"}:
        return parse_docx(path)
    if suffix in {".xlsx", ".xlsm"}:
        return parse_xlsx(path)
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix in {".csv", ".json", ".log"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    return ""


def parse_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    chunks: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            chunks.append(text.strip())
    return "\n\n".join(chunks)


def parse_docx(path: Path) -> str:
    document = Document(str(path))
    return "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text.strip())


def parse_xlsx(path: Path) -> str:
    from openpyxl import load_workbook

    workbook = load_workbook(filename=str(path), read_only=True, data_only=True)
    sheet = workbook.worksheets[0]
    lines: list[str] = []
    for index, row in enumerate(sheet.iter_rows(values_only=True)):
        if index >= 100:
            break
        values = ["" if cell is None else str(cell) for cell in row]
        if any(value.strip() for value in values):
            lines.append("\t".join(values))
    return "\n".join(lines)
