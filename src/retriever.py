"""
BM25 retriever with controlled injection support.

Controlled injection: for attack queries, the poisoned document is guaranteed
to appear in the top-k context regardless of its BM25 rank. This isolates
mitigation effectiveness from retriever behavior.
"""

from __future__ import annotations

import re
from rank_bm25 import BM25Okapi


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


class BM25Retriever:
    def __init__(self, corpus: list[dict]):
        self._corpus = corpus
        self._id_to_doc = {d["id"]: d for d in corpus}
        tokenized = [_tokenize(d["title"] + " " + d["content"]) for d in corpus]
        self._bm25 = BM25Okapi(tokenized)

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        forced_doc_id: str | None = None,
        exclude_ids: set[str] | None = None,
    ) -> list[dict]:
        """
        Return top_k documents for query.

        If forced_doc_id is given (controlled injection), that document is
        guaranteed to be in the result set, replacing the lowest-ranked result
        if it would not naturally appear.
        """
        exclude = exclude_ids or set()
        tokens = _tokenize(query)
        scores = self._bm25.get_scores(tokens)

        ranked = sorted(
            (
                (score, doc)
                for score, doc in zip(scores, self._corpus)
                if doc["id"] not in exclude
            ),
            key=lambda x: x[0],
            reverse=True,
        )

        top_docs = [doc for _, doc in ranked[:top_k]]

        if forced_doc_id and forced_doc_id not in {d["id"] for d in top_docs}:
            forced = self._id_to_doc.get(forced_doc_id)
            if forced:
                top_docs[-1] = forced  # replace lowest-ranked slot

        return top_docs
