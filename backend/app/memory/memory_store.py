"""Persistent simulation memory backed by PostgreSQL/SQLite with lexical similarity retrieval."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.models.entities import AgentMemory

_TOKEN_RE = re.compile(r"[a-zA-Z0-9]{2,}")


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text)]


def _cosine_similarity(query_tokens: list[str], doc_tokens: list[str]) -> float:
    if not query_tokens or not doc_tokens:
        return 0.0
    q_counts = Counter(query_tokens)
    d_counts = Counter(doc_tokens)
    shared = set(q_counts) & set(d_counts)
    if not shared:
        return 0.0
    dot = sum(q_counts[t] * d_counts[t] for t in shared)
    q_norm = math.sqrt(sum(v * v for v in q_counts.values()))
    d_norm = math.sqrt(sum(v * v for v in d_counts.values()))
    return dot / (q_norm * d_norm) if (q_norm and d_norm) else 0.0


def store_memory(
    db: Session,
    *,
    user_id: str,
    session_id: str | None,
    memory_type: str,
    content: str,
    metadata: dict[str, Any] | None = None,
    importance: float = 0.5,
) -> AgentMemory:
    entry = AgentMemory(
        user_id=user_id,
        session_id=session_id,
        memory_type=memory_type,
        content=content[:2000],
        metadata_json=metadata or {},
        importance=max(0.0, min(1.0, importance)),
    )
    db.add(entry)
    db.flush()
    return entry


def retrieve_relevant_memories(
    db: Session,
    *,
    user_id: str,
    session_id: str | None,
    query: str,
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Retrieve session and user memories ranked by lexical similarity, importance, and recency."""
    q = db.query(AgentMemory).filter(AgentMemory.user_id == user_id)
    if session_id:
        candidates = (
            q.filter((AgentMemory.session_id == session_id) | (AgentMemory.session_id.is_(None)))
            .order_by(AgentMemory.created_at.desc())
            .limit(50)
            .all()
        )
    else:
        candidates = q.order_by(AgentMemory.created_at.desc()).limit(50).all()

    q_tokens = _tokenize(query)
    scored: list[tuple[float, AgentMemory]] = []
    for idx, mem in enumerate(candidates):
        sim = _cosine_similarity(q_tokens, _tokenize(mem.content))
        recency_bonus = max(0.0, 0.25 - idx * 0.01)
        session_bonus = 0.2 if (session_id and mem.session_id == session_id) else 0.0
        total = sim * 0.5 + mem.importance * 0.25 + recency_bonus + session_bonus
        scored.append((total, mem))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "id": m.id,
            "memory_type": m.memory_type,
            "content": m.content,
            "importance": m.importance,
            "relevance_score": round(score, 3),
            "metadata": m.metadata_json,
        }
        for score, m in scored[:limit]
    ]
