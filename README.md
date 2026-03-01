# Kenya Travel RAG Assistant 🇰🇪

A Retrieval-Augmented Generation (RAG) travel assistant built using Wikivoyage data.

## Features
- Scrapes Wikivoyage using MediaWiki API
- Cleans and structures destination data
- Local embeddings (sentence-transformers)
- Chroma vector database
- Flask API for Q&A
- Optional fully local LLM via Ollama

## Architecture
Wikivoyage → Clean Docs → Chunking → Embeddings → Chroma → Retrieval → LLM → API

## Setup

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
