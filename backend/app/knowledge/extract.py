"""Bounded local extractors. The API invokes this module in a disposable process."""
import csv
import io
import json
import re
import stat
import sys
from contextlib import ExitStack, closing
from hashlib import sha256
from time import monotonic
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile, is_zipfile

FORMATS = {"pdf", "docx", "txt", "md", "csv", "xlsx"}
MAX_FILE = 25 * 1024**2
MAX_TEXT = 350_000
MAX_ROWS = 5000
MAX_CELLS = 60_000
MAX_PAGE = 300
MAX_ENTRY = 12 * 1024**2
OCR_PAGE_LIMIT = 5
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
P = "{http://schemas.openxmlformats.org/package/2006/relationships}"


class DocumentError(ValueError):
    pass


def display_name(filename):
    name = re.sub(r"[\x00-\x1f\x7f\x80-\x9f\u202a-\u202e\u2066-\u2069]", "", filename)
    name = name.replace("\\", "/").rsplit("/", 1)[-1].strip(" .")
    reserved = re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name.split(".", 1)[0], re.I)
    if not name or len(name) > 160 or name.startswith("~$") or reserved or re.search(r'[<>:"|?*]', name):
        raise DocumentError("Choose a valid filename up to 160 characters.")
    suffix = Path(name).suffix.lower()[1:]
    if suffix == "markdown":
        suffix = "md"
    if suffix not in FORMATS:
        raise DocumentError("Supported formats are PDF, DOCX, TXT, MD, CSV and XLSX.")
    return name, suffix


def sniff(path, kind):
    with path.open("rb") as stream:
        header = stream.read(1024)
    if kind == "pdf" and not re.match(rb"%PDF-\d\.\d", header):
        raise DocumentError("The file is not a PDF.")
    if kind in {"docx", "xlsx"} and (not header.startswith(b"PK\x03\x04") or not is_zipfile(path)):
        raise DocumentError("The file is not a supported Office container.")
    if kind in {"txt", "md", "csv"} and (b"\0" in header or header.startswith((b"PK\x03\x04", b"%PDF", b"MZ", b"\x7fELF"))):
        raise DocumentError("The file is not supported UTF-8 text.")


def protect_zip(archive):
    total = 0
    names = set()
    entries = archive.infolist()
    if len(entries) > 1200:
        raise DocumentError("Office container has too many parts.")
    for info in entries:
        name = info.filename
        path = PurePosixPath(name)
        lower = name.lower()
        total += info.file_size
        if name in names or path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
            raise DocumentError("Office container has unsafe entry names.")
        if stat.S_ISLNK(info.external_attr >> 16) or info.flag_bits & 1:
            raise DocumentError("Linked or encrypted Office parts are unsupported.")
        if info.file_size > MAX_ENTRY or total > 50 * 1024**2 or (info.file_size > 1024**2 and info.file_size > max(1, info.compress_size) * 200):
            raise DocumentError("Office container exceeds safe decompression limits.")
        if any(piece in lower for piece in ("vbaproject", "/embeddings/", "/activex/", "/externallinks/")):
            raise DocumentError("Macros, embedded objects and external workbook links are unsupported.")
        names.add(name)
    types = xml(archive, "[Content_Types].xml")
    if any("macroenabled" in node.get("ContentType", "").lower() for node in types):
        raise DocumentError("Macro-enabled Office files are unsupported.")


def xml(archive, name):
    raw = archive.read(name).decode("utf-8-sig")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", raw, re.I):
        raise DocumentError("Unsafe XML declarations are unsupported.")
    return ET.fromstring(raw)


def contents(node, tag):
    return "".join(child.text or "" for child in node.iter(tag))


def word(archive):
    doc = xml(archive, "word/document.xml")
    body = doc.find(W + "body")
    if body is None:
        raise DocumentError("No Word document body was found.")
    heading = ""
    for number, part in enumerate(body, 1):
        if part.tag == W + "p":
            text = contents(part, W + "t")
            style = part.find(W + "pPr/" + W + "pStyle")
            if style is not None and style.get(W + "val", "").lower().startswith(("heading", "title")):
                heading = text[:180]
            yield {"paragraph": number, "heading": heading}, text
        if part.tag == W + "tbl":
            for index, row in enumerate(part.findall(W + "tr"), 1):
                yield {"table": number, "row": index, "heading": heading}, " | ".join(
                    contents(cell, W + "t") for cell in row.findall(W + "tc")
                )


