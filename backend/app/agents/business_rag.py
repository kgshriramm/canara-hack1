from app.models.schemas import (
    BusinessIngestRequest,
    BusinessIngestResponse,
    BusinessQueryRequest,
    BusinessQueryResponse,
)
from app.services.vector_store import VectorStore

store = VectorStore()


def ingest_document(payload: BusinessIngestRequest) -> BusinessIngestResponse:
    chunk_count = store.index_document(
        business_id=payload.business_id,
        document_id=payload.document_id,
        content=payload.content,
    )
    status = "indexed_pgvector" if store.using_pgvector else "indexed_in_memory"
    return BusinessIngestResponse(status=status, chunks_indexed=chunk_count)


def query_documents(payload: BusinessQueryRequest) -> BusinessQueryResponse:
    chunks = store.query(payload.business_id, payload.question)
    if not chunks:
        return BusinessQueryResponse(
            answer="No indexed documents found for this business.",
            supporting_chunks=[],
        )

    answer = "Based on indexed records: " + " | ".join(chunks)
    return BusinessQueryResponse(answer=answer, supporting_chunks=chunks)
