import base64
import os
import re
import time
import uuid
from dataclasses import dataclass
from typing import Any

import fitz
from openai import OpenAI

from neo4j_store import Neo4jStore

_RETRY_ATTEMPTS = int(os.getenv("VENICE_RETRY_ATTEMPTS", "3"))
_RETRY_BACKOFF = [1, 2, 4]


EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)?\d{3}[\s.-]?\d{4}\b")
NAME_RE = re.compile(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b")
ORG_RE = re.compile(r"\b(?:Inc|Corp|LLC|Ltd|Foundation|Association|Group|Company|Institute|University|Bank)[\.,]?", re.IGNORECASE)
MONEY_RE = re.compile(r"\$[\d,]+(?:\.\d{2})?(?:\s*(?:million|billion|thousand|M|B|K))?")
DATE_RE = re.compile(r"\b(?:(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}|\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2})\b")
URL_RE = re.compile(r"https?://[^\s<>\"]+")


@dataclass
class IngestedFile:
    filename: str
    content_type: str
    data: bytes


class DocumentIngestor:
    _shared_client: OpenAI | None = None

    def __init__(self) -> None:
        api_key = os.getenv("VENICE_API_KEY")
        if not api_key:
            raise RuntimeError("Missing VENICE_API_KEY")

        base_url = os.getenv("VENICE_BASE_URL", "https://api.venice.ai/api/v1")
        if DocumentIngestor._shared_client is None:
            DocumentIngestor._shared_client = OpenAI(api_key=api_key, base_url=base_url)
        self.client = DocumentIngestor._shared_client
        self.embed_model = os.getenv("VENICE_EMBED_MODEL", "text-embedding-3-large")
        self.vision_model = os.getenv("VENICE_VISION_MODEL", "venice-v3-vision")
        self.chunk_size = int(os.getenv("INGEST_CHUNK_SIZE", "1200"))
        self.chunk_overlap = int(os.getenv("INGEST_CHUNK_OVERLAP", "200"))
        self.timeout_seconds = float(os.getenv("VENICE_TIMEOUT_SECONDS", "45"))
        self.embed_batch_size = int(os.getenv("EMBED_BATCH_SIZE", "16"))

    def ingest_files(self, case_id: str, files: list[IngestedFile]) -> dict[str, Any]:
        store = Neo4jStore()
        try:
            store.upsert_case(case_id)

            documents_ingested = 0
            chunks_indexed = 0
            entities_extracted = 0

            for item in files:
                doc_id = f"doc_{uuid.uuid4().hex}"
                text = self._extract_text(item)
                if not text.strip():
                    continue

                store.upsert_document(
                    case_id=case_id,
                    doc_id=doc_id,
                    filename=item.filename,
                    mime_type=item.content_type,
                    source="upload",
                )
                documents_ingested += 1

                chunks = self.chunk_text(text)
                if not chunks:
                    continue

                chunk_ids = [f"chk_{uuid.uuid4().hex}" for _ in chunks]
                embeddings = self.embed_texts(chunks)
                chunk_rows: list[dict[str, Any]] = []
                mention_rows: list[dict[str, Any]] = []

                for idx, chunk_text in enumerate(chunks):
                    chunk_rows.append({
                        "chunk_id": chunk_ids[idx],
                        "text": chunk_text,
                        "embedding": embeddings[idx],
                        "offset": idx,
                        "page": 0,
                    })
                    chunks_indexed += 1

                    entities = self.extract_entities(chunk_text)
                    for ent in entities:
                        mention_rows.append({
                            "chunk_id": chunk_ids[idx],
                            "entity_id": f"ent_{uuid.uuid4().hex}",
                            "entity_type": ent["type"],
                            "value": ent["value"],
                            "normalized": ent["value"].lower(),
                            "confidence": ent["confidence"],
                        })
                        entities_extracted += 1

                store.upsert_chunks_bulk(case_id=case_id, doc_id=doc_id, items=chunk_rows)
                store.upsert_entity_mentions_bulk(case_id=case_id, items=mention_rows)

            return {
                "case_id": case_id,
                "documents_ingested": documents_ingested,
                "chunks_indexed": chunks_indexed,
                "entities_extracted": entities_extracted,
            }
        finally:
            store.close()

    def embed_text(self, text: str) -> list[float]:
        """Embed a text string. Public API used by tools."""
        return self._embed_text(text)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts, using batch requests with fallback."""
        return self._embed_texts(texts)

    def chunk_text(self, text: str) -> list[str]:
        """Chunk text. Public API used by tools."""
        return self._chunk_text(text)

    def extract_entities(self, text: str) -> list[dict[str, Any]]:
        """Extract entities. Public API used by tools."""
        return self._extract_entities(text)

    def extract_text_from_image(self, data: bytes) -> str:
        """Extract text from image. Public API used by tools."""
        return self._extract_text_from_image(data)

    def _extract_text(self, item: IngestedFile) -> str:
        lowered = item.filename.lower()
        if lowered.endswith(".pdf") or item.content_type == "application/pdf":
            return self._extract_text_from_pdf(item.data)
        if lowered.endswith((".png", ".jpg", ".jpeg", ".webp")) or item.content_type.startswith("image/"):
            return self._extract_text_from_image(item.data)

        try:
            return item.data.decode("utf-8", errors="ignore")
        except Exception:
            return ""

    def _extract_text_from_pdf(self, data: bytes) -> str:
        doc = fitz.open(stream=data, filetype="pdf")
        return "\n".join(page.get_text() for page in doc)

    def _extract_text_from_image(self, data: bytes) -> str:
        b64 = base64.b64encode(data).decode("utf-8")
        response = self.client.chat.completions.create(
            model=self.vision_model,
            timeout=self.timeout_seconds,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Extract text and important entities from this image. Return plain text."},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                    ],
                }
            ],
            temperature=0,
        )
        return response.choices[0].message.content or ""

    def _chunk_text(self, text: str) -> list[str]:
        clean = " ".join(text.split())
        if len(clean) <= self.chunk_size:
            return [clean]

        chunks: list[str] = []
        start = 0
        step = max(1, self.chunk_size - self.chunk_overlap)
        while start < len(clean):
            chunks.append(clean[start:start + self.chunk_size])
            start += step
        return chunks

    def _embed_text(self, text: str) -> list[float]:
        last_exc = None
        for attempt in range(_RETRY_ATTEMPTS):
            try:
                response = self.client.embeddings.create(
                    model=self.embed_model,
                    input=text,
                    timeout=self.timeout_seconds,
                )
                return response.data[0].embedding
            except Exception as exc:
                last_exc = exc
                err_str = str(exc).lower()
                is_transient = any(k in err_str for k in ("timeout", "timed out", "rate", "429", "500", "502", "503", "504", "connection"))
                if not is_transient or attempt == _RETRY_ATTEMPTS - 1:
                    raise
                wait_time = _RETRY_BACKOFF[min(attempt, len(_RETRY_BACKOFF) - 1)]
                print(f"[EMBED_RETRY] attempt {attempt + 1}/{_RETRY_ATTEMPTS} failed ({exc}), retrying in {wait_time}s")
                time.sleep(wait_time)
        raise last_exc  # type: ignore

    def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        results: list[list[float]] = []
        batch_size = max(1, self.embed_batch_size)
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            try:
                response = self.client.embeddings.create(
                    model=self.embed_model,
                    input=batch,
                    timeout=self.timeout_seconds,
                )
                ordered = sorted(response.data, key=lambda row: getattr(row, "index", 0))
                vectors = [row.embedding for row in ordered]
                if len(vectors) != len(batch):
                    raise RuntimeError("Embedding batch response size mismatch")
                results.extend(vectors)
            except Exception:
                # Retry with smaller sub-batches instead of individual calls
                half = max(1, len(batch) // 2)
                for sub_batch in [batch[:half], batch[half:]]:
                    if not sub_batch:
                        continue
                    try:
                        response = self.client.embeddings.create(
                            model=self.embed_model,
                            input=sub_batch,
                            timeout=self.timeout_seconds,
                        )
                        ordered = sorted(response.data, key=lambda row: getattr(row, "index", 0))
                        results.extend([row.embedding for row in ordered])
                    except Exception:
                        # Last resort: individual calls with retry
                        for text in sub_batch:
                            results.append(self._embed_text(text))
        return results

    def _extract_entities(self, text: str) -> list[dict[str, Any]]:
        entities: list[dict[str, Any]] = []

        for match in EMAIL_RE.findall(text):
            entities.append({"type": "email", "value": match, "confidence": 0.95})

        for match in PHONE_RE.findall(text):
            entities.append({"type": "phone", "value": match, "confidence": 0.85})

        for match in NAME_RE.findall(text):
            entities.append({"type": "name", "value": match, "confidence": 0.6})

        for match in ORG_RE.finditer(text):
            start = max(0, match.start() - 40)
            context = text[start:match.end()].strip()
            words = context.split()
            if len(words) >= 2:
                org_name = " ".join(words[-3:]) if len(words) >= 3 else " ".join(words)
                entities.append({"type": "org", "value": org_name.strip(), "confidence": 0.55})

        for match in MONEY_RE.findall(text):
            entities.append({"type": "money", "value": match, "confidence": 0.9})

        for match in DATE_RE.findall(text):
            entities.append({"type": "date", "value": match, "confidence": 0.85})

        for match in URL_RE.findall(text):
            entities.append({"type": "url", "value": match, "confidence": 0.95})

        seen: set[tuple[str, str]] = set()
        deduped: list[dict[str, Any]] = []
        for ent in entities:
            key = (ent["type"], ent["value"].lower())
            if key in seen:
                continue
            seen.add(key)
            deduped.append(ent)
        return deduped
