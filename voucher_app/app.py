import os
import sqlite3
import shutil
import uuid
import json
import hashlib
import urllib.parse
import random
import string
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from xml.sax.saxutils import escape

try:
    import requests
except Exception as exc:  # pragma: no cover
    raise SystemExit("Missing dependency 'requests'. Install it with: pip install requests") from exc

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_RIGHT
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable
    from reportlab.lib.utils import ImageReader
except Exception as exc:  # pragma: no cover
    raise SystemExit("Missing dependency 'reportlab'. Install it with: pip install reportlab") from exc

APP_TITLE = "Hotel Booking Voucher Creator"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
IMAGES_DIR = os.path.join(DATA_DIR, "hotel_images")
CACHE_DIR = os.path.join(DATA_DIR, "cache")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
DB_PATH = os.path.join(DATA_DIR, "voucher_app.db")

SAMPLE_DATA = {
    "logo_path": "/Users/sanyam5512/Documents/THE GITCO LOGO.png",
    "booking_date": "Feb 10, 2026",
    "booking_id": "",
    "booking_status": "BOOKING CONFIRMED",
    "hotel_confirmation_number": "98993523",
    "hotel_image_path": "",
    "hotel_map_link": "",
    "booking_source": "",
    "agent_name": "",
    "agent_contact": "",
    "agent_email": "",
    "company_name": "BIGBASH PROJECTS PRIVATE LIMITED",
    "company_address": "A 1302, Proxima Residences, Mittal",
    "company_contact": "7744905480",
    "company_email": "sanyam.agarwal@thegitco.com",
    "primary_guest": "Nitish Thakkar",
    "guest_details": "Nitish Thakkar (Primary Guest)",
    "extra_guests": "",
    "room_type": "Room, 2 Twin Beds, City View",
    "meal_plan": "Room Only",
    "adults": "1",
    "children": "0",
    "inclusions": "Free high-speed internet\nFree self parking",
    "check_in": "03:00 PM Tue, 10 Feb 2026",
    "check_out": "12:00 PM Wed, 11 Feb 2026",
    "nights": "1",
    "rooms": "1",
    "hotel_name": "Courtyard by Marriott Raipur",
    "hotel_address": "NH-6, Labhandi Opposite Indira Gandhi Agriculture University, 492012, Raipur, Chhattisgarh, IN",
    "hotel_contact": "91-771-4330000, 91-771-4330000 (Landline)",
    "hotel_email": "cy.rprcy.accounts.receivable@courtyard.com, cy.rprcy.reservations.raipur@courtyard.com, dm.raipur@courtyard.com",
    "currency": "INR",
    "show_price": "No",
    "total_amount": "10491",
    "cancellation_policy": (
        "This is a non-refundable and non-amendable tariff. Cancellations or no-shows will be subject to a hotel fee "
        "equal to 100% of the booking amount. Cancellations are only allowed before check-in."
    ),
    "important_info": (
        "Primary guest should be at least 18 years of age. Unmarried couples allowed. Pets are not allowed."
    ),
    "special_requests": "",
}


