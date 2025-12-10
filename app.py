# app.py
# FastAPI → query.run_query kullanan ince API

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from query import run_query  # router + safety + RAG + protokol pipeline

app = FastAPI()


class AskReq(BaseModel):
    query: str


@app.get("/healthz")
async def healthz():
    return {"ok": True}


@app.post("/ask")
async def ask(req: AskReq):
    """
    Tüm mantığı query.run_query içinde çalıştırıyoruz.
    Burada sadece HTTP isteğini alıp sonucu JSON olarak geri döndürüyoruz.
    """
    result = await run_query(req.query)
    return JSONResponse(
        content=result,
        media_type="application/json; charset=utf-8",
    )


