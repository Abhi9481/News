# 📰 NewsFlash – Live Google News App

A real-time news website powered by **Google News RSS** — no API key needed.
Fetches live headlines every 5 minutes across categories, countries, and Indian states.

---

## 🚀 Quick Start

### Step 1 — Install Python (if not already)
Download from https://python.org (version 3.8+)

### Step 2 — Open Terminal / Command Prompt
```
Windows:  Press Win+R → type cmd → Enter
Mac:      Cmd+Space → type Terminal → Enter
```

### Step 3 — Navigate to this folder
```bash
cd path/to/newsapp
```

### Step 4 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 5 — Run the app
```bash
python app.py
```

### Step 6 — Open in browser
```
http://localhost:5000
```

---

## ✨ Features

| Feature | Details |
|---|---|
| 📡 Live News | Fetches directly from Google News RSS — no API key |
| 🗂️ 9 Categories | Top Stories, World, Sports, Tech, Business, Entertainment, Health, Science, Politics |
| 🌍 14 Countries | India, USA, UK, Australia, Canada, Singapore, Germany, France, Japan, China, Brazil, UAE, Pakistan, South Africa |
| 📍 State/Region | 30 Indian states + 13 US states filter |
| 📅 Date Filter | Browse past news — future dates are blocked |
| 🔄 Auto Refresh | Refreshes every 5 minutes automatically |
| 📖 Full Article | Click any card → opens full article with image scraped from source |
| 📱 Responsive | Works on mobile, tablet, and desktop |

---

## 📁 Project Structure

```
newsapp/
├── app.py              ← Flask backend (Google News RSS + article scraper)
├── requirements.txt    ← Python dependencies
├── README.md           ← This file
└── static/
    └── index.html      ← Full frontend (HTML + CSS + JS)
```

---

## 🔧 How It Works

1. **Top navbar** — click any category tab (Sports, Technology, etc.) → top 10 live articles load instantly
2. **Country dropdown** — select any of 14 countries → news switches to that country's Google News feed
3. **State/Region dropdown** — for India (30 states) and USA (13 states), filter to local news
4. **Date picker** — past dates show historical news; future dates show an error
5. **Click any card** → a modal opens with the full article text + image scraped from the original website
6. **Auto-refresh** — news updates every 5 minutes (timer shown top right)

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| `Port already in use` | Run `python app.py --port 5001` and open `localhost:5001` |
| No news showing | Check internet connection; Google News RSS requires internet access |
| Images not loading | Some news sites block image hotlinking — this is normal |
| Article text missing | Some sites block scraping; click "Open Original Article" instead |

---

## 📝 Notes

- Google News RSS is free and requires no API key
- Article scraping respects each website's public HTML
- The app caches nothing — every request is fresh from Google News
- For best results, run on a stable internet connection
