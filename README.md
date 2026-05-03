# 🏥 ESP32 Health Monitor

> 🚀 **A complete IoT health monitoring system with real-time vitals tracking, account-based history, and trend analysis.**

An end-to-end health monitoring system built around an **ESP32**, a **MAX30102** pulse oximeter module, and a **GY-906 / MLX90614** non-contact temperature sensor. The ESP32 captures live vitals, streams them to a Python backend, and the frontend provides a login-based dashboard for live monitoring, saved-history review, and account-scoped record keeping.

---

## ⚡ Quick Start (TL;DR)

1. **Flash firmware**: Connect ESP32 → Open PlatformIO → Build & Upload
2. **Wire sensors**: MAX30102 + GY-906 to I2C bus (GPIO 21/22)
3. **Run backend**: `cd backend && python -m venv venv && venv\Scripts\activate && pip install -r requirements.txt && python app.py`
4. **Open browser**: `http://127.0.0.1:5000/login` → Create account → Start monitoring
5. **Place finger**: Press **ON** button and place finger on MAX30102 sensor
6. **Save reading**: When stable, click **Save Reading**
7. **View history**: Visit `http://127.0.0.1:5000/history` to see trends and past records

**⏱️ Expected setup time: 15 minutes**

---

## 📋 What It Does

- Reads heart rate and SpO2 from the MAX30102 sensor.
- Reads body/object temperature from the GY-906 (MLX90614) sensor.
- Sends live sensor output from the ESP32 over serial.
- Exposes a Flask backend for authentication, session management, and reading storage.
- Provides separate login, signup, live dashboard, and history pages.
- Stores readings per user so each account has its own saved record history.

---

## 🛠️ Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| **Microcontroller** | ESP32 (DOIT-DevKit-V1) | Arduino Framework |
| **Firmware Build** | PlatformIO | Latest |
| **Sensors** | MAX30102 (HR/SpO2), GY-906 (Temperature) | I2C Protocol |
| **Backend** | Flask + PySerial | 3.1.0 + 3.5 |
| **Storage** | JSON (local file) | — |
| **Frontend** | HTML5 + CSS3 + Vanilla JS | ES6+ |
| **Security** | werkzeug.security | Password Hashing |

---

## 🔌 System Architecture

```mermaid
flowchart LR
  Sensor1["📊 MAX30102<br/>HR + SpO2"] --> ESP32["⚙️ ESP32<br/>Firmware"]
  Sensor2["🌡️ GY-906<br/>Temperature"] --> ESP32
  OLED["📟 OLED Display"] ← ESP32
  ESP32 -->|Serial USB| Backend["🖥️ Flask Backend"]
  Backend --> DB["💾 health_data.json"]
  Backend --> Frontend["🌐 Browser UI"]
  Frontend -->|Login/Signup| Auth["🔐 Auth Pages"]
  Frontend -->|Live Vitals| Dashboard["📊 Dashboard"]
  Frontend -->|History & Trends| History["📈 History Page"]
```

---

## 💡 Main Use Cases

- 🏠 **Personal Health Tracking**: Monitor vitals at home or lab during measurements
- 📊 **Trend Analysis**: Compare current readings against saved history to track changes
- 🔬 **Prototyping**: Demonstrate an embedded-to-web IoT pipeline for educational projects
- 📋 **Health Logging**: Build a time-series record of heart rate, SpO2, and temperature
- 👨‍⚕️ **Fitness Monitoring**: Log readings during workouts or recovery periods

---

## 📁 Project Structure

```
ESP32_Health_Monitor/
│
├── 📄 platformio.ini           # PlatformIO config: board, ports, libraries
├── 📄 README.md                # This file
│
├── 📂 src/
│   └── main.cpp                # ESP32 firmware (sensors, OLED, serial output)
│
├── 📂 backend/
│   ├── app.py                  # Flask API server (12 routes)
│   ├── database.py             # JSON storage layer + account auth
│   ├── serial_reader.py        # Serial bridge (ESP32 ↔ backend)
│   ├── health_data.json        # Persistent user & reading database
│   ├── requirements.txt        # Python dependencies
│   └── venv/                   # Local Python virtual environment (optional)
│
├── 📂 frontend/
│   ├── login.html              # 🔐 Login page
│   ├── signup.html             # ✍️ Signup page
│   ├── index.html              # 📊 Live dashboard page
│   ├── history.html            # 📈 History & analysis page
│   ├── auth.js                 # Auth logic (login/signup)
│   ├── app.js                  # Dashboard logic (live vitals)
│   ├── history.js              # History logic (charts & records)
│   └── style.css               # Shared styling (glassmorphism theme)
│
├── 📂 include/                 # PlatformIO includes (headers)
├── 📂 lib/                     # PlatformIO local libraries
└── 📂 test/                    # PlatformIO tests
```

