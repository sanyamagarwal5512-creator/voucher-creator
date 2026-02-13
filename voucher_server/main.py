import os
import uuid
import shutil
from typing import Optional

import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, Header, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import cloudinary
import cloudinary.uploader

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("VOUCHER_DATA_DIR", os.path.join(BASE_DIR, "data"))
IMAGES_DIR = os.path.join(DATA_DIR, "hotel_images")
DB_URL = os.environ.get("DATABASE_URL") or os.environ.get("SUPABASE_DB_URL")
API_KEY = os.environ.get("VOUCHER_API_KEY")

CLOUDINARY_CLOUD_NAME = os.environ.get("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = os.environ.get("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = os.environ.get("CLOUDINARY_API_SECRET")
CLOUDINARY_ENABLED = bool(CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET)

if CLOUDINARY_ENABLED:
    cloudinary.config(
        cloud_name=CLOUDINARY_CLOUD_NAME,
        api_key=CLOUDINARY_API_KEY,
        api_secret=CLOUDINARY_API_SECRET,
        secure=True,
    )

app = FastAPI(title="Voucher Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def require_api_key(x_api_key: Optional[str] = Header(None)):
    if not API_KEY:
        raise HTTPException(status_code=500, detail="Server not configured with API key")
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")


def _get_conn():
    if not DB_URL:
        raise HTTPException(status_code=500, detail="DATABASE_URL is not configured")
    return psycopg2.connect(DB_URL, cursor_factory=RealDictCursor)


def init_db():
    if not DB_URL:
        return
    os.makedirs(IMAGES_DIR, exist_ok=True)
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS hotels (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    address TEXT,
                    contact TEXT,
                    email TEXT,
                    map_link TEXT,
                    image_url TEXT,
                    image_path TEXT
                );
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS room_plans (
                    id SERIAL PRIMARY KEY,
                    hotel_id INTEGER NOT NULL REFERENCES hotels(id) ON DELETE CASCADE,
                    room_type TEXT NOT NULL,
                    meal_plan TEXT NOT NULL,
                    cancellation_policy TEXT,
                    inclusions TEXT,
                    UNIQUE(hotel_id, room_type, meal_plan)
                );
                """
            )
        conn.commit()


def _save_upload(file: UploadFile) -> dict:
    if not file:
        return {"image_url": "", "image_path": ""}
    if CLOUDINARY_ENABLED:
        result = cloudinary.uploader.upload(file.file, folder="voucher_hotels")
        return {"image_url": result.get("secure_url", ""), "image_path": ""}
    os.makedirs(IMAGES_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    dest_name = f"hotel_{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(IMAGES_DIR, dest_name)
    with open(dest_path, "wb") as out:
        shutil.copyfileobj(file.file, out)
    return {"image_url": "", "image_path": dest_name}


def _make_image_url(request: Request, image_path: Optional[str]) -> str:
    if not image_path:
        return ""
    base = str(request.base_url).rstrip("/")
    return f"{base}/images/{image_path}"


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/images/{filename}")
def get_image(filename: str):
    path = os.path.join(IMAGES_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(path)


@app.get("/hotels", dependencies=[Depends(require_api_key)])
def list_hotels():
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name FROM hotels ORDER BY name")
            rows = cur.fetchall()
    return [{"id": row["id"], "name": row["name"]} for row in rows]


@app.get("/hotels/{hotel_id}", dependencies=[Depends(require_api_key)])
def get_hotel(hotel_id: int, request: Request):
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM hotels WHERE id = %s", (hotel_id,))
            row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Hotel not found")
    image_url = row.get("image_url") or _make_image_url(request, row.get("image_path"))
    return {
        "id": row["id"],
        "name": row["name"],
        "address": row.get("address"),
        "contact": row.get("contact"),
        "email": row.get("email"),
        "map_link": row.get("map_link"),
        "image_path": row.get("image_path") or "",
        "image_url": image_url or "",
    }


@app.post("/hotels", dependencies=[Depends(require_api_key)])
async def create_hotel(
    request: Request,
    name: str = Form(...),
    address: str = Form(""),
    contact: str = Form(""),
    email: str = Form(""),
    map_link: str = Form(""),
    image: Optional[UploadFile] = File(None),
):
    image_info = _save_upload(image) if image else {"image_url": "", "image_path": ""}
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO hotels (name, address, contact, email, map_link, image_url, image_path)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    name,
                    address,
                    contact,
                    email,
                    map_link,
                    image_info.get("image_url", ""),
                    image_info.get("image_path", ""),
                ),
            )
            hotel_id = cur.fetchone()["id"]
        conn.commit()
    image_url = image_info.get("image_url") or _make_image_url(request, image_info.get("image_path"))
    return {"id": hotel_id, "image_url": image_url}


@app.put("/hotels/{hotel_id}", dependencies=[Depends(require_api_key)])
async def update_hotel(
    hotel_id: int,
    request: Request,
    name: str = Form(...),
    address: str = Form(""),
    contact: str = Form(""),
    email: str = Form(""),
    map_link: str = Form(""),
    image: Optional[UploadFile] = File(None),
):
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM hotels WHERE id = %s", (hotel_id,))
            existing = cur.fetchone()
            if not existing:
                raise HTTPException(status_code=404, detail="Hotel not found")
            image_url = existing.get("image_url", "")
            image_path = existing.get("image_path", "")
            if image:
                image_info = _save_upload(image)
                image_url = image_info.get("image_url", "")
                image_path = image_info.get("image_path", "")
            cur.execute(
                """
                UPDATE hotels
                SET name = %s, address = %s, contact = %s, email = %s, map_link = %s,
                    image_url = %s, image_path = %s
                WHERE id = %s
                """,
                (name, address, contact, email, map_link, image_url, image_path, hotel_id),
            )
        conn.commit()
    image_url = image_url or _make_image_url(request, image_path)
    return {"id": hotel_id, "image_url": image_url}


@app.delete("/hotels/{hotel_id}", dependencies=[Depends(require_api_key)])
def delete_hotel(hotel_id: int):
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM hotels WHERE id = %s", (hotel_id,))
        conn.commit()
    return {"status": "deleted"}


@app.get("/hotels/{hotel_id}/room-plans", dependencies=[Depends(require_api_key)])
def list_room_plans(hotel_id: int):
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, room_type, meal_plan, cancellation_policy, inclusions
                FROM room_plans
                WHERE hotel_id = %s
                ORDER BY room_type, meal_plan
                """,
                (hotel_id,),
            )
            rows = cur.fetchall()
    return [
        {
            "id": row["id"],
            "room_type": row["room_type"],
            "meal_plan": row["meal_plan"],
            "cancellation_policy": row.get("cancellation_policy"),
            "inclusions": row.get("inclusions"),
        }
        for row in rows
    ]


@app.get("/hotels/{hotel_id}/room-types", dependencies=[Depends(require_api_key)])
def room_types(hotel_id: int):
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT room_type FROM room_plans WHERE hotel_id = %s ORDER BY room_type",
                (hotel_id,),
            )
            rows = cur.fetchall()
    return [row["room_type"] for row in rows]


