import os
from typing import Any, Dict, Optional

import psycopg
from psycopg_pool import ConnectionPool


DB_URL = os.getenv("SUPABASE_DB_URL", "postgresql://postgres:postgres@localhost:54322/postgres")

pool: ConnectionPool = ConnectionPool(conninfo=DB_URL, max_size=10)


def fetch_search_cache(query: str, category: str) -> Optional[Dict[str, Any]]:
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                select response, extract(epoch from (created_at + make_interval(secs=>ttl_seconds) - now())) as ttl_left
                from search_cache
                where query=%s and category=%s
                order by created_at desc
                limit 1
                """,
                (query, category),
            )
            row = cur.fetchone()
            if not row:
                return None
            response, ttl_left = row
            if ttl_left is not None and ttl_left <= 0:
                return None
            return {"response": response}


def upsert_search_cache(query: str, category: str, response: Dict[str, Any], ttl_seconds: int) -> None:
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                insert into search_cache(query, category, response, ttl_seconds)
                values (%s, %s, %s::jsonb, %s)
                """,
                (query, category, psycopg.types.json.Json(response), ttl_seconds),
            )


def save_itinerary(user_id: Optional[str], destination: str, start: str, end: str, summary: str, json_data: Dict[str, Any]) -> str:
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                insert into itineraries(user_id, destination, start_date, end_date, summary, json_data)
                values (%s, %s, %s, %s, %s, %s::jsonb)
                returning id::text
                """,
                (user_id, destination, start, end, summary, psycopg.types.json.Json(json_data)),
            )
            return cur.fetchone()[0]


def get_itinerary(itinerary_id: str) -> Optional[Dict[str, Any]]:
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "select id::text, destination, start_date::text, end_date::text, summary, json_data from itineraries where id=%s",
                (itinerary_id,),
            )
            row = cur.fetchone()
            if not row:
                return None
            id_, destination, start, end, summary, json_data = row
            return {
                "id": id_,
                "destination": destination,
                "start_date": start,
                "end_date": end,
                "summary": summary,
                "json_data": json_data,
            }


