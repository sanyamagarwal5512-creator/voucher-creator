import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from xml.sax.saxutils import escape

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from reportlab.lib.utils import ImageReader
except Exception as exc:  # pragma: no cover - runtime check for missing dependency
    raise SystemExit(
        "Missing dependency 'reportlab'. Install it with: pip install reportlab"
    ) from exc

APP_TITLE = "Hotel Booking Voucher Creator"

SAMPLE_DATA = {
    "logo_path": "/Users/sanyam5512/Documents/THE GITCO LOGO.png",
    "booking_date": "Feb 10, 2026",
    "booking_id": "NH29211464412580",
    "booking_status": "BOOKING CONFIRMED",
    "hotel_confirmation_number": "98993523",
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

    table = Table(data, colWidths=[160, 360])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEABOVE", (0, 0), (-1, -1), 0.25, colors.lightgrey),
                ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.lightgrey),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def _scaled_logo(path, max_width=160, max_height=80):
    if not path:
        return None
    try:
        reader = ImageReader(path)
        width, height = reader.getSize()
        if width == 0 or height == 0:
            return None
        scale = min(max_width / width, max_height / height)
        return Image(path, width=width * scale, height=height * scale)
    except Exception:
        return None


def build_pdf(data, output_path):
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="VoucherTitle",
            fontSize=18,
            leading=22,
            alignment=TA_CENTER,
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeader",
            fontSize=12,
            leading=14,
            textColor=colors.white,
            backColor=colors.HexColor("#1f4e79"),
            spaceBefore=12,
            spaceAfter=6,
            leftIndent=6,
            rightIndent=6,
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
    logo = _scaled_logo(data.get("logo_path"))
    if logo:
        story.append(logo)
        story.append(Spacer(1, 8))
    story.append(Paragraph(data.get("booking_status") or "BOOKING CONFIRMED", styles["VoucherTitle"]))
    story.append(Paragraph("Hotel Booking Voucher", styles["Title"]))
    story.append(Spacer(1, 8))

    story.append(Paragraph("Booking Details", styles["SectionHeader"]))
    story.append(
        _make_table(
            [
                ("Booking Date", data.get("booking_date")),
                ("Booking ID", data.get("booking_id")),
                ("Hotel Confirmation Number", data.get("hotel_confirmation_number")),
                ("Booking Source", data.get("booking_source")),
                ("Agent Name", data.get("agent_name")),
                ("Agent Contact", data.get("agent_contact")),
                ("Agent Email", data.get("agent_email")),
            ],
            styles,
        )
    )

    story.append(Paragraph("Company / Agency", styles["SectionHeader"]))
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

    story.append(Paragraph("Guest & Room", styles["SectionHeader"]))
    story.append(
        _make_table(
            [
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

    story.append(Paragraph("Stay Details", styles["SectionHeader"]))
    story.append(
        _make_table(
            [
                ("Check-In", data.get("check_in")),
                ("Check-Out", data.get("check_out")),
                ("Nights", data.get("nights")),
                ("Rooms", data.get("rooms")),
                ("Hotel Name", data.get("hotel_name")),
                ("Hotel Address", data.get("hotel_address")),
                ("Hotel Contact", data.get("hotel_contact")),
                ("Hotel Email", data.get("hotel_email")),
            ],
            styles,
        )
    )

    if (data.get("show_price") or "").strip().lower() in {"yes", "y", "true", "1"}:
        story.append(Paragraph("Payment Summary", styles["SectionHeader"]))
        story.append(
            _make_table(
                [
                    ("Currency", data.get("currency")),
                    ("Total Amount (All Inclusive)", data.get("total_amount")),
                ],
                styles,
            )
        )

    story.append(Paragraph("Policies", styles["SectionHeader"]))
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
        root.geometry("880x720")

        self.vars = {}
        self.text_widgets = {}

        container = ScrollableFrame(root)
        container.pack(fill="both", expand=True)

        form = container.scrollable_frame

        title = ttk.Label(form, text="Hotel Booking Voucher", font=("Helvetica", 16, "bold"))
        title.grid(row=0, column=0, columnspan=2, pady=(10, 20))

        row = 1
        row = self._add_section(form, "Branding", row)
        row = self._add_file_picker(form, "Logo (PNG/JPG)", "logo_path", row)

        row = self._add_section(form, "Booking Details", row)
        row = self._add_entry(form, "Booking Date", "booking_date", row)
        row = self._add_entry(form, "Booking ID", "booking_id", row)
        row = self._add_entry(form, "Booking Status", "booking_status", row)
        row = self._add_entry(form, "Hotel Confirmation #", "hotel_confirmation_number", row)
        row = self._add_entry(form, "Booking Source", "booking_source", row)
        row = self._add_entry(form, "Agent Name", "agent_name", row)
        row = self._add_entry(form, "Agent Contact", "agent_contact", row)
        row = self._add_entry(form, "Agent Email", "agent_email", row)

        row = self._add_section(form, "Company / Agency", row)
        row = self._add_entry(form, "Company Name", "company_name", row)
        row = self._add_text(form, "Company Address", "company_address", row)
        row = self._add_entry(form, "Contact Number", "company_contact", row)
        row = self._add_entry(form, "Email", "company_email", row)

        row = self._add_section(form, "Guest & Room", row)
        row = self._add_entry(form, "Primary Guest", "primary_guest", row)
        row = self._add_text(form, "Guest Details", "guest_details", row)
        row = self._add_text(form, "Extra Guest Names (Per Room)", "extra_guests", row)
        row = self._add_entry(form, "Room Type", "room_type", row)
        row = self._add_entry(form, "Meal Plan", "meal_plan", row)
        row = self._add_entry(form, "Adults", "adults", row)
        row = self._add_entry(form, "Children", "children", row)
        row = self._add_text(form, "Inclusions", "inclusions", row)

        row = self._add_section(form, "Stay Details", row)
        row = self._add_entry(form, "Check-In", "check_in", row)
        row = self._add_entry(form, "Check-Out", "check_out", row)
        row = self._add_entry(form, "Nights", "nights", row)
        row = self._add_entry(form, "Rooms", "rooms", row)
        row = self._add_entry(form, "Hotel Name", "hotel_name", row)
        row = self._add_text(form, "Hotel Address", "hotel_address", row)
        row = self._add_entry(form, "Hotel Contact", "hotel_contact", row)
        row = self._add_entry(form, "Hotel Email", "hotel_email", row)

        row = self._add_section(form, "Payment Summary", row)
        row = self._add_entry(form, "Show Price? (Yes/No)", "show_price", row)
        row = self._add_entry(form, "Currency", "currency", row)
        row = self._add_entry(form, "Total Amount (All Inclusive)", "total_amount", row)

        row = self._add_section(form, "Policies", row)
        row = self._add_text(form, "Cancellation / Amendment Policy", "cancellation_policy", row)
        row = self._add_text(form, "Important Information", "important_info", row)
        row = self._add_text(form, "Special Requests / Notes", "special_requests", row)

        button_frame = ttk.Frame(form)
        button_frame.grid(row=row, column=0, columnspan=2, pady=16)

        load_button = ttk.Button(button_frame, text="Load Sample Voucher", command=self.load_sample)
        load_button.grid(row=0, column=0, padx=6)

        pdf_button = ttk.Button(button_frame, text="Generate PDF", command=self.generate_pdf)
        pdf_button.grid(row=0, column=1, padx=6)

        clear_button = ttk.Button(button_frame, text="Clear", command=self.clear_form)
        clear_button.grid(row=0, column=2, padx=6)

        self.load_sample()

    def _add_section(self, parent, title, row):
        label = ttk.Label(parent, text=title, font=("Helvetica", 12, "bold"))
        label.grid(row=row, column=0, columnspan=2, sticky="w", pady=(14, 6))
        return row + 1

    def _add_entry(self, parent, label, key, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        var = tk.StringVar()
        entry = ttk.Entry(parent, textvariable=var, width=70)
        entry.grid(row=row, column=1, sticky="w", padx=10, pady=4)
        self.vars[key] = var
        return row + 1

    def _add_file_picker(self, parent, label, key, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=10, pady=4)
        var = tk.StringVar()
        entry = ttk.Entry(parent, textvariable=var, width=55)
        entry.grid(row=row, column=1, sticky="w", padx=10, pady=4)

        def browse():
            path = filedialog.askopenfilename(
                title="Select Logo",
                filetypes=[("Image Files", "*.png;*.jpg;*.jpeg"), ("All Files", "*")],
            )
            if path:
                var.set(path)

        button = ttk.Button(parent, text="Browse", command=browse)
        button.grid(row=row, column=1, sticky="e", padx=10, pady=4)
        self.vars[key] = var
        return row + 1

    def _add_text(self, parent, label, key, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="nw", padx=10, pady=4)
        text = tk.Text(parent, width=70, height=3)
        text.grid(row=row, column=1, sticky="w", padx=10, pady=4)
        self.text_widgets[key] = text
        return row + 1

    def _collect_data(self):
        data = {key: var.get().strip() for key, var in self.vars.items()}
        for key, widget in self.text_widgets.items():
            data[key] = widget.get("1.0", "end").strip()
        return data

    def load_sample(self):
        for key, value in SAMPLE_DATA.items():
            if key in self.vars:
                self.vars[key].set(value)
            elif key in self.text_widgets:
                widget = self.text_widgets[key]
                widget.delete("1.0", "end")
                widget.insert("1.0", value)

    def clear_form(self):
        for var in self.vars.values():
            var.set("")
        for widget in self.text_widgets.values():
            widget.delete("1.0", "end")

    def generate_pdf(self):
        data = self._collect_data()
        if not data.get("booking_id"):
            messagebox.showwarning(APP_TITLE, "Please enter a Booking ID before generating the voucher.")
            return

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


if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    app = VoucherApp(root)
    root.mainloop()
