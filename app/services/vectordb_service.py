import hashlib
from importlib.metadata import metadata
from typing import Any
from unittest import result


from langchain_chroma import Chroma
from langchain_community.embeddings import OllamaEmbeddings
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

PERSIST_DIRECTORY = "app/chroma_store"
COLLECTION = "passages" # demo had this as "evil_items" it's what kind of data we're storing like tables in SQL
EMBEDDING = OllamaEmbeddings(model="nomic-embed-text") # the embedding model to use

# The actual chroma vector store itself it's a dict that holds Chroma instance
# This allows us to manage multiple collections at once
vector_store: dict[str, Chroma] = {}

# Initialize the ChromaDB vector store

# No longer needed
# def init_vector_store():
#     # Use the global instance defined above to accomplish Singleton behavior
#     global vector_store
#
#     if vector_store is None:
#         vector_store = Chroma(
#             collection_name=COLLECTION,
#             persist_directory=PERSIST_DIRECTORY,
#             embedding_function=OllamaEmbeddings(
#                 model="nomic-embed-text",
#
#             )
#         )

# Get an instance of the Chroma vector store (lets us interact with the DB instance)
# This takes in a collection to use or defaults to COLLECTION
def get_vector_store(collection:str = COLLECTION) -> Chroma:
    # TODO We could raise an exception here if vector_store is None
    # get or create the vector store instance
    # if creating define the collection name, persist directory, embedding function
    if collection not in vector_store:
        vector_store[collection] = Chroma(
            collection_name=collection,
            persist_directory=PERSIST_DIRECTORY,
            embedding_function=EMBEDDING,
        )
    return vector_store[collection]

# Ingest documents into the vector store
def ingest_passages(passages: list[dict[str, Any]], collection:str = COLLECTION) -> int:

    # Get an instance of the vector store
    db_instance = get_vector_store(collection)

    # Turn the input into a list of documents to get inserted
    docs = [
        Document(page_content=passage["text"], metadata=passage.get("metadata", {}))
        for passage in passages
    ]
    # Also, append IDs to the documents (also found in the sample data
    ids = [passage["id"] for passage in passages]

    # Add the documents, return the length of the ingested items
    db_instance.add_documents(docs, ids=ids)

# Different ingest function for ingesting plain text (we'll need to make ids/metadata)
def ingest_text(text:str) -> int:
    # strip the string removing whitespace from the ends
    text = text.strip()
    if not text:
        return 0 # if there's nothing to ingest, end the function here and return 0

    # chunk the raw text into smaller pieces for better embedding
    # Using a langchain transformer (RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=600, # max size of each chunk
        chunk_overlap=100, # how much each chunk overlaps - 100 chars (helps retain context)
        separators=["\n\n", "\n", " ", ""] # preferred split points
        # double new line, single new line, space, then any character
    )

    # get our chucks as a list of strings so we can iterate over them and reformat them
    chunks = splitter.split_text(text)

    # finally call ingest_passages() now that we have a structured object for embedding
    items = []

    # Enumerate gives us an (index, value) pair when iterating over a list
    for index, chunk in enumerate(chunks):
        # define and attach a stable-ish ID so reingestion doesn't create duplicates
        content_hash = hashlib.md5(chunk.encode("utf-8")).hexdigest()[:12]
        chunk_id = f"chunk_{content_hash}"
        # do a similarity search first to update data and prevent duplicate embeddings

        items.append({
            "id": chunk_id,
            "text": chunk,
            "metadata": {
                "chunk_index": index,
                "source":"raw_text_ingestion"
            }
        })

        # send the new structured items to our original ingest_passages function

    return ingest_passages(items, collection="raw_text" )

# Search the vector store for similar or relevant documents based on a query
def search(query: str, k: int = 3, collection:str = COLLECTION) -> list[dict[str, Any]]:
    # Get an instance of the vector store
    db_instance = get_vector_store(collection)

    # Save the results of the similarity search
    results = db_instance.similarity_search_with_score(query=query, k=k)

    # Return the results as a list of dicts with the expected fields
    return [
        {
            "text": result[0].page_content,
            "metadata": result[0].metadata,
            "score": result[1]
        }
        for doc in results
    ]
