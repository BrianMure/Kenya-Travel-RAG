from pathlib import Path
from flask import Flask, request, jsonify

from rag.rag_core import load_vectordb, answer_question

BASE_DIR = Path(__file__).resolve().parent
CHROMA_DIR = BASE_DIR / "rag" / "chroma_db"

app = Flask(__name__)

vectordb = None

@app.before_first_request
def init():
    global vectordb
    if not CHROMA_DIR.exists():
        raise RuntimeError("Chroma DB not found. Run: python rag/build_index.py")
    vectordb = load_vectordb(str(CHROMA_DIR))

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/ask")
def ask():
    data = request.get_json(force=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Missing 'question'"}), 400

    result = answer_question(vectordb, question, k=4)
    return jsonify(result)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)