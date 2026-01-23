from fastapi import APIRouter
from typing import Any

from app.services.chat_service import get_general_chain
from app.services.vectordb_service import ingest_passages, search, ingest_text

router = APIRouter(
    prefix="/vector-ops",
    tags=["vector ops"],
)

# A quick Pydantic model for document ingestion

# Another quick model for similarity search request results
class IngestPassage(BaseModel):
    id: str
    text: str
    metadata: dict[str, Any] | None = None

# model for ingesting text
class IngestTextRequest(BaseModel):
    text: str

# another quick model for similarity search request resuts
class SearchRequest(BaseModel):
    query:str = ""
    k:int = 3

#import basic chain for llm powered endpoints

chain = get_general_chain()

# Endpoint for data ingestion
@router.post("/ingest-json")
async def ingest_json(passsages:list[IngestPassage]):

    # Call the service method to ingest passages
    count = ingest_passages([passsage.model_dump() for passage in passsage])
    return {"ingested": count}

# Endpoint for similarity search
@router.post("/search-passages")
async def passages_similarity_search(request:SearchRequest):
    return search(request.query, request.k)

# Endpoint for raw text ingestion
@router.post("/ingest-text")
async def ingest_raw_text(request:IngestTextRequest):
    count = ingest_text(request.text)
    return {"ingested chunks": count}

# endpoint with llm-powered responses that uses the raw text collection
@router.post("/search-text")
async def search_text(request:SearchRequest):
    result = search(request.query, request.k, collection="boss_plans")
    #TODO change this collection value above and prompt below

    # quick prompt that tells LLM the returned results and asks for it to answer the user based on those results
    # AKA RAG
    prompt = (
        f"Based on the following extracted info from boss's evil plans,"
        f"Answer the user's question to the best of your ability."
        f"If there's no relevant information stored, you can say that."
        f"Extracted info: {result}"
        f"User query: {request.query}"
    )
    return chain.invoke({"input": prompt})
