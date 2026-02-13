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
- Booking ID is auto-generated (4 letters + 4 numbers) if left blank.
- Manage hotels, room types, meal plans, and policies in the built-in **Hotel Admin** tab.
- Select a hotel from a dropdown and auto-fill details during voucher creation.
- Store hotel images and Google Maps links.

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

## Cloud Backend (Render)
This app can connect to a shared cloud database so multiple agents see the same hotels.

### Deploy the backend on Render
1. In Render, create a **New Blueprint** and point it to this repo.
2. Render will use `render.yaml` and create a service named **voucher-backend**.
3. Set the environment variables:
   - `VOUCHER_API_KEY` = strong secret
   - `DATABASE_URL` = your Supabase Postgres connection string
   - `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`
4. Wait for the service to deploy.

### Connect the app to the backend
1. Open the app → **Hotel Admin** tab → **Backend Settings**.
2. Set:
   - **API Base URL** = your Render service URL (e.g. `https://your-service.onrender.com`)
   - **API Key** = the same value as `VOUCHER_API_KEY`
3. Click **Save Settings** and **Test Connection**.
4. Click **Refresh Hotels**.

### Create the free cloud accounts
1. **Supabase** (database):
   - Create a new project and copy the **Postgres connection string**.
2. **Cloudinary** (image storage):
   - Create a free account and copy **Cloud Name**, **API Key**, **API Secret**.

## Notes
- The PDF layout is clean and printable, similar in content to the provided sample.
- You can customize labels/sections in `app.py`.
- Local database: `voucher_app/data/voucher_app.db`
- Hotel images are stored in: `voucher_app/data/hotel_images/`
