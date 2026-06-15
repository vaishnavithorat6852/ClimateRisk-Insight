# 🌍 ClimateRisk Insight – AI-Powered Climate Financial Risk Assessment

ClimateRisk Insight is a state-of-the-art web application designed to evaluate corporate assets and operational risk profiles against physical and transition climate exposures. Powered by live meteorological data streams, the portal calculates dynamic risk factors, estimates transition resilience, and exports professional PDF reports.

---

## ✨ Features

### 1. 🌦️ Real-time Weather Integration
* **Live Station Feeds**: Automatically fetches current temperature, precipitation, wind speed, and humidity for the company's headquarters via the Open-Meteo API.
* **Smart Offline Fallback**: Features an automated seasonal and diurnal weather simulator to guarantee smooth operation without network access.
* **Meteorological Adjustments**: Automatically applies risk score adjustments based on live conditions (e.g. extreme heat stress, heavy rainfall flooding, or high winds).

### 2. 📊 Portfolio Risk Analytics
* **Dynamic Chart.js Visualizations**: Aggregates risk distributions, average risk factor impacts, monthly velocities, and sector comparisons.
* **Live Refresh Polling**: Polling loop refreshes charts automatically every 5 seconds to reflect live weather data shifts.
* **Micro-drift Animations**: Applies subtle fluctuations to AJAX data to create an active, real-time tracking interface.

### 3. 🛡️ Security Hardening
* **CSRF Protection**: Form inputs and AJAX delete endpoints are fully protected using Flask-WTF.
* **NoSQL Injection Guard**: Strict type casting on inputs prevents database exploitation.
* **HTTP Security Headers**: Injects Content-Security-Policy (CSP), X-Frame-Options, and X-Content-Type-Options headers.
* **Auth Protection**: Secure operator registration and login with Werkzeug password hashing.

### 4. 📄 Professional PDF Reports
* Generates on-demand financial risk summaries including corporate profiles, weather indices, and actionable mitigation action plans.

---

## 🛠️ Technology Stack

* **Frontend**: HTML5 (Semantic), Vanilla CSS (Glassmorphism design system), Bootstrap 5, Chart.js, Bootstrap Icons.
* **Backend**: Python (Flask framework).
* **Database**: SQLite (local fallback engine) and MongoDB (production NoSQL store).
* **APIs**: Open-Meteo weather API (no key required).

---

## 🚀 Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/vaishnavithorat6852/Focus-Track.git
cd Focus-Track
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
python app.py
```

### 4. Open in Your Browser
Open your browser and navigate to:
👉 **`http://127.0.0.1:5001`**

---

## 📁 File Structure

```text
ClimateRisk-Insight/
├── app.py                  # Monolithic Flask server (API, logic, and SQLite fallback schemas)
├── report_generator.py     # PDF generation handler using ReportLab
├── requirements.txt        # Python package dependencies
├── config.py               # Session configurations
├── test_security.py        # Security verification test suite
├── static/
│   └── css/
│       └── style.css       # Light & Dark theme glassmorphic styling
└── templates/
    ├── base.html           # Brand header, layout, and sidebar
    ├── login.html          # Authentication page
    ├── dashboard.html      # Gauges, activity log, and lines charts
    ├── assessment.html     # Input forms and Live meteorology preview box
    ├── results.html        # Detailed appraisal and weather adjustments
    ├── history.html        # Searchable and filterable record tables
    └── analytics.html      # Real-time portfolio charts and live widgets
```

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

@2026 ClimateRisk Insight. All Rights Reserved.
