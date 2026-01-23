from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from starlette.requests import Request
from starlette.responses import JSONResponse

from app.routers import journals, passages, chat, vector_ops



# Setting up a context manager for lifespan events
# We'll use this to initialize our Chroma vector DB when the app starts
# No longer needed
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # store vector DB init in app state (a way to store global data in FastAPI)
#     app.state.vector_store = init_vector_store()
#     yield # Pause here and run the app

# app = FastAPI(lifespan=lifespan)
app = FastAPI()

origins = ["http://localhost"]

# TODO CORS middleware setup

#Global custom exception handler
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request, exception: HTTPException):
    return JSONResponse(
        status_code=exception.status_code,
        content={"message":f"{exception.detail}"}
    )

# Import routers
app.include_router(journals.router)
app.include_router(passages.router)
app.include_router(chat.router)
app.include_router(vector_ops.router)

@app.get("/")
async def read_root():
    return {"message":"Welcome to AutoHagiography!"}