from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse, ServerSentEvent
from google.genai.errors import ServerError
from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langfuse.langchain import CallbackHandler
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.orm import Session

from app.ai.agent import get_agent
from app.ai.llm import get_llm
from app.ai.workflow import build_workflow
from app.api.errors import provider_error
from app.core.tracing import tracing_enabled
from app.db.session import get_db
from app.schemas.ask import AgentRequest, AgentResponse, ChatRequest, WorkflowResponse
from app.services.chat import answer, answer_stream

router = APIRouter()

langfuse_handler = CallbackHandler() if tracing_enabled else None


@router.post("/ask")
def ask(
    payload: ChatRequest,
    llm: Annotated[ChatGoogleGenerativeAI, Depends(get_llm)],
    db: Annotated[Session, Depends(get_db)],
):
    response = answer(db, payload.question, llm)

    if response.needs_human_support:
        print("Зовём поддержку!")

    return response


@router.post("/ask/stream", response_class=EventSourceResponse)
def ask_stream(
    payload: ChatRequest,
    llm: Annotated[ChatGoogleGenerativeAI, Depends(get_llm)],
    db: Annotated[Session, Depends(get_db)],
):
    try:
        for text in answer_stream(db, payload.question, llm):
            yield ServerSentEvent(raw_data=text)
    except ServerError as exc:
        status, detail = provider_error(exc)
        yield ServerSentEvent(event="error", data={"status": status, "detail": detail})
        return

    yield ServerSentEvent(event="done", raw_data="done")


@router.post("/agent")
def ask_agent(
    payload: AgentRequest, agent: Annotated[CompiledStateGraph, Depends(get_agent)]
) -> AgentResponse:

    results = agent.invoke(
        {"messages": [("human", payload.question)]},
        config={
            "configurable": {"thread_id": payload.thread_id},
            "callbacks": [langfuse_handler] if langfuse_handler else [],
        },
    )

    for message in results["messages"]:
        message.pretty_print()

    return results["structured_response"]


@router.post("/workflow")
def ask_agent_graph(
    payload: ChatRequest,
    llm: Annotated[BaseChatModel, Depends(get_llm)],
    db: Annotated[Session, Depends(get_db)],
):
    workflow = build_workflow(db, llm)
    print(workflow.get_graph().draw_mermaid())
    result = workflow.invoke({"question": payload.question})
    return WorkflowResponse(answer=result["answer"], category=result["category"])
