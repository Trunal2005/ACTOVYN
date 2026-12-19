"""Source-preserving text chunks and the optional pinned local embedding provider."""
import hashlib
import math
import re
import struct

import httpx

from ..inference import api_client, model_slot

EMBED_MODEL = "qwen3-embedding:0.6b"
EMBED_DIGEST = "ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d"
DIMENSIONS = 1024
CHUNK_SIZE = 1100
CHUNK_OVERLAP = 140
MAX_CHUNKS = 320
VECTOR_SCAN_LIMIT = 4000
TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
STOP = set("a an the of in on for is are was were do does to and or by with at as from what which how who when where why would should could can will did me tell please give this that it be has have had list according selected documents document source sources must".split())


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def signature(location):
    return (location.get("page"), location.get("heading"))



def adjacent_ocr_lines(previous, current):
    """Only join high-confidence, aligned lines in the same rendered page."""
    if any(previous.get(key) != current.get(key) for key in ('page', 'method', 'raster', 'rotation', 'language', 'profile')):
        return False
    if previous.get('method') != 'tesseract':
        return False
    if min(previous.get('confidence', 0), current.get('confidence', 0)) < 80:
        return False
    try:
        x, y, w, h = map(int, previous['box'].split(','))
        nx, ny, nw, nh = map(int, current['box'].split(','))
    except (KeyError, ValueError, AttributeError):
        return False
    gap = ny - (y + h)
    return 0 <= gap <= max(h, nh) * .75 and abs(nx - x) <= min(h, nh)


def merge_ocr_location(location, next_line):
    x, y, w, h = map(int, location['box'].split(','))
    nx, ny, nw, nh = map(int, next_line['box'].split(','))
    left, top = min(x, nx), min(y, ny)
    right, bottom = max(x+w, nx+nw), max(y+h, ny+nh)
    location['line_boxes'] = location.get('line_boxes', location['box']) + ';' + next_line['box']
    location['box'] = f'{left},{top},{right-left},{bottom-top}'
    location['confidence'] = min(location['confidence'], next_line['confidence'])

def chunk_blocks(blocks):
    """Keep page and heading boundaries, plus one chunk per tabular row."""
    def grouped():
        previous_location = None
        previous_text = ""
        last_line = None
        for loc, text in blocks:
            is_row = "row" in loc
            can_join = (previous_location is not None and not is_row and "row" not in previous_location
                        and not loc.get("box") and not previous_location.get("box")
                        and signature(previous_location) == signature(loc)
                        and len(previous_text) + len(text) + 2 <= CHUNK_SIZE)
            if (last_line is not None and len(previous_text) + len(text) + 1 <= CHUNK_SIZE
                    and not previous_text.endswith(('.', '?', '!', ':'))
                    and adjacent_ocr_lines(last_line, loc)):
                previous_text += " " + text
                merge_ocr_location(previous_location, loc)
                last_line = loc
                continue
            if can_join:
                previous_text += "\n\n" + text
                if "line" in loc:
                    previous_location["end_line"] = loc.get("end_line", loc["line"])
                if "paragraph" in loc:
                    previous_location["end_paragraph"] = loc["paragraph"]
                continue
            if previous_location is not None:
                yield previous_location, previous_text
            previous_location, previous_text = dict(loc), text
            last_line = loc
        if previous_location is not None:
            yield previous_location, previous_text

    for loc, text in grouped():
        start = 0
        while start < len(text):
            limit = min(start + CHUNK_SIZE, len(text))
            end = limit
            if limit < len(text):
                candidates = [text.rfind(split, start + CHUNK_SIZE // 2, limit) for split in ("\n", ". ", " ")]
                boundary = max(candidates)
                if boundary > 0:
                    end = boundary + 1
            content = text[start:end].strip()
            if content:
                located = dict(loc)
                if start or end < len(text):
                    located["offset"] = start
                yield located, content
            if end >= len(text):
                break
            start = end if "row" in loc else max(start + 1, end - CHUNK_OVERLAP)
            if text[start:start + 1] not in (" ", "\n"):
                boundary = max(text.rfind(" ", max(0, start - 25), start), text.rfind("\n", max(0, start - 25), start))
                if boundary > 0 and "row" not in loc:
                    start = boundary + 1


def terms(text):
    return list(dict.fromkeys(word for item in TOKEN.findall(text.casefold()) if (word := item) not in STOP and len(word) > 1))[:24]


async def embedding_ready():
    try:
        async with api_client() as client:
            response = await client.get("/api/tags", timeout=3)
            response.raise_for_status()
            models = response.json().get("models", [])
        return any(entry.get("name") == EMBED_MODEL and entry.get("digest") == EMBED_DIGEST
                   and not entry.get("remote_model") and not entry.get("remote_host")
                   and entry.get("details", {}).get("format") == "gguf" for entry in models)
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        return False


async def embed(texts, query=False):
    if query:
        texts = ["Instruct: Given a question, retrieve evidence that answers the question.\nQuery:" + text for text in texts]
    async with model_slot:
        async with api_client() as client:
            response = await client.post("/api/embed", json={
                "model": EMBED_MODEL, "input": texts, "truncate": False, "keep_alive": "20s",
                "options": {"num_ctx": 2048, "num_gpu": 0, "num_thread": 6},
            })
            response.raise_for_status()
            vectors = response.json()["embeddings"]
    if len(vectors) != len(texts):
        raise ValueError("Local embedding batch length was invalid.")
    normalized = []
    for vector in vectors:
        if len(vector) != DIMENSIONS or not all(isinstance(value, (float, int)) and math.isfinite(value) for value in vector):
            raise ValueError("Local embedding dimensions or values were invalid.")
        length = math.sqrt(sum(value * value for value in vector))
        if not length:
            raise ValueError("Local embedding length was zero.")
        normalized.append(tuple(value / length for value in vector))
    return normalized


BINARY_VECTOR = struct.Struct("<" + str(DIMENSIONS) + "f")


def rrf(ranked_lists, constant=60):
    scores = {}
    for results in ranked_lists:
        for rank, entry in enumerate(results, 1):
            scores[entry] = scores.get(entry, 0) + 1 / (constant + rank)
    return sorted(scores, key=scores.get, reverse=True)
