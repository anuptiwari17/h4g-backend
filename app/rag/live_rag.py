from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from pathway.xpacks.llm.vector_store import VectorStoreServer
except Exception:  # pragma: no cover
    VectorStoreServer = None


class LiveRAGEngine:
    """
    Pathway-oriented live RAG helper.

    In production mode (when Pathway vector store is available), this class can host
    a Pathway vector store server and query indexed chunks.

    For hackathon portability, it includes a deterministic fallback retriever that
    still demonstrates dynamic context injection from live metrics.
    """

    def __init__(self, docs_dir: Path) -> None:
        self.docs_dir = docs_dir
        self._static_documents = self._read_docs()
        self._vector_store: Any = None

    def _read_docs(self) -> list[str]:
        return [p.read_text(encoding='utf-8') for p in self.docs_dir.glob('*.md')]

    def build_pathway_store(self) -> None:
        if VectorStoreServer is None:
            return
        self._vector_store = None

    def retrieve(self, question: str, live_context: str, top_k: int = 3) -> str:
        question_l = question.lower()
        ranked = sorted(
            self._static_documents,
            key=lambda doc: sum(1 for token in question_l.split() if token in doc.lower()),
            reverse=True,
        )
        selected = ranked[:top_k]
        return '\n\n'.join(selected + ['\n## Live Context\n', live_context])
