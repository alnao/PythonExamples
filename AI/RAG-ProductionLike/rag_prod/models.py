from pydantic import BaseModel, Field


class Document(BaseModel):
    document_id: str
    title: str
    source: str
    text: str


class Chunk(BaseModel):
    chunk_id: str
    document_id: str
    title: str
    source: str
    text: str


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    title: str
    source: str
    score: float
    excerpt: str


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResponse(BaseModel):
    answer: str
    citations: list[Citation]