def excel(archive, warnings):
    workbook = xml(archive, "xl/workbook.xml")
    relations = xml(archive, "xl/_rels/workbook.xml.rels")
    targets = {node.get("Id"): node.get("Target", "") for node in relations.findall(P + "Relationship")
               if node.get("TargetMode") != "External"}
    shared = []
    if "xl/sharedStrings.xml" in archive.namelist():
        shared = [contents(node, S + "t") for node in xml(archive, "xl/sharedStrings.xml").findall(S + "si")]
    total_rows = total_cells = 0
    for sheet in workbook.findall(".//" + S + "sheet"):
        target = targets.get(sheet.get(R + "id"), "")
        path = target.lstrip("/") if target.startswith("/") else "xl/" + target
        if not re.fullmatch(r"xl/worksheets/[\w.-]+\.xml", path):
            warnings.add("Skipped an unsupported worksheet reference.")
            continue
        headers = None
        for position, row in enumerate(xml(archive, path).findall(".//" + S + "row"), 1):
            total_rows += 1
            values = {}
            for cell in row.findall(S + "c"):
                total_cells += 1
                if total_cells > MAX_CELLS or total_rows > MAX_ROWS:
                    warnings.add("Spreadsheet row or cell limit reached.")
                    return
                key = re.sub(r"\d", "", cell.get("r", ""))
                value = cell.findtext(S + "v", "")
                typ = cell.get("t")
                if typ == "s":
                    if not value.isdigit() or int(value) >= len(shared):
                        raise DocumentError("Invalid spreadsheet string reference.")
                    value = shared[int(value)]
                if typ == "inlineStr":
                    value = contents(cell, S + "t")
                if cell.find(S + "f") is not None:
                    warnings.add("Formulas were not executed; only stored results were read.")
                    if not value:
                        continue
                if value:
                    values[key] = value
            if not values:
                continue
            if headers is None:
                headers = values
                text = " | ".join(values.values())
            else:
                text = " | ".join(f"{headers.get(key, key)}: {value}" for key, value in values.items())
            yield {"sheet": sheet.get("name", ""), "row": int(row.get("r", position))}, text


def scanned_pixels(pdf, index):
    from PIL import ImageOps

    with closing(pdf[index-1]) as page:
        width,height = page.get_size()
        scale = min(2.5, 2700 / max(width,height), (6_000_000/(width*height))**.5)
        with closing(page.render(scale=scale)) as bitmap:
            pixels = bitmap.to_pil()
            low,high = ImageOps.grayscale(pixels).getextrema()
            if high-low <= 4:
                return b''
            image = io.BytesIO()
            pixels.save(image,format='PNG')
            return image.getvalue()


def pdf_blocks(path,warnings,metadata):
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
    from ..ocr import OcrError,readiness,recognize

    reader = PdfReader(path,strict=True)
    if reader.is_encrypted:
        raise DocumentError("Password-protected PDFs are unsupported.")
    metadata['page_count'] = len(reader.pages)
    outcomes = metadata['page_report'] = []
    ocr = readiness()
    language = 'eng+hin' if set(ocr.languages)=={'eng','hin'} else next(iter(ocr.languages),None)
    attempted = 0
    seen = {}
    deadline = monotonic()+24
    pdf = None
    with ExitStack() as stack:
        for index,page in enumerate(reader.pages,1):
            if index>MAX_PAGE:
                warnings.add("PDF page limit reached.")
                break
            entry = {'page':index,'status':'failed'}
            outcomes.append(entry)
            try:
                text = (page.extract_text() or '').strip()
                if text:
                    entry['status']='embedded'
                    yield {'page':index},text
                    continue
                if not ocr.pdf or not language:
                    entry['status']='unavailable'
                elif attempted>=OCR_PAGE_LIMIT or monotonic()>=deadline-2:
                    entry['status']='budget'
                else:
                    if pdf is None:
                        from pypdfium2 import PdfDocument
                        pdf=stack.enter_context(PdfDocument(path))
                    attempt_start=monotonic()
                    pixels=scanned_pixels(pdf,index)
                    entry['render_ms']=round((monotonic()-attempt_start)*1000)
                    if not pixels:
                        entry['status']='blank'
                        continue
                    key=sha256(pixels).hexdigest()
                    if key in seen:
                        entry.update(status='duplicate',duplicate_of=seen[key])
                        continue
                    attempted+=1
                    frame=recognize(pixels,language,page=True,maximum=min(8,deadline-monotonic()),profile='low-contrast')
                    rotation=0
                    if not any(region.confidence>=65 for region in frame.regions):
                        best = max((item.confidence for item in frame.regions),default=0)
                        for angle in (90,270):
                            if monotonic()>=deadline-2 or attempted>=OCR_PAGE_LIMIT:
                                break
                            attempted+=1
                            try:
                                rotated=recognize(pixels,language,page=True,maximum=min(3,deadline-monotonic()),rotation=angle,profile='low-contrast')
                            except OcrError as exc:
                                entry['rotation_warning'] = exc.category
                                warnings.add(f'Page {index} rotation check stopped ({exc.category}).')
                                if not frame.regions:
                                    raise
                                break
                            score = max((item.confidence for item in rotated.regions),default=0)
                            if score>=65 and score>best+8:
                                frame,rotation=rotated,angle
                                break
                    entry.update(status='ocr' if frame.regions else 'no_text',ocr_ms=frame.elapsed_ms,rotation=rotation)
                    if frame.regions:
                        seen[key]=index
                    for item in frame.regions:
                        yield {'page':index,'method':'tesseract','language':language,'confidence':item.confidence,
                               'box':f'{item.x},{item.y},{item.width},{item.height}',
                               'raster':f'{frame.width}×{frame.height}', 'rotation':rotation,'profile':'low-contrast'},item.text
            except OcrError as exc:
                entry.update(status=exc.category, error=str(exc))
            except (PdfReadError,ValueError,RuntimeError,OSError,ZeroDivisionError):
                entry['status']='failed'
            if entry['status'] in ('budget','failed','unavailable','no_text','busy','timeout','cancelled'):
                warnings.add(f"Page {index} could not be indexed ({entry['status']}).")


