from db_config import get_connection
from typing import Optional, Sequence, Any, Dict, Union, List, Tuple


def execute_transaction(queries_with_params: List[Tuple[str, Sequence[Any]]]) -> bool:
    """Executes multiple queries within a single transaction."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        for query, params in queries_with_params:
            cur.execute(query, params)
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def execute_query(
    query: str,
    params: Optional[Sequence[Any]] = None,
    fetch: bool = False,
    many: bool = False,
) -> Union[List[Dict], int, None]:
    """Execute a query and return list of dicts if fetch=True, or lastrowid."""
    conn = get_connection()
    conn.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    cur = conn.cursor()

    if params is None:
        params = ()

    if many:
        cur.executemany(query, params)
    else:
        cur.execute(query, params)

    rows = cur.fetchall() if fetch else None
    last_id = cur.lastrowid

    conn.commit()
    conn.close()

    if fetch:
        return rows
    return last_id


def fetch_one(query: str, params: Optional[Sequence[Any]] = None) -> Optional[Dict]:
    rows = execute_query(query, params=params, fetch=True)
    return rows[0] if rows else None


def fetch_all(
    query: str,
    params: Optional[Sequence[Any]] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[Dict]:
    modified_query = query
    modified_params = list(params) if params is not None else []

    if limit is not None:
        modified_query += " LIMIT ?"
        modified_params.append(limit)
        if offset is not None:
            modified_query += " OFFSET ?"
            modified_params.append(offset)
    elif offset is not None:
        modified_query += " LIMIT -1 OFFSET ?"
        modified_params.append(offset)

    rows = execute_query(modified_query, params=modified_params, fetch=True)
    return rows if rows else []
