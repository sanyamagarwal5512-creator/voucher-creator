import os
import sqlite3
import uuid
import shutil
from typing import Optional, List

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, Header, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("VOUCHER_DATA_DIR", os.path.join(BASE_DIR, "data"))
IMAGES_DIR = os.path.join(DATA_DIR, "hotel_images")
DB_PATH = os.path.join(DATA_DIR, "voucher_app.db")
API_KEY = os.environ.get("VOUCHER_API_KEY")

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
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS hotels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                address TEXT,
                contact TEXT,
                email TEXT,
                map_link TEXT,
                image_path TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS room_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hotel_id INTEGER NOT NULL,
                room_type TEXT NOT NULL,
                meal_plan TEXT NOT NULL,
                cancellation_policy TEXT,
                inclusions TEXT,
                UNIQUE(hotel_id, room_type, meal_plan),
                FOREIGN KEY(hotel_id) REFERENCES hotels(id) ON DELETE CASCADE
            )
            """
        )
        conn.commit()


def _save_upload(file: UploadFile) -> str:
    if not file:
        return ""
    ext = os.path.splitext(file.filename or "")[1].lower() or ".jpg"
    dest_name = f"hotel_{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(IMAGES_DIR, dest_name)
    with open(dest_path, "wb") as out:
        shutil.copyfileobj(file.file, out)
    return dest_name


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
        rows = conn.execute("SELECT id, name FROM hotels ORDER BY name").fetchall()
    return [{"id": row["id"], "name": row["name"]} for row in rows]


@app.get("/hotels/{hotel_id}", dependencies=[Depends(require_api_key)])
def get_hotel(hotel_id: int, request: Request):
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM hotels WHERE id = ?", (hotel_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Hotel not found")
    return {
        "id": row["id"],
        "name": row["name"],
        "address": row["address"],
        "contact": row["contact"],
        "email": row["email"],
        "map_link": row["map_link"],
        "image_path": row["image_path"],
        "image_url": _make_image_url(request, row["image_path"]),
    }


@app.post("/hotels", dependencies=[Depends(require_api_key)])
async def create_hotel(
    request: Request,
    name: str = Form(...),
    address: str = Form("") ,
    contact: str = Form(""),
    email: str = Form(""),
    map_link: str = Form(""),
    image: Optional[UploadFile] = File(None),
):
    image_path = _save_upload(image) if image else ""
    with _get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO hotels (name, address, contact, email, map_link, image_path)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, address, contact, email, map_link, image_path),
        )
        conn.commit()
        hotel_id = cur.lastrowid
    return {"id": hotel_id, "image_url": _make_image_url(request, image_path)}


@app.put("/hotels/{hotel_id}", dependencies=[Depends(require_api_key)])
async def update_hotel(
    hotel_id: int,
    request: Request,
    name: str = Form(...),
    address: str = Form("") ,
    contact: str = Form(""),
    email: str = Form(""),
    map_link: str = Form(""),
    image: Optional[UploadFile] = File(None),
):
    with _get_conn() as conn:
        existing = conn.execute("SELECT * FROM hotels WHERE id = ?", (hotel_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Hotel not found")
        image_path = existing["image_path"]
        if image:
            image_path = _save_upload(image)
        conn.execute(
            """
            UPDATE hotels
            SET name = ?, address = ?, contact = ?, email = ?, map_link = ?, image_path = ?
            WHERE id = ?
            """,
            (name, address, contact, email, map_link, image_path, hotel_id),
        )
        conn.commit()
    return {"id": hotel_id, "image_url": _make_image_url(request, image_path)}


@app.delete("/hotels/{hotel_id}", dependencies=[Depends(require_api_key)])
def delete_hotel(hotel_id: int):
    with _get_conn() as conn:
        conn.execute("DELETE FROM hotels WHERE id = ?", (hotel_id,))
        conn.commit()
    return {"status": "deleted"}


@app.get("/hotels/{hotel_id}/room-plans", dependencies=[Depends(require_api_key)])
def list_room_plans(hotel_id: int):
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, room_type, meal_plan, cancellation_policy, inclusions
            FROM room_plans
            WHERE hotel_id = ?
            ORDER BY room_type, meal_plan
            """,
            (hotel_id,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "room_type": row["room_type"],
            "meal_plan": row["meal_plan"],
            "cancellation_policy": row["cancellation_policy"],
            "inclusions": row["inclusions"],
        }
        for row in rows
    ]


@app.get("/hotels/{hotel_id}/room-types", dependencies=[Depends(require_api_key)])
def room_types(hotel_id: int):
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT room_type FROM room_plans WHERE hotel_id = ? ORDER BY room_type",
            (hotel_id,),
        ).fetchall()
    return [row["room_type"] for row in rows]


@app.get("/hotels/{hotel_id}/meal-plans", dependencies=[Depends(require_api_key)])
def meal_plans(hotel_id: int, room_type: str):
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT meal_plan FROM room_plans
            WHERE hotel_id = ? AND room_type = ?
            ORDER BY meal_plan
            """,
            (hotel_id, room_type),
        ).fetchall()
    return [row["meal_plan"] for row in rows]


@app.get("/hotels/{hotel_id}/room-plans/lookup", dependencies=[Depends(require_api_key)])
def lookup_room_plan(hotel_id: int, room_type: str, meal_plan: str):
    with _get_conn() as conn:
        row = conn.execute(
            """
            SELECT cancellation_policy, inclusions
            FROM room_plans
            WHERE hotel_id = ? AND room_type = ? AND meal_plan = ?
            """,
            (hotel_id, room_type, meal_plan),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Room plan not found")
    return {
        "cancellation_policy": row["cancellation_policy"],
        "inclusions": row["inclusions"],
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
        conn.execute(
            """
            INSERT OR REPLACE INTO room_plans
            (hotel_id, room_type, meal_plan, cancellation_policy, inclusions)
            VALUES (?, ?, ?, ?, ?)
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
        conn.execute(
            """
            UPDATE room_plans
            SET room_type = ?, meal_plan = ?, cancellation_policy = ?, inclusions = ?
            WHERE id = ?
            """,
            (room_type, meal_plan, cancellation_policy, inclusions, plan_id),
        )
        conn.commit()
    return {"status": "updated"}


@app.delete("/room-plans/{plan_id}", dependencies=[Depends(require_api_key)])
def delete_room_plan(plan_id: int):
    with _get_conn() as conn:
        conn.execute("DELETE FROM room_plans WHERE id = ?", (plan_id,))
        conn.commit()
    return {"status": "deleted"}
