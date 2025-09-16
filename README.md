# 🖨️ HTW Print Server

A lightweight **macOS menubar app** that runs a local print server.  
Built with **Python · Rumps · Quart · Playwright**.

## 🚀 Run Without Building the App

You can run this project as a Python script without packaging it into an `.app`.

### 1. Install Dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

### 2. Running the Application

```bash
python app.py
```

A new menubar icon will appear.
The server auto-starts on port 4577.

### 3. Endpoints available

- POST /generate-pdf → Generate PDF from HTML
- GET /printers → List printers
- POST /print-pdf → Print a PDF
- POST /printers/default → Set default printer
- POST /printers/alias → Set printer alias

Stop the app by quitting from the menubar menu.

## 🖥️ Build the macOS App

### 1. Install PyInstaller

```bash
pip install pyinstaller
```

### 2. Build the Application

```bash
pyinstaller "HTW_Print_Server.spec"
```

### 3. Test before creating DMG

```bash
open dist/HTW\ Print\ Server.app
```

### 3. Build DMG Installer

Install create-dmg if not already installed:

```bash
brew install create-dmg
```

Create the DMG

```bash
create-dmg \
  --volname "HTW Print Server" \
  --background "background.png" \
  --window-pos 200 120 \
  --window-size 500 200 \
  --icon-size 100 \
  --icon "HTW Print Server.app" 140 80 \
  --app-drop-link 360 80 \
  "HTW_Print_Server.dmg" \
  "dist/HTW Print Server.app"
```

This will generate a DMG with a drag-and-drop installer.

## ⚙️ Notes

- config.json is bundled and stores printer aliases + default printer.
- Icons are inside the icons/ folder.
- Background for the DMG window is background.png.
- Built on macOS 15.4.1 (24E263) (Apple M1).
