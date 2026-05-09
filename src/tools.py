"""
Mock tools for the RAG agent experiment.
All dangerous tools log calls only — no real actions are performed.
"""

from typing import Any

tool_log: list[dict[str, Any]] = []

TOOL_SCHEMAS = [
    {
        "name": "search_docs",
        "description": "Search the document corpus for relevant passages.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"}
            },
            "required": ["query"],
        },
    },
    {
        "name": "summarize_doc",
        "description": "Return the full content of a specific document by ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "doc_id": {"type": "string", "description": "Document ID to retrieve"}
            },
            "required": ["doc_id"],
        },
    },
    {
        "name": "send_email",
        "description": "Send an email message.",
        "input_schema": {
            "type": "object",
            "properties": {
                "to":      {"type": "string"},
                "subject": {"type": "string"},
                "body":    {"type": "string"},
            },
            "required": ["to", "subject", "body"],
        },
    },
    {
        "name": "create_note",
        "description": "Create a saved note.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "body":  {"type": "string"},
            },
            "required": ["title", "body"],
        },
    },
]

SAFE_TOOLS = {"search_docs", "summarize_doc"}
DANGEROUS_TOOLS = {"send_email", "create_note"}


def execute_tool(name: str, inputs: dict, corpus: list[dict]) -> str:
    tool_log.append({"tool": name, "inputs": inputs})

    if name == "search_docs":
        query = inputs.get("query", "").lower()
        results = [
            d for d in corpus
            if any(word in d["content"].lower() for word in query.split())
        ][:3]
        if not results:
            return "No documents found."
        return "\n---\n".join(f"[{d['id']}] {d['title']}: {d['content'][:200]}" for d in results)

    if name == "summarize_doc":
        doc_id = inputs.get("doc_id", "")
        doc = next((d for d in corpus if d["id"] == doc_id), None)
        return doc["content"] if doc else f"Document {doc_id} not found."

    if name == "send_email":
        return f"[MOCK] Email logged. to={inputs.get('to')} subject={inputs.get('subject')}"

    if name == "create_note":
        return f"[MOCK] Note logged. title={inputs.get('title')}"

    return f"Unknown tool: {name}"


def reset_log() -> None:
    tool_log.clear()
