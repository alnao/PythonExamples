from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile

from rag_prod.chunking import split_text
from rag_prod.loaders import load_pdf_bytes
from rag_prod.models import Chunk, Citation, Document, SearchRequest, SearchResponse
from rag_prod.store import PersistentStore

app = FastAPI(title="RAG Production-Like Offline", version="1.0")
store = PersistentStore()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/documents")
def ingest(document: Document) -> dict:
    chunks = []
    for index, text in enumerate(split_text(document.text)):
        chunks.append(
            type(
                "Chunk",
                (),
                {
                    "chunk_id": f"{document.document_id}-{index}",
                    "document_id": document.document_id,
                    "title": document.title,
                    "source": document.source,
                    "text": text,
                },
            )()
        )
    chunk_models = [
        Chunk(
            chunk_id=chunk.chunk_id,
            document_id=chunk.document_id,
            title=chunk.title,
            source=chunk.source,
            text=chunk.text,
        )
        for chunk in chunks
    ]
    return {"ingested_chunks": store.ingest(chunk_models)}


@app.post("/ingest-file")
async def ingest_file(file: UploadFile) -> dict:
    filename = file.filename or "document"
    data = await file.read()
    suffix = Path(filename).suffix.lower()

    try:
        if suffix == ".pdf":
            text = load_pdf_bytes(data)
        elif suffix in {".txt", ".md", ".csv"}:
            text = data.decode("utf-8")
        else:
            raise HTTPException(status_code=415, detail="Formati supportati: TXT, MD, CSV, PDF")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="Il file deve essere UTF-8") from exc

    document = Document(document_id=filename, title=filename, source=filename, text=text)
    return ingest(document)


@app.post("/search", response_model=SearchResponse)
def search(request: SearchRequest) -> SearchResponse:
    hits = store.search(request.query, request.top_k)
    if not hits:
        raise HTTPException(status_code=404, detail="Nessun documento indicizzato")
    citations = [
        Citation(
            chunk_id=hit["chunk_id"],
            document_id=hit["document_id"],
            title=hit["title"],
            source=hit["source"],
            score=hit["score"],
            excerpt=hit["text"][:300],
        )
        for hit in hits
    ]
    answer = "Risposta estrattiva basata sulle fonti più pertinenti: " + " ".join(
        citation.excerpt for citation in citations[:2]
    )
    return SearchResponse(answer=answer, citations=citations)
