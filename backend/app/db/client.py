import os
from typing import Any, Dict, List, Optional, Tuple
import bcrypt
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


def create_user(email: str, password: str) -> str:
    """Create a new user with the given email and password."""
    # Hash the password with bcrypt
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    password_hash = bcrypt.hashpw(password_bytes, salt).decode('utf-8')
    
    with pool.connection() as conn:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    """
                    INSERT INTO app_users (email, password_hash)
                    VALUES (%s, %s)
                    RETURNING id
                    """,
                    (email, password_hash)
                )
                user_id = cur.fetchone()[0]
                conn.commit()
                return str(user_id)
            except psycopg.errors.UniqueViolation:
                conn.rollback()
                raise ValueError("Email already exists")


def verify_user(email: str, password: str) -> Optional[str]:
    """Verify user credentials and return user ID if valid."""
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, password_hash
                FROM app_users
                WHERE email = %s
                """,
                (email,)
            )
            result = cur.fetchone()
            if not result:
                return None
            
            user_id, stored_hash = result
            password_bytes = password.encode('utf-8')
            stored_hash_bytes = stored_hash.encode('utf-8')
            
            if bcrypt.checkpw(password_bytes, stored_hash_bytes):
                # Update last login time
                cur.execute(
                    """
                    UPDATE app_users
                    SET created_at = NOW()
                    WHERE id = %s
                    """,
                    (user_id,)
                )
                conn.commit()
                return str(user_id)
            return None


def get_user_itineraries(user_id: str) -> List[Dict[str, Any]]:
    """Get all itineraries for a specific user."""
    with pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, destination, start_date, end_date, summary, json_data, created_at
                FROM itineraries
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,)
            )
            results = []
            for row in cur.fetchall():
                results.append({
                    "id": str(row[0]),
                    "destination": row[1],
                    "start_date": row[2].isoformat(),
                    "end_date": row[3].isoformat(),
                    "summary": row[4],
                    "details": row[5],
                    "created_at": row[6].isoformat()
                })
            return results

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


