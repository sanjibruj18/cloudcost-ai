"""Dependencies shared by the endpoints."""
import threading

from fastapi import HTTPException, Request
from pymongo.database import Database

from backend.app.db.mongo import DatabaseNotConfigured, create_client, ensure_indexes, get_database

_lock = threading.Lock()


def get_db(request: Request) -> Database:
    """The application's database. Connects on first use.

    Returns HTTP 503 if MONGODB_URI is not configured. Connection problems raise a
    pymongo error, which main.py turns into HTTP 503 as well.
    """
    state = request.app.state
    with _lock:
        if getattr(state, "db", None) is None:
            try:
                client = create_client(state.settings)
            except DatabaseNotConfigured as exc:
                raise HTTPException(status_code=503, detail=str(exc))
            db = get_database(client, state.settings)
            try:
                ensure_indexes(db)      # also proves the connection works
            except Exception:
                client.close()
                raise
            state.mongo_client = client
            state.db = db
    return state.db