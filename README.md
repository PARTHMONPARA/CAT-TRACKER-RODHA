# 🎯 CAT Prep Tracker — Flask Web Application

A beautiful, full-featured Flask application to track your CAT exam preparation with date-wise analytics, rich graphs, and deep insights.

---

## 📋 Features

- **Daily Practice Logging** — Log QA questions solved, VARC sets, LRDI sets per day
- **Mock/Sectional Exam Logging** — Log exams with subject selection (QA / VARC / LRDI / combinations / Full Mock)
  - Per-subject: Total questions, Attempted, Correct, Incorrect, Unattempted (auto-calculated), Marks (auto-calculated: +3/−1)
- **10+ Dashboard Charts** powered by Chart.js:
  - Marks trend over time
  - Accuracy trend over time
  - Question breakdown per exam (Attempted / Correct / Incorrect / Unattempted)
  - Last 5 exams with rolling average line
  - Subject accuracy radar (QA vs VARC vs LRDI)
  - Daily QA practice line chart
  - Daily VARC + LRDI sets stacked bar chart
  - Subject-wise total marks comparison
  - Overall attempt-rate donut chart
  - Subject-wise accuracy comparison
  - Multi-subject marks trend (QA / VARC / LRDI on same chart)
- **Smart Insights** — Strongest subject, weakest subject, study consistency, overall accuracy, rolling averages
- **Live Score Preview** — Auto-calculates marks and accuracy as you fill in the exam form

---

## 🚀 Setup

### 1. Install dependencies

```bash
pip install flask
```

### 2. Run the app

```bash
cd cat_tracker
python3 app.py
```

### 3. Open in browser

```
http://localhost:5050
```

---

## 📁 Project Structure

```
cat_tracker/
├── app.py              # Flask backend + API routes
├── data.json           # Auto-created JSON database
├── README.md
└── templates/
    ├── index.html      # Home / landing page
    ├── log.html        # Daily practice & exam logging
    └── dashboard.html  # Full analytics dashboard
```

---

## 📊 Data Storage

All data is stored locally in `data.json` (auto-created on first log).

- `daily_practice` — array of practice sessions (date, qa_questions, varc_sets, lrdi_sets, hours)
- `exams` — array of exam entries with per-subject breakdown

---

## 🎨 Design

- Dark theme with gold, teal, and violet accents
- Playfair Display + DM Sans typography
- Responsive layout for mobile and desktop
- Ambient gradient backgrounds, smooth hover effects
- Chart.js 4.x with gradient fills and custom tooltips

---

## 📈 CAT Scoring Logic

- **Correct answer**: +3 marks
- **Incorrect answer**: −1 mark
- **Unattempted**: 0 marks

Marks are auto-calculated when you enter correct/incorrect counts, but can be manually overridden.
