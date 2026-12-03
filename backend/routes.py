# endpoints
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from backend.auth import verify_api_key
from backend.database import get_connection
from backend.schema import URLRequest
from backend.utils import generate_short_code

router = APIRouter()


def _build_base_url(http_request: Request) -> str:
    return str(http_request.base_url).rstrip("/")


# Create shortened URL (protected by API key)
@router.post("/shorten")
def shorten_url(
    request: URLRequest,
    http_request: Request,
    _: str = Depends(verify_api_key),
):
    original_url = str(request.original_url)
    base_url = _build_base_url(http_request)

    connection = get_connection()
    cursor = connection.cursor()
    try:
        qry = """
            INSERT INTO urls (original_url, short_code, expires_at)
            VALUES (%s, %s, %s);
        """

        if request.custom_code:
            short_code = request.custom_code
            try:
                cursor.execute(qry, (original_url, short_code, request.expires_at))
                connection.commit()
            except Exception as error:
                connection.rollback()
                if getattr(error, "errno", None) == 1062:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Custom short code '{short_code}' is already in use.",
                    )
                raise
        else:
            for _ in range(5):
                short_code = generate_short_code()
                try:
                    cursor.execute(qry, (original_url, short_code, request.expires_at))
                    connection.commit()
                    break
                except Exception as error:
                    connection.rollback()
                    if getattr(error, "errno", None) == 1062:
                        continue
                    raise
            else:
                raise HTTPException(
                    status_code=500, detail="Could not generate a unique short code"
                )

        return {
            "original_url": original_url,
            "short_code": short_code,
            "short_url": f"{base_url}/{short_code}",
            "expires_at": request.expires_at,
        }
    finally:
        cursor.close()
        connection.close()


# Analytics summary & aggregation
@router.get("/analytics")
def get_analytics():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        summary_qry = """
            SELECT
                COUNT(*) AS total_urls,
                COALESCE(SUM(clicks), 0) AS total_clicks,
                COALESCE(SUM(CASE WHEN expires_at IS NULL OR expires_at > NOW() THEN 1 ELSE 0 END), 0) AS active_urls,
                COALESCE(SUM(CASE WHEN expires_at IS NOT NULL AND expires_at <= NOW() THEN 1 ELSE 0 END), 0) AS expired_urls,
                MAX(last_accessed_at) AS latest_access
            FROM urls;
        """
        cursor.execute(summary_qry)
        summary = cursor.fetchone()

        daily_qry = """
            SELECT
                DATE(created_at) AS date,
                COUNT(*) AS urls_created,
                COALESCE(SUM(clicks), 0) AS total_clicks
            FROM urls
            GROUP BY DATE(created_at)
            ORDER BY DATE(created_at) DESC
            LIMIT 14;
        """
        cursor.execute(daily_qry)
        daily_stats = cursor.fetchall()

        top_qry = """
            SELECT
                short_code,
                original_url,
                clicks,
                created_at,
                last_accessed_at,
                expires_at,
                (expires_at IS NOT NULL AND expires_at <= NOW()) AS is_expired
            FROM urls
            ORDER BY clicks DESC, created_at DESC
            LIMIT 5;
        """
        cursor.execute(top_qry)
        top_urls = cursor.fetchall()

        return {
            "summary": summary,
            "daily_stats": daily_stats,
            "top_urls": top_urls,
        }
    finally:
        cursor.close()
        connection.close()


# List all shortened URLs
@router.get("/urls")
def get_all_urls():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        qry = """
            SELECT
                id,
                original_url,
                short_code,
                created_at,
                clicks,
                expires_at,
                last_accessed_at,
                (expires_at IS NOT NULL AND expires_at <= NOW()) AS is_expired
            FROM urls
            ORDER BY created_at DESC;
        """
        cursor.execute(qry)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


# Get URL details
@router.get("/urls/{short_code}")
def get_url_details(short_code: str):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        qry = """
            SELECT
                id,
                original_url,
                short_code,
                created_at,
                clicks,
                expires_at,
                last_accessed_at,
                (expires_at IS NOT NULL AND expires_at <= NOW()) AS is_expired
            FROM urls
            WHERE short_code = %s;
        """
        cursor.execute(qry, (short_code,))
        result = cursor.fetchone()

        if not result:
            raise HTTPException(status_code=404, detail="URL not found")
        return result
    finally:
        cursor.close()
        connection.close()


# Delete a URL (protected by API key)
@router.delete("/urls/{short_code}")
def delete_url(short_code: str, _: str = Depends(verify_api_key)):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        qry = """
            DELETE FROM urls
            WHERE short_code = %s;
        """
        cursor.execute(qry, (short_code,))

        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="URL not found")

        connection.commit()

        return {
            "message": "URL deleted successfully",
            "short_code": short_code,
        }
    except HTTPException:
        raise
    except Exception as error:
        connection.rollback()
        print("DELETE ERROR:", repr(error))
        raise HTTPException(status_code=500, detail="Failed to delete URL")
    finally:
        cursor.close()
        connection.close()


# Redirect to original URL
@router.get("/{short_code}")
def redirect_url(short_code: str):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        qry = """
            SELECT
                original_url,
                expires_at,
                (expires_at IS NOT NULL AND expires_at <= NOW()) AS is_expired
            FROM urls
            WHERE short_code = %s;
        """
        cursor.execute(qry, (short_code,))
        result = cursor.fetchone()

        if not result:
            raise HTTPException(status_code=404, detail="Short URL not found")

        if result["is_expired"]:
            raise HTTPException(status_code=410, detail="This short URL has expired")

        update_qry = """
            UPDATE urls
            SET clicks = clicks + 1,
                last_accessed_at = NOW()
            WHERE short_code = %s;
        """
        cursor.execute(update_qry, (short_code,))
        connection.commit()
        return RedirectResponse(url=result["original_url"], status_code=307)
    finally:
        cursor.close()
        connection.close()
