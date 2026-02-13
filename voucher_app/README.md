# Hotel Booking Voucher Creator

A simple cross-platform desktop app (Windows + macOS) to generate hotel booking voucher PDFs.

## What it does
- Fill in booking, guest, hotel, and payment details.
- Click **Generate PDF** to save the voucher.
- Use **Load Sample Voucher** to prefill with the provided example.
- Add a logo (PNG/JPG) to appear at the top of the voucher.
- Edit cancellation policies, meal plans, room types, and guest details.
- Choose to generate with price (total only) or without any price.
- Add booking source, agent name/contact/email, extra guest names, and special requests.

## Run locally (macOS / Windows)
1. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app

```bash
python app.py
```

## Build a standalone app (installer/executable)
You must build on each OS to get a native binary for that OS.

### macOS
```bash
pip install pyinstaller
pyinstaller --onefile --windowed app.py --name "VoucherCreator"
```
Output: `dist/VoucherCreator.app`

### Windows (PowerShell)
```powershell
pip install pyinstaller
pyinstaller --onefile --windowed app.py --name "VoucherCreator"
```
Output: `dist\VoucherCreator.exe`

## Build Windows + macOS with GitHub Actions (no Windows PC needed)
1. Push this repo to GitHub.
2. Go to the **Actions** tab and run **Build Desktop Apps**.
3. Download the artifacts:
   - **VoucherCreator-windows** → `VoucherCreator.exe`
   - **VoucherCreator-mac** → `VoucherCreator.app`

## Notes
- The PDF layout is clean and printable, similar in content to the provided sample.
- You can customize labels/sections in `app.py`.
