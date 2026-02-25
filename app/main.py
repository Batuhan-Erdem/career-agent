import os
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel
from app.agent.career_agent import CareerAgentSystem

load_dotenv(override=True)

app = FastAPI(title="Career Assistant AI Agent")

agent = CareerAgentSystem(
    name=os.getenv("AGENT_NAME", "Batuhan Erdem"),
    data_dir="app/data",
    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    eval_threshold=float(os.getenv("EVAL_THRESHOLD", "7.5")),
    max_revisions=int(os.getenv("MAX_REVISIONS", "2")),
)

class IncomingMessage(BaseModel):
    sender: str = "unknown"
    message: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/incoming_message")
def incoming_message(payload: IncomingMessage):
    result = agent.run(employer_message=payload.message, sender=payload.sender, history=[])
    return result