---

## 📖 File Reference

### 🚀 Root Files

| File | Purpose |
|------|---------|
| `platformio.ini` | ⚙️ Build config: board selection, COM ports, library dependencies, baud rate |
| `README.md` | 📖 Project documentation & setup instructions |

### 🔧 Firmware (`src/`)

| File | Purpose |
|------|---------|
| `src/main.cpp` | 🎛️ ESP32 firmware: I2C sensor init, OLED rendering, serial output, command handling |

**Key Functions:**
- `readObjectTemperatureC()` — Clamp MLX90614 to plausible range (20–45°C)
- `updateFilteredTemperature()` — EMA smoothing with static state persistence
- `printAndDisplayVitals()` — Render HR/SpO2/Temp on OLED + serial
- `handleSerialCommand()` — Process ON/OFF/RETAKE/STATUS commands from backend

**Serial Output Format:** `Heart Rate: X | SpO2: Y | Temp: Z C`

---

### 🖥️ Backend (`backend/`)

| File | Purpose |
|---|---|
| `app.py` | 🌐 Flask REST API (12 routes for auth, vitals, dashboard, readings) |
| `database.py` | 💾 JSON storage: user accounts, password hashing, reading persistence, summary calculations |
| `serial_reader.py` | 🔌 Serial bridge: parses ESP32 output, maintains live sensor state |
| `health_data.json` | 📊 Persistent database: user accounts + readings |
| `requirements.txt` | 📦 Python dependencies: Flask, PySerial |
| `venv/` | 🐍 Local virtual environment (recreate from requirements.txt) |

**Key Endpoints:**
- `POST /api/auth/signup` — Create account with unique username
- `POST /api/auth/login` — Authenticate and create session
- `GET /api/dashboard/data` — Return user profile + saved readings + summary
- `POST /api/reading/save` — Save current vitals to account
- `GET /api/vitals` — Stream live sensor state
- `POST /api/serial/write` — Send command to ESP32 (ON/OFF/RETAKE)

---

### 🌐 Frontend (`frontend/`)