def blocks(path, kind, warnings, metadata):
    if kind in {"docx", "xlsx"}:
        with ZipFile(path) as archive:
            protect_zip(archive)
            yield from word(archive) if kind == "docx" else excel(archive, warnings)
    elif kind == "pdf":
        yield from pdf_blocks(path,warnings,metadata)
    else:
        if path.stat().st_size > 5 * 1024**2:
            raise DocumentError("Text and CSV parsing is limited to 5 MiB.")
        text = path.read_text(encoding="utf-8-sig")
        if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
            raise DocumentError("The file contains binary control characters.")
        if kind == "csv":
            csv.field_size_limit(32_000)
            reader = csv.reader(io.StringIO(text), strict=True)
            headers = next(reader, [])
            count = len(headers)
            for row_number, row in enumerate(reader, 2):
                count += len(row)
                if row_number > MAX_ROWS or count > MAX_CELLS:
                    warnings.add("CSV row or cell limit reached.")
                    break
                yield {"row": row_number}, " | ".join(f"{headers[index] if index < len(headers) else 'Column ' + str(index + 1)}: {cell}"
                                                     for index, cell in enumerate(row) if cell)
        else:
            heading = ""
            lines = []
            start = 1
            for index, line in enumerate(text.splitlines() + [""], 1):
                is_heading = kind == "md" and bool(re.match(r"^#{1,6}\s", line))
                if not line.strip() or is_heading:
                    if lines:
                        yield {"line": start, "end_line": index - 1, "heading": heading}, "\n".join(lines)
                        lines = []
                    if is_heading:
                        heading = line.lstrip("# ").strip()[:180]
                        yield {"line": index, "heading": heading}, line.strip()
                else:
                    if not lines:
                        start = index
                    lines.append(line)


def extract(path, kind):
    warnings = set()
    metadata = {}
    found = []
    used = 0
    sniff(path, kind)
    for location, text in blocks(path, kind, warnings, metadata):
        text = text.replace("\x00", "").strip()
        if not text:
            continue
        if used + len(text) > MAX_TEXT or len(found) >= 5000:
            warnings.add("The extracted-text limit was reached; only the accepted prefix is indexed.")
            if not found:
                found.append((location, text[:MAX_TEXT]))
            break
        used += len(text)
        found.append((location, text))
    if not found and kind!='pdf':
        raise DocumentError("No usable text was extracted.")
    return {"blocks": found, "warnings": sorted(warnings)[:30], **metadata}


def main():
    try:
        result = extract(Path(sys.argv[1]), sys.argv[2])
    except DocumentError as error:
        result = {"error": str(error)}
    except Exception:
        result = {"error": "The file is corrupt, unsupported or could not be parsed safely."}
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
