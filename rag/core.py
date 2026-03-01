from typing import Dict, Any, List

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

try:
    from langchain_community.chat_models import ChatOllama
    OLLAMA_AVAILABLE = True
except Exception:
    OLLAMA_AVAILABLE = False

from prompts import SYSTEM_PROMPT, ANSWER_PROMPT

def load_vectordb(persist_dir: str) -> Chroma:
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    return Chroma(
        persist_directory=persist_dir,
        embedding_function=embeddings,
        collection_name="kenya_wikivoyage",
    )

def format_context(docs) -> str:
    blocks = []
    for i, d in enumerate(docs, start=1):
        title = d.metadata.get("page_title") or d.metadata.get("title_guess") or "Unknown"
        updated = d.metadata.get("last_updated") or "unknown"
        snippet = d.page_content.strip()
        blocks.append(f"[{i}] Title: {title}\nLast updated: {updated}\nContent:\n{snippet}\n")
    return "\n---\n".join(blocks)

def extract_sources(docs) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for d in docs:
        title = d.metadata.get("page_title") or d.metadata.get("title_guess") or "Unknown"
        updated = d.metadata.get("last_updated")
        key = (title, updated)
        if key in seen:
            continue
        seen.add(key)
        out.append({"title": title, "last_updated": updated})
    return out

def answer_question(vectordb: Chroma, question: str, k: int = 4) -> Dict[str, Any]:
    retriever = vectordb.as_retriever(search_kwargs={"k": k})
    docs = retriever.get_relevant_documents(question)

    if not docs:
        return {
            "answer": "I don’t have enough information in my Wikivoyage dataset to answer that. Ask about a specific destination (e.g., Nairobi, Diani, Maasai Mara) or tell me your travel style and duration.",
            "sources": [],
        }

    context = format_context(docs)
    sources = extract_sources(docs)


    # Local LLM via Ollama
    llm = ChatOllama(model="llama3", temperature=0.2)

    prompt = (
        SYSTEM_PROMPT
        + "\n\n"
        + ANSWER_PROMPT.format(question=question, context=context)
    )

    resp = llm.invoke(prompt)
    text = resp.content if hasattr(resp, "content") else str(resp)

    return {"answer": text, "sources": sources}