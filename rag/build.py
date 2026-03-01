import json
from pathlib import Path

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
META_PATH = CLEAN_DIR / "metadata.jsonl"

CHROMA_DIR = BASE_DIR / "rag" / "chroma_db"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

def load_metadata_map():
    meta_map = {}
    if META_PATH.exists():
        for line in META_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            # key by title for easy join
            meta_map[obj["title"]] = obj
    return meta_map

def main():
    txt_files = sorted(CLEAN_DIR.glob("*.txt"))
    if not txt_files:
        raise FileNotFoundError("No clean .txt files found. Run ingest/clean_to_docs.py first.")

    meta_map = load_metadata_map()

    docs = []
    for fp in txt_files:
        loader = TextLoader(str(fp), encoding="utf-8")
        loaded = loader.load()
        for d in loaded:
            d.metadata["source_type"] = "wikivoyage"
            d.metadata["file_name"] = fp.name
        docs.extend(loaded)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=150,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    for c in chunks:
        inferred_title = c.metadata.get("file_name", "").replace(".txt", "").replace("_", " ")
        c.metadata["title_guess"] = inferred_title

        matched = meta_map.get(inferred_title)
        if matched:
            c.metadata["page_title"] = matched["title"]
            c.metadata["last_updated"] = matched["last_updated"]
            c.metadata["source"] = matched["source"]
        else:
            c.metadata["page_title"] = inferred_title
            c.metadata["last_updated"] = None
            c.metadata["source"] = "wikivoyage"

    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    if any(CHROMA_DIR.iterdir()):
        for p in CHROMA_DIR.glob("*"):
            if p.is_file():
                p.unlink()
            else:
                import shutil
                shutil.rmtree(p, ignore_errors=True)

    vectordb = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(CHROMA_DIR),
        collection_name="kenya_wikivoyage",
    )
    vectordb.persist()

    print(f"Done. Chunks indexed: {len(chunks)}")
    print(f"Chroma DB stored at: {CHROMA_DIR}")

if __name__ == "__main__":
    main()