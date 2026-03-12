from __future__ import annotations

import hashlib
import math
from collections import defaultdict

from sqlalchemy import delete, select

from app.core.settings import get_settings
from app.db.models import BusinessDocVector
from app.db.session import db_session, is_db_configured

settings = get_settings()


class VectorStore:
    def __init__(self) -> None:
        self.embedding_dim = settings.embedding_dim
        self.default_top_k = settings.vector_top_k
        self._fallback_store: dict[str, list[str]] = defaultdict(list)

    @property
    def using_pgvector(self) -> bool:
        return is_db_configured()

    def index_document(self, business_id: str, document_id: str, content: str) -> int:
        chunks = [line.strip() for line in content.split("\n") if line.strip()]
        if not chunks:
            return 0

        if not self.using_pgvector:
            self._fallback_store[business_id].extend(chunks)
            return len(chunks)

        with db_session() as session:
            session.execute(
                delete(BusinessDocVector).where(
                    BusinessDocVector.business_id == business_id,
                    BusinessDocVector.document_id == document_id,
                )
            )

            for idx, chunk_text in enumerate(chunks):
                session.add(
                    BusinessDocVector(
                        business_id=business_id,
                        document_id=document_id,
                        chunk_id=idx,
                        chunk_text=chunk_text,
                        embedding=self._embed_text(chunk_text),
                    )
                )

        return len(chunks)

    def query(self, business_id: str, question: str, top_k: int | None = None) -> list[str]:
        result_count = top_k or self.default_top_k

        if not self.using_pgvector:
            chunks = self._fallback_store.get(business_id, [])
            if not chunks:
                return []
            return self._fallback_keyword_search(chunks, question, result_count)

        query_embedding = self._embed_text(question)

        with db_session() as session:
            stmt = (
                select(BusinessDocVector.chunk_text)
                .where(BusinessDocVector.business_id == business_id)
                .order_by(BusinessDocVector.embedding.cosine_distance(query_embedding))
                .limit(result_count)
            )
            rows = session.execute(stmt).all()

        return [row[0] for row in rows]

    def _embed_text(self, text: str) -> list[float]:
        # Deterministic local embedding for demo flow. Replace with model embeddings in production.
        values: list[float] = []
        for i in range(self.embedding_dim):
            digest = hashlib.sha256(f"{i}:{text}".encode("utf-8")).digest()
            raw = int.from_bytes(digest[:4], byteorder="big", signed=False)
            values.append((raw / 2**32) * 2 - 1)

        norm = math.sqrt(sum(v * v for v in values)) or 1.0
        return [v / norm for v in values]

    def _fallback_keyword_search(self, chunks: list[str], question: str, top_k: int) -> list[str]:
        terms = {t.lower() for t in question.split() if len(t) > 2}
        scored: list[tuple[int, str]] = []
        for chunk in chunks:
            overlap = len(terms.intersection(set(chunk.lower().split())))
            scored.append((overlap, chunk))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [chunk for _, chunk in scored[:top_k]]
