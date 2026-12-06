from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.config import settings
from app.services.cypher_generator import generate_cypher
from app.services.neo4j_service import Neo4jService
from app.services.ollama_service import OllamaService
from app.services.query_validator import QueryValidationError, validate_read_query


router = APIRouter(prefix="/api")


class QuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@router.get("/health")
def health() -> dict:
    neo4j = Neo4jService()
    ollama = OllamaService()
    neo4j_ok = neo4j.verify()
    neo4j.close()
    return {
        "status": "ok",
        "neo4j": neo4j_ok,
        "ollama": ollama.is_available(),
        "model": settings.ollama_model,
    }


@router.post("/ask")
def ask(request: QuestionRequest) -> dict:
    cypher = generate_cypher(request.question)
    try:
        cypher = validate_read_query(cypher)
    except QueryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    neo4j = Neo4jService()
    if not neo4j.verify():
        neo4j.close()
        raise HTTPException(
            status_code=503,
            detail="Neo4j tidak dapat dihubungi. Jalankan database terlebih dahulu.",
        )
    try:
        rows = neo4j.run(cypher)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Query Neo4j gagal: {exc}") from exc
    finally:
        neo4j.close()

    ollama = OllamaService()
    answer = ollama.chat(request.question, cypher, rows)
    return {"answer": answer, "cypher": cypher, "rows": rows[:50]}