@app.get("/hotels/{hotel_id}/meal-plans", dependencies=[Depends(require_api_key)])
def meal_plans(hotel_id: int, room_type: str):
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT meal_plan FROM room_plans
                WHERE hotel_id = %s AND room_type = %s
                ORDER BY meal_plan
                """,
                (hotel_id, room_type),
            )
            rows = cur.fetchall()
    return [row["meal_plan"] for row in rows]


@app.get("/hotels/{hotel_id}/room-plans/lookup", dependencies=[Depends(require_api_key)])
def lookup_room_plan(hotel_id: int, room_type: str, meal_plan: str):
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT cancellation_policy, inclusions
                FROM room_plans
                WHERE hotel_id = %s AND room_type = %s AND meal_plan = %s
                """,
                (hotel_id, room_type, meal_plan),
            )
            row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Room plan not found")
    return {
        "cancellation_policy": row.get("cancellation_policy"),
        "inclusions": row.get("inclusions"),
    }


@app.post("/hotels/{hotel_id}/room-plans", dependencies=[Depends(require_api_key)])
def create_room_plan(hotel_id: int, payload: dict):
    room_type = payload.get("room_type")
    meal_plan = payload.get("meal_plan")
    if not room_type or not meal_plan:
        raise HTTPException(status_code=400, detail="room_type and meal_plan are required")
    cancellation_policy = payload.get("cancellation_policy", "")
    inclusions = payload.get("inclusions", "")
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO room_plans (hotel_id, room_type, meal_plan, cancellation_policy, inclusions)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (hotel_id, room_type, meal_plan)
                DO UPDATE SET cancellation_policy = EXCLUDED.cancellation_policy,
                              inclusions = EXCLUDED.inclusions
                """,
                (hotel_id, room_type, meal_plan, cancellation_policy, inclusions),
            )
        conn.commit()
    return {"status": "saved"}


@app.put("/room-plans/{plan_id}", dependencies=[Depends(require_api_key)])
def update_room_plan(plan_id: int, payload: dict):
    room_type = payload.get("room_type")
    meal_plan = payload.get("meal_plan")
    if not room_type or not meal_plan:
        raise HTTPException(status_code=400, detail="room_type and meal_plan are required")
    cancellation_policy = payload.get("cancellation_policy", "")
    inclusions = payload.get("inclusions", "")
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE room_plans
                SET room_type = %s, meal_plan = %s, cancellation_policy = %s, inclusions = %s
                WHERE id = %s
                """,
                (room_type, meal_plan, cancellation_policy, inclusions, plan_id),
            )
        conn.commit()
    return {"status": "updated"}


@app.delete("/room-plans/{plan_id}", dependencies=[Depends(require_api_key)])
def delete_room_plan(plan_id: int):
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM room_plans WHERE id = %s", (plan_id,))
        conn.commit()
    return {"status": "deleted"}
