import csv
from io import BytesIO, StringIO
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from pypdf import PdfReader

MAX_ROWS = 1000
MAX_COLUMNS = 60
MAX_TEXT = 400_000
TEXT_EXTENSIONS = {".txt", ".md", ".csv"}


class InvalidFile(ValueError):
    pass


def name_and_kind(filename, raw):
    name = PurePosixPath((filename or "").replace("\\", "/")).name
    kind = PurePosixPath(name).suffix.lower()
    if not name or len(name) > 200 or any(ord(char) < 32 for char in name):
        raise InvalidFile("Invalid filename")
    if not raw:
        raise InvalidFile("The file is empty")
    if kind == ".pdf" and raw.startswith(b"%PDF-"):
        return name, kind
    if kind == ".xlsx" and raw.startswith(b"PK\x03\x04"):
        return name, kind
    if kind in TEXT_EXTENSIONS:
        decode_text(raw)
        return name, kind
    raise InvalidFile("Unsupported file type or mismatched file signature")


def decode_text(raw):
    try:
        value = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise InvalidFile("Text files must be UTF-8") from error
    if any(ord(char) < 32 and char not in "\r\n\t" for char in value):
        raise InvalidFile("Text file contains binary data")
    return value


def xlsx_rows(raw):
    try:
        with ZipFile(BytesIO(raw)) as archive:
            entries = archive.infolist()
            if (len(entries) > 250 or sum(item.file_size for item in entries) > 24_000_000
                    or "xl/workbook.xml" not in archive.namelist()
                    or any(item.flag_bits & 1 for item in entries)):
                raise InvalidFile("Workbook violates format or expansion limits")
        workbook = load_workbook(BytesIO(raw), read_only=True, data_only=False, keep_links=False)
        try:
            sheet = workbook.worksheets[0]
            # Ignore untrusted worksheet dimensions. Bounds are checked on actual rows.
            sheet.reset_dimensions()
            for cells in sheet.iter_rows():
                if len(cells) > MAX_COLUMNS:
                    raise InvalidFile("Workbook contains too many columns")
                if any(cell.data_type == "f" for cell in cells):
                    raise InvalidFile("Replace spreadsheet formulas with values before upload")
                yield ["" if cell.value is None else str(cell.value) for cell in cells]
        finally:
            workbook.close()
    except InvalidFile:
        raise
    except (BadZipFile, ValueError, IndexError, KeyError, OSError) as error:
        raise InvalidFile("Unreadable XLSX workbook") from error
    except Exception as error:
        raise InvalidFile("Invalid workbook structure") from error


def spreadsheet(raw, kind):
    if kind not in (".xlsx", ".csv"):
        raise InvalidFile("Choose an XLSX or CSV file")
    reader = csv.reader(StringIO(decode_text(raw)), strict=True) if kind == ".csv" else xlsx_rows(raw)
    try:
        parsed = []
        for index, row in enumerate(reader):
            if index > MAX_ROWS:
                raise InvalidFile(f"Spreadsheet exceeds {MAX_ROWS} data rows")
            if len(row) > MAX_COLUMNS or any(len(value) > 4000 for value in row):
                raise InvalidFile("Spreadsheet exceeds column or cell limits")
            parsed.append([value.strip() for value in row])
    except csv.Error as error:
        raise InvalidFile("Malformed CSV file") from error
    if not parsed:
        raise InvalidFile("The spreadsheet is empty")
    return parsed


def sections(raw, kind):
    if kind == ".pdf":
        reader = PdfReader(BytesIO(raw), strict=True)
        if reader.is_encrypted or len(reader.pages) > 100:
            raise InvalidFile("PDF is encrypted or exceeds 100 pages")
        size = 0
        for number, page in enumerate(reader.pages, 1):
            text = (page.extract_text() or "").replace("\x00", "").strip()
            size += len(text)
            if size > MAX_TEXT:
                raise InvalidFile("Extracted document exceeds text limits")
            if text:
                yield f"Page {number}", text
        if not size:
            raise InvalidFile("No text found. Scanned PDFs require OCR before upload")
    elif kind in (".xlsx", ".csv"):
        rows = spreadsheet(raw, kind)
        text = "\n".join(" | ".join(row) for row in rows)
        if len(text) > MAX_TEXT:
            raise InvalidFile("Extracted spreadsheet exceeds text limits")
        for index in range(0, len(rows), 10):
            yield f"Rows {index + 1}–{min(index + 10, len(rows))}", "\n".join(
                " | ".join(row) for row in rows[index:index + 10]
            )
    else:
        text = decode_text(raw)
        if len(text) > MAX_TEXT:
            raise InvalidFile("Document exceeds text limits")
        yield "Text file", text


def chunk_document(raw, kind):
    output = []
    for source, text in sections(raw, kind):
        for offset in range(0, len(text), 1000):
            chunk = text[max(0, offset - 120):offset + 1000].strip()
            if chunk:
                output.append((source, chunk))
    if not output:
        raise InvalidFile("Document has no searchable text")
    return output
