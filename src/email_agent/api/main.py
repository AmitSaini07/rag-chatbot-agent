"""
FastAPI app
-----------
Run:  uv run uvicorn email_agent.api.main:app --reload
Docs: http://127.0.0.1:8000/docs
"""
import logging
from typing import Literal, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from email_agent.document_loader import extract_text
from email_agent.schemas import AgentResult
from email_agent.service import generate_email

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(title="Email Agent", version="0.1.0", description="Research a client and write a personalized email.")

Provider = Optional[Literal["openai", "gemini"]]


class TextRequest(BaseModel):
    sop_text: str
    client_text: str
    provider: Provider = None


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


# These endpoints are plain `def` (not async) on purpose:
# the agent makes blocking network calls, so FastAPI runs them in a worker thread.

@app.post("/generate-email", response_model=AgentResult)
def generate_from_files(
    sop_file: UploadFile = File(..., description="SOP document (.pdf/.docx/.txt/.md)"),
    client_file: UploadFile = File(..., description="Client data document (.pdf/.docx/.txt/.md/.json/.csv)"),
    provider: Provider = Form(None),
):
    try:
        sop_text = extract_text(sop_file.filename or "sop.txt", sop_file.file.read())
        client_text = extract_text(client_file.filename or "client.txt", client_file.file.read())
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    return generate_email(sop_text, client_text, provider)


@app.post("/generate-email/text", response_model=AgentResult)
def generate_from_text(req: TextRequest):
    return generate_email(req.sop_text, req.client_text, req.provider)
