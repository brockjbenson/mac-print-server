# 🖨️ HTW Print Server

A lightweight **macOS menubar app** that runs a local print server.  
Built with **Python · Rumps · Quart · Playwright**.

## 🚀 Run Without Building the App

You can run this project as a Python script without packaging it into an `.app`.

### 1. Install Dependencies

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python requirements
pip install -r requirements.txt

# Install Playwright browsers (Chromium is used for PDF generation)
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
pyinstaller "HTW Print Server.spec"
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
  --window-size 600 400 \
  --background "background.png" \
  --icon "HTW Print Server.app" 100 150 \
  --app-drop-link 350 150 \
  "HTW_Print_Server.dmg" \
  "dist/HTW Print Server.app"
```

This will generate a DMG with a drag-and-drop installer.

## ⚙️ Notes

- config.json is bundled and stores printer aliases + default printer.
- Icons are inside the icons/ folder.
- Background for the DMG window is background.png.
- Built on macOS 15.4.1 (24E263) (Apple M1).
