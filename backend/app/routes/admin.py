from typing import List, Dict
from fastapi import APIRouter, Depends, Header, HTTPException
from app.db.client import pool


router = APIRouter()


def require_admin(authorization: str = Header(None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    # TODO: validate roles from Supabase. Placeholder returns token.
    return authorization.split(" ", 1)[1]


@router.get("/search/cache", response_model=List[Dict])
def list_cache(_: str = Depends(require_admin)):
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("select id, query, category, created_at, ttl_seconds from search_cache order by created_at desc limit 100")
            rows = cur.fetchall() or []
            return [
                {
                    "id": r[0],
                    "query": r[1],
                    "category": r[2],
                    "created_at": r[3].isoformat() if r[3] else None,
                    "ttl_seconds": r[4],
                }
                for r in rows
            ]


