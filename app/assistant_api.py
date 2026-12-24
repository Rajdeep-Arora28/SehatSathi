"""Owner-scoped conversations and grounded policy questions."""
import requests
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator

from app import assistant, semantic, store


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    language: str = Field(default="English", pattern="^(English|Hindi)$")
    policy_ids: list[str] = Field(default_factory=list, max_length=5)
    bill_id: str | None = None
    claim_id: str | None = None
    conversation_id: str | None = None
    allow_external: bool = False

    @model_validator(mode="after")
    def nonblank(self):
        if len(self.question.strip()) < 3:
            raise ValueError("Enter a question.")
        return self


def make_router(current_owner, synthetic_only):
    router = APIRouter(prefix="/api/assistant")

    @router.get("/config")
    def config(owner: str = Depends(current_owner)):
        return {"external_available": assistant.external_configured() and not synthetic_only,
                "retrieval": "semantic" if semantic.configured() else "lexical",
                "prompt_version": assistant.PROMPT_VERSION, "sample_questions": assistant.SAMPLE_QUESTIONS}

    @router.get("/conversations")
    def conversations(owner: str = Depends(current_owner)):
        return assistant.list_conversations(owner)

    @router.get("/conversations/{cid}")
    def conversation(cid: str, owner: str = Depends(current_owner)):
        result = assistant.conversation(owner, cid)
        if not result:
            raise HTTPException(404, "Conversation not found.")
        return result

    @router.delete("/conversations/{cid}")
    def delete(cid: str, owner: str = Depends(current_owner)):
        if not assistant.delete_conversation(owner, cid):
            raise HTTPException(404, "Conversation not found.")
        return {"deleted": True}

    @router.post("/ask")
    def ask(request: Ask, owner: str = Depends(current_owner)):
        if synthetic_only and request.question not in {q for pair in assistant.SAMPLE_QUESTIONS.values() for q in pair}:
            raise HTTPException(403, "Choose a bundled example question on the public service.")
        if request.allow_external and (synthetic_only or not assistant.external_configured()):
            raise HTTPException(403, "External AI is not enabled.")
        previous = None
        if request.conversation_id:
            previous = assistant.conversation(owner, request.conversation_id)
            if not previous:
                raise HTTPException(404, "Conversation not found.")
        for doc_id in request.policy_ids:
            doc = store.get_document(owner, doc_id)
            if not doc or doc["kind"] != "policy":
                raise HTTPException(404, "Policy not found.")
        question = request.question.strip()
        search = question
        if previous and len(question.split()) <= 5:
            last = next((m["content"] for m in reversed(previous["messages"]) if m["role"] == "user"), "")
            search += " " + last[:500]
        try:
            sources = assistant.context(owner, search, request.policy_ids, request.bill_id, request.claim_id)
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc
        mode, warning = "local", None
        answer = assistant.local_answer(question, sources, request.language)
        used = sources
        if request.allow_external and sources:
            try:
                generated = assistant.generate_external(owner, search, sources, request.language)
                answer = generated.answer
                used = [s for s in sources if s["id"] in generated.citation_ids]
                mode = "external"
            except PermissionError:
                raise HTTPException(429, "Daily external AI request limit reached.") from None
            except (requests.RequestException, ValueError, KeyError):
                warning = "provider_unavailable"
        metadata = {"mode": mode, "warning": warning, "sources": used, "prompt_version": assistant.PROMPT_VERSION}
        try:
            cid = assistant.save_exchange(owner, request.conversation_id, question, answer, metadata)
        except LookupError as exc:
            raise HTTPException(404, str(exc)) from exc
        return {"conversation_id": cid, "answer": answer, **metadata}

    return router
