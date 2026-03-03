import json
import os
import logging
from datetime import date
from collections import defaultdict

from flask import Flask, render_template, request, jsonify

# ─────────────────────────────────────────────────────────────
#  App factory
# ─────────────────────────────────────────────────────────────
def create_app():
    app = Flask(__name__)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    logger = logging.getLogger(__name__)

    # DATA_FILE can be overridden via env var for Render persistent disk
    # e.g. DATA_FILE=/var/data/data.json
    DATA_FILE = os.environ.get(
        "DATA_FILE",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
    )

    def load_data():
        if not os.path.exists(DATA_FILE):
            return {"daily_practice": [], "exams": []}
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("Failed to read data file: %s", exc)
            return {"daily_practice": [], "exams": []}

    def save_data(data):
        try:
            tmp = DATA_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp, DATA_FILE)   # atomic rename
        except OSError as exc:
            logger.error("Failed to write data file: %s", exc)
            raise

    def bad_request(msg):
        return jsonify({"status": "error", "message": msg}), 400

    # ── Pages ────────────────────────────────────────────────
    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/log")
    def log():
        return render_template("log.html")

    @app.route("/dashboard")
    def dashboard():
        return render_template("dashboard.html")

    # Render health check
    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    # ── API: log practice ────────────────────────────────────
    @app.route("/api/log_practice", methods=["POST"])
    def log_practice():
        payload = request.get_json(silent=True)
        if not payload:
            return bad_request("Invalid or missing JSON body")
        entry = {
            "date":         str(payload.get("date") or date.today()),
            "type":         "practice",
            "qa_questions": int(payload.get("qa_questions", 0)),
            "varc_sets":    int(payload.get("varc_sets", 0)),
            "lrdi_sets":    int(payload.get("lrdi_sets", 0)),
            "hours":        float(payload.get("hours", 0)),
            "notes":        str(payload.get("notes", "")),
        }
        data = load_data()
        data["daily_practice"].append(entry)
        save_data(data)
        logger.info("Practice logged for %s", entry["date"])
        return jsonify({"status": "ok"}), 201

    # ── API: log exam ────────────────────────────────────────
    @app.route("/api/log_exam", methods=["POST"])
    def log_exam():
        payload = request.get_json(silent=True)
        if not payload:
            return bad_request("Invalid or missing JSON body")
        subjects = payload.get("subjects", [])
        if not subjects:
            return bad_request("At least one subject is required")
        clean_subjects = []
        for s in subjects:
            if s.get("subject") not in ("QA", "VARC", "LRDI"):
                return bad_request(f"Unknown subject: {s.get('subject')}")
            clean_subjects.append({
                "subject":     s["subject"],
                "total":       int(s.get("total", 0)),
                "attempted":   int(s.get("attempted", 0)),
                "correct":     int(s.get("correct", 0)),
                "incorrect":   int(s.get("incorrect", 0)),
                "unattempted": int(s.get("unattempted", 0)),
                "marks":       float(s.get("marks", 0)),
            })
        entry = {
            "date":     str(payload.get("date") or date.today()),
            "type":     "exam",
            "name":     str(payload.get("name", "Untitled Exam")),
            "subjects": clean_subjects,
        }
        data = load_data()
        data["exams"].append(entry)
        save_data(data)
        logger.info("Exam '%s' logged for %s", entry["name"], entry["date"])
        return jsonify({"status": "ok"}), 201

    # ── API: raw data ────────────────────────────────────────
    @app.route("/api/get_data")
    def get_data():
        return jsonify(load_data())

    # ── API: analytics ───────────────────────────────────────
    @app.route("/api/analytics")
    def analytics():
        data     = load_data()
        exams    = data.get("exams", [])
        practice = data.get("daily_practice", [])

        practice_by_date = defaultdict(lambda: {"qa": 0, "varc_sets": 0, "lrdi_sets": 0})
        for p in practice:
            d = p["date"]
            practice_by_date[d]["qa"]        += p.get("qa_questions", 0)
            practice_by_date[d]["varc_sets"] += p.get("varc_sets", 0)
            practice_by_date[d]["lrdi_sets"] += p.get("lrdi_sets", 0)

        exam_by_date = defaultdict(lambda: {
            "attempted": 0, "correct": 0, "incorrect": 0,
            "unattempted": 0, "marks": 0, "count": 0,
        })
        subject_exam_data = defaultdict(lambda: defaultdict(lambda: {
            "attempted": 0, "correct": 0, "incorrect": 0,
            "unattempted": 0, "marks": 0,
        }))

        for e in exams:
            d = e["date"]
            for subj in e.get("subjects", []):
                s = subj["subject"]
                for key in ("attempted", "correct", "incorrect", "unattempted", "marks"):
                    subject_exam_data[s][d][key] += subj.get(key, 0)
                    exam_by_date[d][key]          += subj.get(key, 0)
            exam_by_date[d]["count"] += 1

        sorted_exams = sorted(exams, key=lambda x: x["date"])
        last5 = sorted_exams[-5:]
        last5_avg = {"marks": 0, "correct": 0, "accuracy": 0}
        if last5:
            tot_marks = tot_correct = tot_attempted = 0
            for e in last5:
                for s in e.get("subjects", []):
                    tot_marks     += s.get("marks", 0)
                    tot_correct   += s.get("correct", 0)
                    tot_attempted += s.get("attempted", 0)
            last5_avg["marks"]    = round(tot_marks   / len(last5), 1)
            last5_avg["correct"]  = round(tot_correct / len(last5), 1)
            last5_avg["accuracy"] = round(
                (tot_correct / tot_attempted * 100) if tot_attempted > 0 else 0, 1
            )

        accuracy_trend = [
            {
                "date":     d,
                "accuracy": round((v["correct"] / v["attempted"] * 100) if v["attempted"] > 0 else 0, 1),
                "marks":    v["marks"],
            }
            for d, v in sorted(exam_by_date.items())
        ]

        subject_breakdown = {}
        for subj, dates in subject_exam_data.items():
            tot_correct   = sum(v["correct"]   for v in dates.values())
            tot_attempted = sum(v["attempted"] for v in dates.values())
            tot_marks     = sum(v["marks"]     for v in dates.values())
            subject_breakdown[subj] = {
                "total_correct":   tot_correct,
                "total_attempted": tot_attempted,
                "total_marks":     tot_marks,
                "accuracy":        round(
                    (tot_correct / tot_attempted * 100) if tot_attempted > 0 else 0, 1
                ),
                "trend": [{"date": d, **v} for d, v in sorted(dates.items())],
            }

        return jsonify({
            "practice_by_date":    dict(practice_by_date),
            "exam_by_date":        {d: dict(v) for d, v in exam_by_date.items()},
            "accuracy_trend":      accuracy_trend,
            "subject_breakdown":   subject_breakdown,
            "last5_avg":           last5_avg,
            "total_exams":         len(exams),
            "total_practice_days": len(practice_by_date),
            "exam_dates":          sorted(exam_by_date.keys()),
        })

    # ── Error handlers ───────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"status": "error", "message": "Not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"status": "error", "message": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_error(e):
        logger.exception("Internal server error")
        return jsonify({"status": "error", "message": "Internal server error"}), 500

    return app


# WSGI entry point — Gunicorn imports this
app = create_app()

# Local dev only (never executed by Gunicorn)
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    app.run(host="0.0.0.0", port=port, debug=False)