| File | Purpose |
|---|---|
| `login.html` | 🔓 Dedicated login page |
| `signup.html` | ✍️ Dedicated signup page (enforces unique usernames) |
| `index.html` | 📊 Live dashboard (current vitals + measurement controls) |
| `history.html` | 📈 History & analysis page (trends, stats, record list) |
| `auth.js` | 🔐 Login/signup form handler (calls /api/auth/* endpoints) |
| `app.js` | 📊 Dashboard logic (poll vitals, render UI, save readings) |
| `history.js` | 📈 History logic (load records, generate charts, compute summaries) |
| `style.css` | 🎨 Shared styling (glassmorphism dark theme) |

---

## 💾 Data Model

### User Account

```json
{
  "20260503_144801_144129": {
    "username": "utkarsh",
    "username_normalized": "utkarsh",
    "password_hash": "scrypt:32768:8:1$...",
    "created_at": "2026-05-03T14:48:01.289829",
    "readings": {
      "vitals": [
        {
          "timestamp": "2026-05-03T14:50:12.345678",
          "heart_rate": 72,
          "spo2": 98,
          "temperature_c": 36.5
        }
      ]
    }
  }
}
```

### Uniqueness Index

```json
{
  "username_index": {
    "utkarsh": "20260503_144801_144129"
  }
}
```

---

## 🔌 Backend API Routes

| Route | Method | Purpose | Auth Required |
|---|---|---|---|
| `/login` | GET | 🔓 Open login page | ❌ |
| `/signup` | GET | ✍️ Open signup page | ❌ |
| `/dashboard` | GET | 📊 Open live dashboard | ✅ Redirects to /login |
| `/history` | GET | 📈 Open history page | ✅ Redirects to /login |
| `/api/auth/signup` | POST | 🔑 Create account | ❌ |
| `/api/auth/login` | POST | 🔓 Authenticate | ❌ |
| `/api/auth/logout` | POST | 🚪 End session | ✅ |
| `/api/auth/current` | GET | 👤 Check session user | ❌ |
| `/api/vitals` | GET | 📊 Stream live sensor state | ❌ |
| `/api/dashboard/data` | GET | 📈 Get user profile + readings + summary | ✅ |
| `/api/reading/save` | POST | 💾 Save current vitals to account | ✅ |
| `/api/serial/write` | POST | 🔌 Send command to ESP32 | ❌ |

---

## 🚀 Complete Setup Guide

### ✅ Phase 1: Prepare ESP32 Firmware (5 min)

**Steps:**

1. **Open PlatformIO**
   - [ ] Launch VS Code with PlatformIO extension
   - [ ] Open this project folder

2. **Verify board & port configuration** in `platformio.ini`
   ```ini
   board = esp32doit-devkit-v1        # ← Your board
   upload_port = COM10                 # ← Adjust to your ESP32 port
   monitor_port = COM10                # ← Same as upload_port
   monitor_speed = 115200              # ← Do NOT change
   ```

3. **Build & Upload**
   - [ ] Connect ESP32 to computer via USB
   - [ ] Click **PlatformIO: Build** (bottom bar)
   - [ ] If build succeeds, click **PlatformIO: Upload**
   - [ ] Wait for "Uploading ." messages to complete
   - [ ] ✅ Firmware is now on your ESP32

**💡 Tip:** Use **PlatformIO: Monitor** (Ctrl+Alt+M) to see ESP32 serial output

---

### ✅ Phase 2: Wire Sensors to I2C Bus (3 min)

**I2C Bus Pins on ESP32:** `GPIO 21 (SDA)` and `GPIO 22 (SCL)`

#### MAX30102 Wiring

| MAX30102 Pin | ESP32 Pin | Color (typical) |
|---|---|---|
| VCC | 3V3 | Red |
| GND | GND | Black |
| SDA | GPIO 21 | Green |
| SCL | GPIO 22 | Yellow |

#### GY-906 / MLX90614 Wiring

| GY-906 Pin | ESP32 Pin | Color (typical) |
|---|---|---|
| VCC | 3V3 | Red |
| GND | GND | Black |
| SDA | GPIO 21 | Green |
| SCL | GPIO 22 | Yellow |

**⚠️ Important:** Both sensors share the **same I2C bus** (GPIO 21 & 22)

#### OLED Display (Optional)

| OLED Pin | ESP32 Pin |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO 21 |
| SCL | GPIO 22 |

---

### ✅ Phase 3: Set Up Backend (5 min)

**Windows Command Prompt / PowerShell:**

```batch
REM Navigate to backend folder
cd backend

REM Create Python virtual environment
python -m venv venv

REM Activate it
venv\Scripts\activate
REM You should see (venv) in your terminal prompt

REM Install dependencies
pip install -r requirements.txt

REM Start Flask server
python app.py
```

**Expected output:**
```
WARNING: This is a development server. Do not use it in production.
Running on http://127.0.0.1:5000
```

**⚠️ If serial port not found:** The backend tried COM10 but your ESP32 may be on a different port
- [ ] Run `python -c "from serial.tools import list_ports; print([p.device for p in list_ports.comports()])"`
- [ ] Update `SERIAL_PORT` environment variable: `set SERIAL_PORT=COM3` (Windows) or `export SERIAL_PORT=/dev/ttyUSB0` (Linux)
- [ ] Restart `python app.py`

---

### ✅ Phase 4: Access Web App (2 min)

Open your browser and navigate to these pages:

| Page | URL | Action |
|---|---|---|
| **Login** | `http://127.0.0.1:5000/login` | Log in with existing account |
| **Signup** | `http://127.0.0.1:5000/signup` | Create new account |
| **Dashboard** | `http://127.0.0.1:5000/dashboard` | View live vitals (requires login) |
| **History** | `http://127.0.0.1:5000/history` | View saved records & trends (requires login) |

1. **Create Account**
   - [ ] Go to `/signup`
   - [ ] Enter username (3–100 characters, must be unique)
   - [ ] Enter password (minimum 6 characters)
   - [ ] Click **Signup**
   - [ ] ✅ Redirected to dashboard

---

### ✅ Phase 5: Take Your First Reading (3 min)

1. **Start Measurement**
   - [ ] Click **ON** button on dashboard
   - [ ] Wait for "Place finger" message on OLED

2. **Place Finger on Sensor**
   - [ ] Gently place your finger on the MAX30102 sensor (red LED on top)
   - [ ] Keep it steady
   - [ ] OLED will show: `HR: Calculating | SpO2: Calculating | Temp: Calculating`
   - [ ] Wait ~5 seconds for stabilization

3. **Save the Reading**
   - [ ] When status shows "Stable" (green), click **Save Reading**
   - [ ] You'll see: `✓ Reading #1 saved`
   - [ ] ✅ Reading is now in your account history

4. **View History**
   - [ ] Click **History** link (top bar)
   - [ ] See your saved reading, average stats, and trend chart

---

## ⚙️ Environment Configuration

### PlatformIO (`platformio.ini`)

```ini
[env:esp32doit-devkit-v1]
platform = espressif32
board = esp32doit-devkit-v1
framework = arduino
lib_deps =
  adafruit/Adafruit SSD1306
  adafruit/Adafruit GFX Library
  sparkfun/SparkFun MAX3010x Pulse and Proximity Sensor Library
  adafruit/Adafruit MLX90614 Library
upload_port = COM10              # ← Change if needed
monitor_port = COM10             # ← Match upload_port
monitor_speed = 115200
```

### Backend Flask (`backend/app.py`)

```python
SERIAL_PORT = os.getenv("SERIAL_PORT", "COM10")      # ← Override via env
SERIAL_BAUD = int(os.getenv("SERIAL_BAUD", "115200"))
app.secret_key = os.getenv("FLASK_SECRET", "dev_secret_key_change_in_production")
```

---

## 🆘 Troubleshooting

### ❌ Problem: Firmware won't upload

**Solution:**
- [ ] Check ESP32 is connected via USB (Device Manager should show COM port)
- [ ] Try pressing **BOOT** button on ESP32 while uploading
- [ ] Verify `upload_port` in `platformio.ini` matches Device Manager
- [ ] Try a different USB cable

### ❌ Problem: "Serial port not found"

**Solution:**
- [ ] Unplug ESP32, wait 2 seconds, plug back in
- [ ] Run: `python -c "from serial.tools import list_ports; print([p.device for p in list_ports.comports()])"`
- [ ] If port shows (e.g., `COM3`), set environment variable before running backend:
  ```bash
  set SERIAL_PORT=COM3   # Windows
  python app.py
  ```

### ❌ Problem: Sensors not detected on OLED

**Solution:**
- [ ] Verify I2C wiring: SDA to GPIO 21, SCL to GPIO 22
- [ ] Check for loose connections
- [ ] Use PlatformIO Monitor to see error messages: `Ctrl+Alt+M`
- [ ] If "MAX30102 not found" → sensor may need power reset

### ❌ Problem: "Username already exists" on signup

**Solution:**
- [ ] Choose a different username (usernames are case-insensitive and must be unique)
- [ ] To reuse a username, delete the account from `backend/health_data.json` (caution: loses all readings)

### ❌ Problem: Readings not saving

**Solution:**
- [ ] Verify you're logged in (check dashboard header shows your username)
- [ ] Make sure status shows "Stable" (green) before clicking Save
- [ ] Check browser console (F12) for error messages
- [ ] Restart Flask backend if needed

### ❌ Problem: Finger not detected after placing on sensor

**Solution:**
- [ ] Make sure you have enough skin contact with the sensor
- [ ] Try a different finger
- [ ] Wait for IR sensor to warm up (~10 seconds after startup)
- [ ] Check LED brightness on MAX30102 (should glow red)

---

## 🚀 Future Roadmap

### Phase 2 (v1.1) — Enhanced Analytics
- [ ] 📅 Date-range filters on history page
- [ ] 📊 Per-day / per-week / per-month trend summaries
- [ ] 🎯 Threshold-based alerts for abnormal vitals
- [ ] 📥 Export readings to CSV/PDF

### Phase 3 (v1.2) — Data Persistence
- [ ] 🗄️ Replace JSON with SQLite for better scalability
- [ ] 🔍 Indexed queries for faster history lookups
- [ ] 🔄 Data migration script from JSON to SQL

### Phase 4 (v2.0) — Account & Sharing
- [ ] 👤 User profile editing & password reset
- [ ] 👨‍⚕️ Doctor / Admin roles for multi-user review
- [ ] 🔗 Share readings with specific users
- [ ] 📧 Email notifications for abnormal readings

### Phase 5 (v3.0) — Cloud & Mobile
- [ ] ☁️ AWS / Firebase cloud sync for remote access
- [ ] 📱 Mobile app (React Native / Flutter)
- [ ] 🌍 Multi-device support (sync across devices)
- [ ] 🔐 End-to-end encryption for sensitive health data

---

## 📝 License

This project is provided as-is for educational and personal use.

---

## 🤝 Support & Contribution

- 🐛 Found a bug? Check existing GitHub issues or create a new one
- 💡 Have an idea? Open a discussion or pull request
- 📚 Questions? Review the troubleshooting section or consult the code comments

---

**Built with ❤️ for health monitoring enthusiasts.**
