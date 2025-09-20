import os
from typing import Any, Dict, List

from app.db.client import pool


def _get_gemini_embeddings():
    # Gemini embeddings via google-generativeai
    import google.generativeai as genai
    genai.configure(api_key=os.getenv("GOOGLE_API_KEY", ""))
    # text-embedding-004 returns 768-d vectors
    model = genai.GenerativeModel("text-embedding-004")
    return model


def upsert_place_embeddings(items: List[Dict[str, Any]]):
    emb_model = _get_gemini_embeddings()
    texts = []
    metas = []
    for it in items:
        name = it.get("title") or it.get("name") or ""
        desc = it.get("snippet") or it.get("description") or ""
        if not name and not desc:
            continue
        texts.append(f"{name}. {desc}".strip())
        metas.append(it)
    if not texts:
        return
    # Batch embed
    vectors = []
    for t in texts:
        resp = emb_model.embed_content(t)
        vectors.append(resp["embedding"])  # list[float]
    with pool.connection() as conn:
        with conn.cursor() as cur:
            for vec, meta in zip(vectors, metas):
                cur.execute(
                    """
                    insert into place_embeddings(place_id, name, description, rating, lat, lon, embedding, metadata)
                    values (%s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                    """,
                    (
                        meta.get("place_id"),
                        meta.get("title") or meta.get("name"),
                        meta.get("snippet") or meta.get("description"),
                        meta.get("rating"),
                        (meta.get("coords") or {}).get("lat"),
                        (meta.get("coords") or {}).get("lng") or (meta.get("coords") or {}).get("lon"),
                        vec,
                        meta,
                    ),
                )


def similarity_search(query: str, k: int = 10) -> List[Dict[str, Any]]:
    emb_model = _get_gemini_embeddings()
    vec = emb_model.embed_content(query)["embedding"]
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                select name, description, rating, lat, lon, metadata
                from place_embeddings
                order by embedding <-> %s
                limit %s
                """,
                (vec, k),
            )
            rows = cur.fetchall() or []
            out = []
            for name, desc, rating, lat, lon, metadata in rows:
                item = metadata or {}
                item.setdefault("title", name)
                item.setdefault("snippet", desc)
                item.setdefault("rating", rating)
                item.setdefault("coords", {"lat": lat, "lon": lon})
                out.append(item)
            return out


