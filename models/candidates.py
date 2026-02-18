import sqlite3
from db_config import get_connection

def add_candidate(candidate_name, contact, email, location, experience_years, notice_period_days, ctc, ectc):
    """Adds a new candidate to the database."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO candidates (
                candidate_name, contact, email, location, experience_years, 
                notice_period_days, ctc, ectc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (candidate_name, contact, email, location, experience_years, 
              notice_period_days, ctc, ectc))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return {"error": "A candidate with this email already exists."}
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()

def get_candidates(search_query=None, limit=None, offset=None):
    """Fetches candidate records from the database, with optional search and pagination."""
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM candidates"
    params = []
    if search_query:
        query += " WHERE candidate_name LIKE ? OR email LIKE ? OR location LIKE ?"
        search_param = f"%{search_query}%"
        params.extend([search_param, search_param, search_param])
    
    query += " ORDER BY created_at DESC" # Order by creation date newest first

    if limit is not None and offset is not None:
        query += f" LIMIT ? OFFSET ?"
        params.extend([limit, offset])

    try:
        cursor.execute(query, tuple(params))
        candidates = cursor.fetchall()
        return candidates
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()

def get_candidate_by_id(candidate_id):
    """Fetches a single candidate record by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,))
        candidate = cursor.fetchone()
        return candidate
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()

def update_candidate(candidate_id, candidate_name, contact, email, location, experience_years, notice_period_days, ctc, ectc):
    """Updates an existing candidate's information."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE candidates SET
                candidate_name = ?, contact = ?, email = ?, location = ?, 
                experience_years = ?, notice_period_days = ?, ctc = ?, ectc = ?,
                updated_at = datetime('now','localtime')
            WHERE id = ?
        """, (candidate_name, contact, email, location, experience_years, 
              notice_period_days, ctc, ectc, candidate_id))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return {"error": "A candidate with this email already exists."}
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()

def delete_candidate(candidate_id):
    """Deletes a candidate record from the database."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
        conn.commit()
        return True
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()

def count_candidates(search_query=None):
    """Counts the total number of candidate records, with optional search filter."""
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT COUNT(*) FROM candidates"
    params = []
    if search_query:
        query += " WHERE candidate_name LIKE ? OR email LIKE ? OR location LIKE ?"
        search_param = f"%{search_query}%"
        params.extend([search_param, search_param, search_param])
    try:
        cursor.execute(query, tuple(params))
        count = cursor.fetchone()[0]
        return count
    except Exception as e:
        return {"error": str(e)}
    finally:
        conn.close()