class ApiClient:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = (base_url or "").strip().rstrip("/")
        self.api_key = (api_key or "").strip()

    @property
    def enabled(self) -> bool:
        return bool(self.base_url)

    def _headers(self):
        headers = {}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        return headers

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def test(self):
        resp = requests.get(self._url("/health"), timeout=10)
        resp.raise_for_status()
        return resp.json()

    def list_hotels(self):
        resp = requests.get(self._url("/hotels"), headers=self._headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()

    def get_hotel(self, hotel_id: int):
        resp = requests.get(self._url(f"/hotels/{hotel_id}"), headers=self._headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()

    def create_hotel(self, data: dict):
        files = {}
        image_path = data.get("image_path")
        if image_path and os.path.exists(image_path):
            files["image"] = open(image_path, "rb")
        try:
            resp = requests.post(
                self._url("/hotels"),
                headers=self._headers(),
                data={
                    "name": data.get("name", ""),
                    "address": data.get("address", ""),
                    "contact": data.get("contact", ""),
                    "email": data.get("email", ""),
                    "map_link": data.get("map_link", ""),
                },
                files=files or None,
                timeout=20,
            )
            resp.raise_for_status()
            return resp.json()
        finally:
            for file in files.values():
                file.close()

    def update_hotel(self, hotel_id: int, data: dict):
        files = {}
        image_path = data.get("image_path")
        if image_path and os.path.exists(image_path):
            files["image"] = open(image_path, "rb")
        try:
            resp = requests.put(
                self._url(f"/hotels/{hotel_id}"),
                headers=self._headers(),
                data={
                    "name": data.get("name", ""),
                    "address": data.get("address", ""),
                    "contact": data.get("contact", ""),
                    "email": data.get("email", ""),
                    "map_link": data.get("map_link", ""),
                },
                files=files or None,
                timeout=20,
            )
            resp.raise_for_status()
            return resp.json()
        finally:
            for file in files.values():
                file.close()

    def delete_hotel(self, hotel_id: int):
        resp = requests.delete(self._url(f"/hotels/{hotel_id}"), headers=self._headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()

    def list_room_plans(self, hotel_id: int):
        resp = requests.get(self._url(f"/hotels/{hotel_id}/room-plans"), headers=self._headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()

    def room_types(self, hotel_id: int):
        resp = requests.get(self._url(f"/hotels/{hotel_id}/room-types"), headers=self._headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()

    def meal_plans(self, hotel_id: int, room_type: str):
        resp = requests.get(
            self._url(f"/hotels/{hotel_id}/meal-plans"),
            headers=self._headers(),
            params={"room_type": room_type},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    def lookup_room_plan(self, hotel_id: int, room_type: str, meal_plan: str):
        resp = requests.get(
            self._url(f"/hotels/{hotel_id}/room-plans/lookup"),
            headers=self._headers(),
            params={"room_type": room_type, "meal_plan": meal_plan},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    def create_room_plan(self, hotel_id: int, data: dict):
        resp = requests.post(
            self._url(f"/hotels/{hotel_id}/room-plans"),
            headers=self._headers(),
            json=data,
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    def update_room_plan(self, plan_id: int, data: dict):
        resp = requests.put(
            self._url(f"/room-plans/{plan_id}"),
            headers=self._headers(),
            json=data,
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    def delete_room_plan(self, plan_id: int):
        resp = requests.delete(self._url(f"/room-plans/{plan_id}"), headers=self._headers(), timeout=10)
        resp.raise_for_status()
        return resp.json()



def _escape_paragraph(value: str) -> str:
    value = value or ""
    return escape(value).replace("\n", "<br/>")


def _make_table(rows, styles):
    data = []
    for label, value in rows:
        data.append(
            [
                Paragraph(f"<b>{escape(label)}</b>", styles["BodyText"]),
                Paragraph(_escape_paragraph(value), styles["BodyText"]),
            ]
        )

    table = Table(data, colWidths=[170, 350])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f9fafb")),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2f7")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1f2937")),
                ("LINEABOVE", (0, 0), (-1, -1), 0.35, colors.HexColor("#d7dde6")),
                ("LINEBELOW", (0, 0), (-1, -1), 0.35, colors.HexColor("#d7dde6")),
                ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#cfd6e0")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def _scaled_image(path, max_width=160, max_height=80):
    if not path:
        return None
    try:
        reader = ImageReader(path)
        width, height = reader.getSize()
        if width == 0 or height == 0:
            return None
        scale = min(max_width / width, max_height / height, 1.0)
        img = Image(path, width=width * scale, height=height * scale)
        return img
    except Exception:
        return None


def build_pdf(data, output_path):
    styles = getSampleStyleSheet()
    styles["BodyText"].fontSize = 9
    styles["BodyText"].leading = 12
    styles["BodyText"].textColor = colors.HexColor("#1f2937")
    styles["Title"].fontSize = 16
    styles["Title"].textColor = colors.HexColor("#0f172a")
    styles.add(
        ParagraphStyle(
            name="SectionHeader",
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#0f172a"),
            backColor=colors.HexColor("#e8eef7"),
            spaceBefore=12,
            spaceAfter=6,
            leftIndent=8,
            rightIndent=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="HeaderRight",
            fontSize=12,
            leading=16,
            alignment=TA_RIGHT,
            textColor=colors.HexColor("#0f172a"),
        )
    )

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        topMargin=30,
        bottomMargin=30,
        leftMargin=36,
        rightMargin=36,
        title="Hotel Booking Voucher",
    )

    story = []
    logo = _scaled_image(data.get("logo_path"), max_width=120, max_height=60)
    status = escape(data.get("booking_status") or "BOOKING CONFIRMED")
    header_lines = [f"<b>{status}</b>", "Hotel Booking Voucher"]
    meta = []
    if data.get("booking_id"):
        meta.append(f"Booking ID: {escape(data.get('booking_id'))}")
    if data.get("booking_date"):
        meta.append(f"Booking Date: {escape(data.get('booking_date'))}")
    if meta:
        header_lines.append(
            f"<font size='9' color='#6b7280'>{' | '.join(meta)}</font>"
        )
    header_title = "<br/>".join(header_lines)
    header_table = Table(
        [[logo if logo else "", Paragraph(header_title, styles["HeaderRight"]) ]],
        colWidths=[140, 360],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#c7cfdb")))
    story.append(Spacer(1, 6))

    story.append(Paragraph("HOTEL DETAILS", styles["SectionHeader"]))
    story.append(
        _make_table(
            [
                ("Hotel Name", data.get("hotel_name")),
                ("Hotel Address", data.get("hotel_address")),
                ("Hotel Contact", data.get("hotel_contact")),
                ("Hotel Email", data.get("hotel_email")),
                ("Google Maps Link", data.get("hotel_map_link")),
                ("Hotel Confirmation Number", data.get("hotel_confirmation_number")),
            ],
            styles,
        )
    )
    hotel_image = _scaled_image(data.get("hotel_image_path"), max_width=360, max_height=220)
    if hotel_image:
        hotel_image.hAlign = "CENTER"
        story.append(Spacer(1, 6))
        story.append(hotel_image)
        story.append(Spacer(1, 6))

    story.append(Paragraph("STAY & GUEST DETAILS", styles["SectionHeader"]))
    story.append(
        _make_table(
            [
                ("Check-In", data.get("check_in")),
                ("Check-Out", data.get("check_out")),
                ("Nights", data.get("nights")),
                ("Rooms", data.get("rooms")),
                ("Primary Guest", data.get("primary_guest")),
                ("Guest Details", data.get("guest_details")),
                ("Extra Guest Names (Per Room)", data.get("extra_guests")),
                ("Room Type", data.get("room_type")),
                ("Meal Plan", data.get("meal_plan")),
                ("Adults", data.get("adults")),
                ("Children", data.get("children")),
                ("Inclusions", data.get("inclusions")),
            ],
            styles,
        )
    )

    story.append(Paragraph("BOOKING DETAILS", styles["SectionHeader"]))
    story.append(
        _make_table(
            [
                ("Booking Date", data.get("booking_date")),
                ("Booking ID", data.get("booking_id")),
                ("Booking Source", data.get("booking_source")),
                ("Agent Name", data.get("agent_name")),
                ("Agent Contact", data.get("agent_contact")),
                ("Agent Email", data.get("agent_email")),
            ],
            styles,
        )
    )

    story.append(Paragraph("COMPANY / AGENCY", styles["SectionHeader"]))
    story.append(
        _make_table(
            [
                ("Company Name", data.get("company_name")),
                ("Company Address", data.get("company_address")),
                ("Contact Number", data.get("company_contact")),
                ("Email", data.get("company_email")),
            ],
            styles,
        )
    )

    if (data.get("show_price") or "").strip().lower() in {"yes", "y", "true", "1"}:
        story.append(Paragraph("PAYMENT SUMMARY", styles["SectionHeader"]))
        story.append(
            _make_table(
                [
                    ("Currency", data.get("currency")),
                    ("Total Amount (All Inclusive)", data.get("total_amount")),
                ],
                styles,
            )
        )

    story.append(Paragraph("POLICIES", styles["SectionHeader"]))
    story.append(
        _make_table(
            [
                ("Cancellation / Amendment Policy", data.get("cancellation_policy")),
                ("Important Information", data.get("important_info")),
                ("Special Requests / Notes", data.get("special_requests")),
            ],
            styles,
        )
    )

    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            "Please think twice before printing this voucher. Save paper.",
            styles["BodyText"],
        )
    )

    doc.build(story)


def _get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)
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


def _store_image(path):
    path = (path or "").strip()
    if not path:
        return ""
    if not os.path.exists(path):
        return ""
    abs_path = os.path.abspath(path)
    images_root = os.path.abspath(IMAGES_DIR)
    try:
        if os.path.commonpath([abs_path, images_root]) == images_root:
            return os.path.relpath(abs_path, DATA_DIR)
    except ValueError:
        pass
    ext = os.path.splitext(abs_path)[1].lower() or ".png"
    dest_name = f"hotel_{uuid.uuid4().hex}{ext}"
    dest_path = os.path.join(IMAGES_DIR, dest_name)
    shutil.copy2(abs_path, dest_path)
    return os.path.relpath(dest_path, DATA_DIR)


def _resolve_path(path):
    if not path:
        return ""
    if os.path.isabs(path):
        return path
    return os.path.join(DATA_DIR, path)


def _cache_remote_image(url: str) -> str:
    if not url:
        return ""
    os.makedirs(CACHE_DIR, exist_ok=True)
    parsed = urllib.parse.urlparse(url)
    ext = os.path.splitext(parsed.path)[1] or ".jpg"
    name = hashlib.md5(url.encode("utf-8")).hexdigest() + ext
    dest = os.path.join(CACHE_DIR, name)
    if os.path.exists(dest):
        return dest
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        with open(dest, "wb") as out:
            out.write(resp.content)
        return dest
    except Exception:
        return ""


def list_hotels_local():
    with _get_conn() as conn:
        rows = conn.execute("SELECT id, name FROM hotels ORDER BY name").fetchall()
    return [{"id": row["id"], "name": row["name"]} for row in rows]


def get_hotel_local(hotel_id):
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM hotels WHERE id = ?", (hotel_id,)).fetchone()
    if not row:
        return None
    return {
        "id": row["id"],
        "name": row["name"],
        "address": row["address"],
        "contact": row["contact"],
        "email": row["email"],
        "map_link": row["map_link"],
        "image_path": row["image_path"],
    }


def create_hotel_local(data):
    with _get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO hotels (name, address, contact, email, map_link, image_path)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("name"),
                data.get("address"),
                data.get("contact"),
                data.get("email"),
                data.get("map_link"),
                data.get("image_path"),
            ),
        )
        conn.commit()
        return cur.lastrowid


def update_hotel_local(hotel_id, data):
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE hotels
            SET name = ?, address = ?, contact = ?, email = ?, map_link = ?, image_path = ?
            WHERE id = ?
            """,
            (
                data.get("name"),
                data.get("address"),
                data.get("contact"),
                data.get("email"),
                data.get("map_link"),
                data.get("image_path"),
                hotel_id,
            ),
        )
        conn.commit()


def delete_hotel_local(hotel_id):
    with _get_conn() as conn:
        conn.execute("DELETE FROM hotels WHERE id = ?", (hotel_id,))
        conn.commit()


def list_room_plans_local(hotel_id):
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


def get_room_types_local(hotel_id):
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT room_type FROM room_plans WHERE hotel_id = ? ORDER BY room_type",
            (hotel_id,),
        ).fetchall()
        return [row["room_type"] for row in rows]


def get_meal_plans_local(hotel_id, room_type):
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


def get_room_plan_details_local(hotel_id, room_type, meal_plan):
    with _get_conn() as conn:
        return conn.execute(
            """
            SELECT cancellation_policy, inclusions
            FROM room_plans
            WHERE hotel_id = ? AND room_type = ? AND meal_plan = ?
            """,
            (hotel_id, room_type, meal_plan),
        ).fetchone()


def create_room_plan_local(hotel_id, data):
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO room_plans
            (hotel_id, room_type, meal_plan, cancellation_policy, inclusions)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                hotel_id,
                data.get("room_type"),
                data.get("meal_plan"),
                data.get("cancellation_policy"),
                data.get("inclusions"),
            ),
        )
        conn.commit()


def update_room_plan_local(plan_id, data):
    with _get_conn() as conn:
        conn.execute(
            """
            UPDATE room_plans
            SET room_type = ?, meal_plan = ?, cancellation_policy = ?, inclusions = ?
            WHERE id = ?
            """,
            (
                data.get("room_type"),
                data.get("meal_plan"),
                data.get("cancellation_policy"),
                data.get("inclusions"),
                plan_id,
            ),
        )
        conn.commit()


def delete_room_plan_local(plan_id):
    with _get_conn() as conn:
        conn.execute("DELETE FROM room_plans WHERE id = ?", (plan_id,))
        conn.commit()


def load_config():
    if not os.path.exists(CONFIG_PATH):
        return {"api_base_url": "", "api_key": ""}
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {
            "api_base_url": data.get("api_base_url", ""),
            "api_key": data.get("api_key", ""),
        }
    except Exception:
        return {"api_base_url": "", "api_key": ""}


def save_config(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class ScrollableFrame(ttk.Frame):
    def __init__(self, container):
        super().__init__(container)
        canvas = tk.Canvas(self, borderwidth=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.scrollable_frame = ttk.Frame(canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")


class VoucherApp:
    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE)
        root.geometry("980x760")

        init_db()

        self.voucher_vars = {}
        self.voucher_text_widgets = {}
        self.admin_vars = {}
        self.admin_text_widgets = {}
        self.room_plan_vars = {}
        self.room_plan_text_widgets = {}

        self.hotel_options = {}
        self.room_plan_rows = []
        self.selected_room_plan_id = None

        config = load_config()
        self.api_base_url_var = tk.StringVar(value=config.get("api_base_url", ""))
        self.api_key_var = tk.StringVar(value=config.get("api_key", ""))
        self.api_client = ApiClient(self.api_base_url_var.get(), self.api_key_var.get())

        notebook = ttk.Notebook(root)
        notebook.pack(fill="both", expand=True)

        voucher_tab = ttk.Frame(notebook)
        admin_tab = ttk.Frame(notebook)

        notebook.add(voucher_tab, text="Voucher")
        notebook.add(admin_tab, text="Hotel Admin")

        self._build_voucher_tab(voucher_tab)
        self._build_admin_tab(admin_tab)

        self.load_sample()
        self._refresh_hotel_dropdowns()

    def _build_voucher_tab(self, parent):
        container = ScrollableFrame(parent)
        container.pack(fill="both", expand=True)
        form = container.scrollable_frame

        title = ttk.Label(form, text="Hotel Booking Voucher", font=("Helvetica", 16, "bold"))
        title.grid(row=0, column=0, columnspan=2, pady=(10, 20))

        row = 1
        row = self._add_section(form, "Hotel Selection", row)
        self.voucher_hotel_var = tk.StringVar()
        self.voucher_hotel_combo = self._add_combobox(form, "Select Hotel", self.voucher_hotel_var, row)
        self.voucher_hotel_combo.bind("<<ComboboxSelected>>", self._on_voucher_hotel_selected)
        row += 1

        row = self._add_section(form, "Branding", row)
        row = self._add_file_picker(form, "Logo (PNG/JPG)", "logo_path", row, self.voucher_vars)

        row = self._add_section(form, "Hotel Details", row)
        row = self._add_entry(form, "Hotel Name", "hotel_name", row, self.voucher_vars)
        row = self._add_text(form, "Hotel Address", "hotel_address", row, self.voucher_text_widgets)
        row = self._add_entry(form, "Hotel Contact", "hotel_contact", row, self.voucher_vars)
        row = self._add_entry(form, "Hotel Email", "hotel_email", row, self.voucher_vars)
        row = self._add_entry(form, "Google Maps Link", "hotel_map_link", row, self.voucher_vars)
        row = self._add_entry(form, "Hotel Confirmation #", "hotel_confirmation_number", row, self.voucher_vars)
        row = self._add_file_picker(form, "Hotel Image (Optional)", "hotel_image_path", row, self.voucher_vars)

        row = self._add_section(form, "Stay & Guest Details", row)
        row = self._add_entry(form, "Check-In", "check_in", row, self.voucher_vars)
        row = self._add_entry(form, "Check-Out", "check_out", row, self.voucher_vars)
        row = self._add_entry(form, "Nights", "nights", row, self.voucher_vars)
        row = self._add_entry(form, "Rooms", "rooms", row, self.voucher_vars)
        row = self._add_entry(form, "Primary Guest", "primary_guest", row, self.voucher_vars)
        row = self._add_text(form, "Guest Details", "guest_details", row, self.voucher_text_widgets)
        row = self._add_text(form, "Extra Guest Names (Per Room)", "extra_guests", row, self.voucher_text_widgets)

        self.room_type_var = tk.StringVar()
        self.room_type_combo = self._add_combobox(form, "Room Type", self.room_type_var, row, width=68)
        self.room_type_combo.bind("<<ComboboxSelected>>", self._on_room_type_selected)
        row += 1

        self.meal_plan_var = tk.StringVar()
        self.meal_plan_combo = self._add_combobox(form, "Meal Plan", self.meal_plan_var, row, width=68)
        self.meal_plan_combo.bind("<<ComboboxSelected>>", self._on_meal_plan_selected)
        row += 1

        row = self._add_entry(form, "Adults", "adults", row, self.voucher_vars)
        row = self._add_entry(form, "Children", "children", row, self.voucher_vars)
        row = self._add_text(form, "Inclusions", "inclusions", row, self.voucher_text_widgets)

        row = self._add_section(form, "Booking Details", row)
        row = self._add_entry(form, "Booking Date", "booking_date", row, self.voucher_vars)
        row = self._add_entry(form, "Booking ID", "booking_id", row, self.voucher_vars)
        row = self._add_entry(form, "Booking Status", "booking_status", row, self.voucher_vars)
        row = self._add_entry(form, "Booking Source", "booking_source", row, self.voucher_vars)
        row = self._add_entry(form, "Agent Name", "agent_name", row, self.voucher_vars)
        row = self._add_entry(form, "Agent Contact", "agent_contact", row, self.voucher_vars)
        row = self._add_entry(form, "Agent Email", "agent_email", row, self.voucher_vars)

        gen_frame = ttk.Frame(form)
        gen_frame.grid(row=row, column=0, columnspan=2, padx=10, pady=(0, 8), sticky="w")
        ttk.Button(gen_frame, text="Generate Booking ID", command=self._generate_booking_id).grid(row=0, column=0, padx=4)
        row += 1

        row = self._add_section(form, "Company / Agency", row)
        row = self._add_entry(form, "Company Name", "company_name", row, self.voucher_vars)
        row = self._add_text(form, "Company Address", "company_address", row, self.voucher_text_widgets)
        row = self._add_entry(form, "Contact Number", "company_contact", row, self.voucher_vars)
        row = self._add_entry(form, "Email", "company_email", row, self.voucher_vars)

        row = self._add_section(form, "Payment Summary", row)
        row = self._add_entry(form, "Show Price? (Yes/No)", "show_price", row, self.voucher_vars)
        row = self._add_entry(form, "Currency", "currency", row, self.voucher_vars)
        row = self._add_entry(form, "Total Amount (All Inclusive)", "total_amount", row, self.voucher_vars)

        row = self._add_section(form, "Policies", row)
        row = self._add_text(form, "Cancellation / Amendment Policy", "cancellation_policy", row, self.voucher_text_widgets)
        row = self._add_text(form, "Important Information", "important_info", row, self.voucher_text_widgets)
        row = self._add_text(form, "Special Requests / Notes", "special_requests", row, self.voucher_text_widgets)

        button_frame = ttk.Frame(form)
        button_frame.grid(row=row, column=0, columnspan=2, pady=16)

        load_button = ttk.Button(button_frame, text="Load Sample Voucher", command=self.load_sample)
        load_button.grid(row=0, column=0, padx=6)

        pdf_button = ttk.Button(button_frame, text="Generate PDF", command=self.generate_pdf)
        pdf_button.grid(row=0, column=1, padx=6)

        clear_button = ttk.Button(button_frame, text="Clear", command=self.clear_form)
        clear_button.grid(row=0, column=2, padx=6)

    def _build_admin_tab(self, parent):
        container = ScrollableFrame(parent)
        container.pack(fill="both", expand=True)
        form = container.scrollable_frame

        title = ttk.Label(form, text="Hotel Database", font=("Helvetica", 16, "bold"))
        title.grid(row=0, column=0, columnspan=2, pady=(10, 20))

        row = 1
        row = self._add_section(form, "Backend Settings", row)
        row = self._add_entry(form, "API Base URL", "api_base_url", row, self.admin_vars)
        self.admin_vars["api_base_url"].set(self.api_base_url_var.get())
        row = self._add_entry(form, "API Key", "api_key", row, self.admin_vars)
        self.admin_vars["api_key"].set(self.api_key_var.get())

        settings_frame = ttk.Frame(form)
        settings_frame.grid(row=row, column=0, columnspan=2, padx=10, pady=6, sticky="w")
        ttk.Button(settings_frame, text="Save Settings", command=self._save_settings).grid(row=0, column=0, padx=4)
        ttk.Button(settings_frame, text="Test Connection", command=self._test_connection).grid(row=0, column=1, padx=4)
        ttk.Button(settings_frame, text="Refresh Hotels", command=self._refresh_hotel_dropdowns).grid(row=0, column=2, padx=4)
        row += 1

        row = self._add_section(form, "Select Hotel", row)
        self.admin_hotel_var = tk.StringVar()
        self.admin_hotel_combo = self._add_combobox(form, "Hotel", self.admin_hotel_var, row)
        self.admin_hotel_combo.bind("<<ComboboxSelected>>", self._on_admin_hotel_selected)
        row += 1

        button_frame = ttk.Frame(form)
        button_frame.grid(row=row, column=0, columnspan=2, pady=(0, 12), padx=10, sticky="w")
        ttk.Button(button_frame, text="New Hotel", command=self._new_hotel).grid(row=0, column=0, padx=4)
        ttk.Button(button_frame, text="Save Hotel", command=self._save_hotel).grid(row=0, column=1, padx=4)
        ttk.Button(button_frame, text="Delete Hotel", command=self._delete_hotel).grid(row=0, column=2, padx=4)
        row += 1

        row = self._add_section(form, "Hotel Details", row)
        row = self._add_entry(form, "Hotel Name", "admin_hotel_name", row, self.admin_vars)
        row = self._add_text(form, "Hotel Address", "admin_hotel_address", row, self.admin_text_widgets)
        row = self._add_entry(form, "Hotel Contact", "admin_hotel_contact", row, self.admin_vars)
        row = self._add_entry(form, "Hotel Email", "admin_hotel_email", row, self.admin_vars)
        row = self._add_entry(form, "Google Maps Link", "admin_hotel_map_link", row, self.admin_vars)
        row = self._add_file_picker(form, "Hotel Image", "admin_hotel_image", row, self.admin_vars)

        row = self._add_section(form, "Room Types & Meal Plans", row)

        list_frame = ttk.Frame(form)
        list_frame.grid(row=row, column=0, columnspan=2, padx=10, pady=6, sticky="w")
        self.room_plan_listbox = tk.Listbox(list_frame, width=60, height=6)
        self.room_plan_listbox.grid(row=0, column=0, sticky="w")
        plan_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.room_plan_listbox.yview)
        plan_scroll.grid(row=0, column=1, sticky="ns")
        self.room_plan_listbox.configure(yscrollcommand=plan_scroll.set)
        self.room_plan_listbox.bind("<<ListboxSelect>>", self._on_room_plan_select)
        row += 1

        row = self._add_entry(form, "Room Type", "room_type", row, self.room_plan_vars)
        row = self._add_entry(form, "Meal Plan", "meal_plan", row, self.room_plan_vars)
        row = self._add_text(form, "Cancellation Policy", "cancellation_policy", row, self.room_plan_text_widgets)
        row = self._add_text(form, "Inclusions", "inclusions", row, self.room_plan_text_widgets)

        plan_buttons = ttk.Frame(form)
        plan_buttons.grid(row=row, column=0, columnspan=2, padx=10, pady=8, sticky="w")
        ttk.Button(plan_buttons, text="Add / Update Plan", command=self._save_room_plan).grid(row=0, column=0, padx=4)
        ttk.Button(plan_buttons, text="Delete Plan", command=self._delete_room_plan).grid(row=0, column=1, padx=4)
        ttk.Button(plan_buttons, text="Clear Plan", command=self._clear_room_plan).grid(row=0, column=2, padx=4)

    def _add_section(self, parent, title, row):
        label = ttk.Label(parent, text=title, font=("Helvetica", 12, "bold"))
        label.grid(row=row, column=0, columnspan=2, sticky="w", pady=(14, 6))
        return row + 1

    def _add_entry(self, parent, label, key, row, target_vars):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        var = tk.StringVar()
        entry = ttk.Entry(parent, textvariable=var, width=70)
        entry.grid(row=row, column=1, sticky="w", padx=10, pady=4)
        target_vars[key] = var
        return row + 1

    def _add_combobox(self, parent, label, var, row, width=70):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        combo = ttk.Combobox(parent, textvariable=var, width=width, state="normal")
        combo.grid(row=row, column=1, sticky="w", padx=10, pady=4)
        return combo

    def _add_file_picker(self, parent, label, key, row, target_vars):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        var = tk.StringVar()
        entry = ttk.Entry(parent, textvariable=var, width=55)
        entry.grid(row=row, column=1, sticky="w", padx=10, pady=4)

        def browse():
            path = filedialog.askopenfilename(
                title="Select Image",
                filetypes=[("Image Files", "*.png;*.jpg;*.jpeg"), ("All Files", "*")],
            )
            if path:
                var.set(path)

        button = ttk.Button(parent, text="Browse", command=browse)
        button.grid(row=row, column=1, sticky="e", padx=10, pady=4)
        target_vars[key] = var
        return row + 1

    def _add_text(self, parent, label, key, row, target_widgets):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="nw", padx=10, pady=4)
        text = tk.Text(parent, width=70, height=3)
        text.grid(row=row, column=1, sticky="w", padx=10, pady=4)
        target_widgets[key] = text
        return row + 1

    def _set_text(self, key, value, target_widgets):
        widget = target_widgets.get(key)
        if widget is None:
            return
        widget.delete("1.0", "end")
        widget.insert("1.0", value or "")

    def _collect_data(self):
        data = {key: var.get().strip() for key, var in self.voucher_vars.items()}
        for key, widget in self.voucher_text_widgets.items():
            data[key] = widget.get("1.0", "end").strip()
        data["room_type"] = self.room_type_var.get().strip()
        data["meal_plan"] = self.meal_plan_var.get().strip()
        return data

    def load_sample(self):
        for key, value in SAMPLE_DATA.items():
            if key in self.voucher_vars:
                self.voucher_vars[key].set(value)
            elif key in self.voucher_text_widgets:
                self._set_text(key, value, self.voucher_text_widgets)
        self.room_type_var.set(SAMPLE_DATA.get("room_type", ""))
        self.meal_plan_var.set(SAMPLE_DATA.get("meal_plan", ""))

    def clear_form(self):
        for var in self.voucher_vars.values():
            var.set("")
        for widget in self.voucher_text_widgets.values():
            widget.delete("1.0", "end")
        self.room_type_var.set("")
        self.meal_plan_var.set("")

    def _save_settings(self):
        base_url = self.admin_vars["api_base_url"].get().strip()
        api_key = self.admin_vars["api_key"].get().strip()
        save_config({"api_base_url": base_url, "api_key": api_key})
        self.api_base_url_var.set(base_url)
        self.api_key_var.set(api_key)
        self.api_client = ApiClient(base_url, api_key)
        messagebox.showinfo(APP_TITLE, "Settings saved.")

    def _test_connection(self):
        if not self.api_client.enabled:
            messagebox.showwarning(APP_TITLE, "API Base URL is empty.")
            return
        try:
            self.api_client.test()
            messagebox.showinfo(APP_TITLE, "Connection successful.")
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Connection failed: {exc}")

    def _backend_list_hotels(self):
        if self.api_client.enabled:
            return self.api_client.list_hotels()
        return list_hotels_local()

    def _backend_get_hotel(self, hotel_id):
        if self.api_client.enabled:
            return self.api_client.get_hotel(hotel_id)
        return get_hotel_local(hotel_id)

    def _backend_create_hotel(self, data):
        if self.api_client.enabled:
            return self.api_client.create_hotel(data)
        create_hotel_local(data)
        return {}

    def _backend_update_hotel(self, hotel_id, data):
        if self.api_client.enabled:
            return self.api_client.update_hotel(hotel_id, data)
        update_hotel_local(hotel_id, data)
        return {}

    def _backend_delete_hotel(self, hotel_id):
        if self.api_client.enabled:
            return self.api_client.delete_hotel(hotel_id)
        delete_hotel_local(hotel_id)
        return {}

    def _backend_list_room_plans(self, hotel_id):
        if self.api_client.enabled:
            return self.api_client.list_room_plans(hotel_id)
        return list_room_plans_local(hotel_id)

    def _backend_get_room_types(self, hotel_id):
        if self.api_client.enabled:
            return self.api_client.room_types(hotel_id)
        return get_room_types_local(hotel_id)

    def _backend_get_meal_plans(self, hotel_id, room_type):
        if self.api_client.enabled:
            return self.api_client.meal_plans(hotel_id, room_type)
        return get_meal_plans_local(hotel_id, room_type)

    def _backend_get_room_plan_details(self, hotel_id, room_type, meal_plan):
        if self.api_client.enabled:
            return self.api_client.lookup_room_plan(hotel_id, room_type, meal_plan)
        return get_room_plan_details_local(hotel_id, room_type, meal_plan)

    def _backend_create_room_plan(self, hotel_id, data):
        if self.api_client.enabled:
            return self.api_client.create_room_plan(hotel_id, data)
        create_room_plan_local(hotel_id, data)
        return {}

    def _backend_update_room_plan(self, plan_id, data):
        if self.api_client.enabled:
            return self.api_client.update_room_plan(plan_id, data)
        update_room_plan_local(plan_id, data)
        return {}

    def _backend_delete_room_plan(self, plan_id):
        if self.api_client.enabled:
            return self.api_client.delete_room_plan(plan_id)
        delete_room_plan_local(plan_id)
        return {}

    def _refresh_hotel_dropdowns(self):
        try:
            hotels = self._backend_list_hotels()
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to load hotels: {exc}")
            hotels = []
        self.hotel_options = {f"{row['name']} (#{row['id']})": row["id"] for row in hotels}
        values = list(self.hotel_options.keys())
        self.voucher_hotel_combo["values"] = values
        self.admin_hotel_combo["values"] = values

    def _on_voucher_hotel_selected(self, event=None):
        display = self.voucher_hotel_var.get()
        hotel_id = self.hotel_options.get(display)
        if not hotel_id:
            return
        try:
            hotel = self._backend_get_hotel(hotel_id)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to load hotel: {exc}")
            return
        if not hotel:
            return
        self.voucher_vars["hotel_name"].set(hotel.get("name", ""))
        self._set_text("hotel_address", hotel.get("address"), self.voucher_text_widgets)
        self.voucher_vars["hotel_contact"].set(hotel.get("contact", ""))
        self.voucher_vars["hotel_email"].set(hotel.get("email", ""))
        self.voucher_vars["hotel_map_link"].set(hotel.get("map_link", ""))

        image_path = ""
        if hotel.get("image_url"):
            image_path = _cache_remote_image(hotel.get("image_url"))
        elif hotel.get("image_path"):
            image_path = _resolve_path(hotel.get("image_path"))
        self.voucher_vars["hotel_image_path"].set(image_path)

        try:
            room_types = self._backend_get_room_types(hotel_id)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to load room types: {exc}")
            room_types = []
        self.room_type_combo["values"] = room_types
        if room_types and self.room_type_var.get() not in room_types:
            self.room_type_var.set(room_types[0])
            self._on_room_type_selected()

    def _on_room_type_selected(self, event=None):
        display = self.voucher_hotel_var.get()
        hotel_id = self.hotel_options.get(display)
        if not hotel_id:
            return
        room_type = self.room_type_var.get().strip()
        if not room_type:
            return
        try:
            meal_plans = self._backend_get_meal_plans(hotel_id, room_type)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to load meal plans: {exc}")
            meal_plans = []
        self.meal_plan_combo["values"] = meal_plans
        if meal_plans and self.meal_plan_var.get() not in meal_plans:
            self.meal_plan_var.set(meal_plans[0])
            self._on_meal_plan_selected()

    def _on_meal_plan_selected(self, event=None):
        display = self.voucher_hotel_var.get()
        hotel_id = self.hotel_options.get(display)
        if not hotel_id:
            return
        room_type = self.room_type_var.get().strip()
        meal_plan = self.meal_plan_var.get().strip()
        if not room_type or not meal_plan:
            return
        try:
            plan = self._backend_get_room_plan_details(hotel_id, room_type, meal_plan)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to load room plan: {exc}")
            plan = None
        if plan:
            self._set_text("cancellation_policy", plan.get("cancellation_policy"), self.voucher_text_widgets)
            self._set_text("inclusions", plan.get("inclusions"), self.voucher_text_widgets)

    def _on_admin_hotel_selected(self, event=None):
        display = self.admin_hotel_var.get()
        hotel_id = self.hotel_options.get(display)
        if not hotel_id:
            return
        try:
            hotel = self._backend_get_hotel(hotel_id)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to load hotel: {exc}")
            return
        if not hotel:
            return
        self.admin_vars["admin_hotel_name"].set(hotel.get("name", ""))
        self._set_text("admin_hotel_address", hotel.get("address"), self.admin_text_widgets)
        self.admin_vars["admin_hotel_contact"].set(hotel.get("contact", ""))
        self.admin_vars["admin_hotel_email"].set(hotel.get("email", ""))
        self.admin_vars["admin_hotel_map_link"].set(hotel.get("map_link", ""))

        image_path = ""
        if hotel.get("image_url"):
            image_path = _cache_remote_image(hotel.get("image_url"))
        elif hotel.get("image_path"):
            image_path = _resolve_path(hotel.get("image_path"))
        self.admin_vars["admin_hotel_image"].set(image_path)
        self._load_room_plans(hotel_id)

    def _new_hotel(self):
        self.admin_hotel_var.set("")
        for key, var in self.admin_vars.items():
            if key.startswith("admin_"):
                var.set("")
        for widget in self.admin_text_widgets.values():
            widget.delete("1.0", "end")
        self._clear_room_plan()
        self.room_plan_listbox.delete(0, "end")

    def _save_hotel(self):
        name = self.admin_vars["admin_hotel_name"].get().strip()
        if not name:
            messagebox.showwarning(APP_TITLE, "Hotel Name is required.")
            return
        image_path = self.admin_vars["admin_hotel_image"].get().strip()
        if image_path and not os.path.exists(image_path):
            messagebox.showwarning(APP_TITLE, "Hotel image file not found.")
            return
        stored_image = _store_image(image_path) if image_path and not self.api_client.enabled else ""
        data = {
            "name": name,
            "address": self.admin_text_widgets["admin_hotel_address"].get("1.0", "end").strip(),
            "contact": self.admin_vars["admin_hotel_contact"].get().strip(),
            "email": self.admin_vars["admin_hotel_email"].get().strip(),
            "map_link": self.admin_vars["admin_hotel_map_link"].get().strip(),
            "image_path": image_path if self.api_client.enabled else stored_image,
        }
        display = self.admin_hotel_var.get()
        hotel_id = self.hotel_options.get(display)
        try:
            if hotel_id:
                if not image_path and not self.api_client.enabled:
                    existing = get_hotel_local(hotel_id)
                    data["image_path"] = existing["image_path"] if existing else ""
                self._backend_update_hotel(hotel_id, data)
                messagebox.showinfo(APP_TITLE, "Hotel updated.")
            else:
                self._backend_create_hotel(data)
                messagebox.showinfo(APP_TITLE, "Hotel added.")
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to save hotel: {exc}")
        self._refresh_hotel_dropdowns()

    def _delete_hotel(self):
        display = self.admin_hotel_var.get()
        hotel_id = self.hotel_options.get(display)
        if not hotel_id:
            messagebox.showwarning(APP_TITLE, "Select a hotel to delete.")
            return
        if not messagebox.askyesno(APP_TITLE, "Delete this hotel and all room plans?"):
            return
        try:
            self._backend_delete_hotel(hotel_id)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to delete hotel: {exc}")
            return
        self._new_hotel()
        self._refresh_hotel_dropdowns()

    def _load_room_plans(self, hotel_id):
        try:
            self.room_plan_rows = self._backend_list_room_plans(hotel_id)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to load room plans: {exc}")
            self.room_plan_rows = []
        self.room_plan_listbox.delete(0, "end")
        for row in self.room_plan_rows:
            self.room_plan_listbox.insert("end", f"{row['room_type']} — {row['meal_plan']}")
        self._clear_room_plan()

    def _on_room_plan_select(self, event=None):
        selection = self.room_plan_listbox.curselection()
        if not selection:
            return
        idx = selection[0]
        plan = self.room_plan_rows[idx]
        self.selected_room_plan_id = plan["id"]
        self.room_plan_vars["room_type"].set(plan.get("room_type", ""))
        self.room_plan_vars["meal_plan"].set(plan.get("meal_plan", ""))
        self._set_text("cancellation_policy", plan.get("cancellation_policy"), self.room_plan_text_widgets)
        self._set_text("inclusions", plan.get("inclusions"), self.room_plan_text_widgets)

    def _save_room_plan(self):
        display = self.admin_hotel_var.get()
        hotel_id = self.hotel_options.get(display)
        if not hotel_id:
            messagebox.showwarning(APP_TITLE, "Select a hotel first.")
            return
        room_type = self.room_plan_vars["room_type"].get().strip()
        meal_plan = self.room_plan_vars["meal_plan"].get().strip()
        if not room_type or not meal_plan:
            messagebox.showwarning(APP_TITLE, "Room Type and Meal Plan are required.")
            return
        data = {
            "room_type": room_type,
            "meal_plan": meal_plan,
            "cancellation_policy": self.room_plan_text_widgets["cancellation_policy"].get("1.0", "end").strip(),
            "inclusions": self.room_plan_text_widgets["inclusions"].get("1.0", "end").strip(),
        }
        try:
            if self.selected_room_plan_id:
                self._backend_update_room_plan(self.selected_room_plan_id, data)
            else:
                self._backend_create_room_plan(hotel_id, data)
            self._load_room_plans(hotel_id)
            messagebox.showinfo(APP_TITLE, "Room plan saved.")
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to save room plan: {exc}")
        self._refresh_hotel_dropdowns()

    def _delete_room_plan(self):
        if not self.selected_room_plan_id:
            messagebox.showwarning(APP_TITLE, "Select a room plan to delete.")
            return
        if not messagebox.askyesno(APP_TITLE, "Delete this room plan?"):
            return
        try:
            self._backend_delete_room_plan(self.selected_room_plan_id)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to delete room plan: {exc}")
            return
        display = self.admin_hotel_var.get()
        hotel_id = self.hotel_options.get(display)
        if hotel_id:
            self._load_room_plans(hotel_id)
        self._clear_room_plan()

    def _clear_room_plan(self):
        self.selected_room_plan_id = None
        for var in self.room_plan_vars.values():
            var.set("")
        for widget in self.room_plan_text_widgets.values():
            widget.delete("1.0", "end")

    def generate_pdf(self):
        data = self._collect_data()
        if not data.get("booking_id"):
            booking_id = self._make_booking_id()
            self.voucher_vars["booking_id"].set(booking_id)
            data["booking_id"] = booking_id

        default_name = f"voucher_{data.get('booking_id') or datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        output_path = filedialog.asksaveasfilename(
            title="Save Voucher PDF",
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[("PDF Files", "*.pdf")],
        )
        if not output_path:
            return

        try:
            build_pdf(data, output_path)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Failed to generate PDF: {exc}")
            return

        messagebox.showinfo(APP_TITLE, f"Voucher saved to:\n{output_path}")

    def _make_booking_id(self) -> str:
        letters = "".join(random.choices(string.ascii_uppercase, k=4))
        numbers = "".join(random.choices(string.digits, k=4))
        return f"{letters}{numbers}"

    def _generate_booking_id(self):
        booking_id = self._make_booking_id()
        self.voucher_vars["booking_id"].set(booking_id)


if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    app = VoucherApp(root)
    root.mainloop()
