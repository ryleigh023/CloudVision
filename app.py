import os
import io
import csv
import json
from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
from textblob import TextBlob

app = Flask(__name__)

# ── Load master dataset ──────────────────────────────────────────────────────
DF = pd.read_csv(
    "Social_Media_Sentiment_Analysis_AI_Trends_2026.csv", encoding="latin1"
)
DF["posted_datetime"] = pd.to_datetime(DF["posted_datetime"], errors="coerce")
DF["date"] = DF["posted_datetime"].dt.to_period("M").astype(str)

EMOTIONS = ["Happy", "Sad", "Angry", "Fear", "Neutral"]
PLATFORMS = sorted(DF["platform"].unique().tolist())


# ── Sentiment helper ─────────────────────────────────────────────────────────
def blob_sentiment(text):
    if not text or pd.isna(text):
        return {"label": "Neutral", "polarity": 0.0, "subjectivity": 0.0, "score": 0.0}
    b = TextBlob(str(text))
    p = b.sentiment.polarity
    s = b.sentiment.subjectivity
    label = "Positive" if p > 0.05 else "Negative" if p < -0.05 else "Neutral"
    return {"label": label, "polarity": round(p, 3), "subjectivity": round(s, 3),
            "score": round(abs(p), 3)}


# ── Dashboard data (real dataset) ────────────────────────────────────────────
def build_dashboard():
    sentiment_counts = DF["sentiment_label"].value_counts().to_dict()
    platform_counts  = DF["platform"].value_counts().to_dict()
    topic_counts     = DF["topic_category"].value_counts().head(8).to_dict()

    # Emotion wheel per platform
    ew_raw = (DF.groupby(["platform", "emotion_label"])
               .size().unstack(fill_value=0))
    emotion_wheel = {}
    for plat in PLATFORMS:
        row = ew_raw.loc[plat] if plat in ew_raw.index else {}
        emotion_wheel[plat] = [int(row.get(e, 0)) for e in EMOTIONS]

    # Sentiment timeline (monthly)
    tl = (DF.groupby(["date", "sentiment_label"])
            .size().unstack(fill_value=0)
            .sort_index())
    tl_labels = tl.index.tolist()
    tl_data = {
        col: tl[col].tolist() if col in tl.columns else [0] * len(tl_labels)
        for col in ["Positive", "Neutral", "Negative"]
    }

    # Avg engagement by sentiment
    eng = DF.groupby("sentiment_label")["engagement_score"].mean().round(3).to_dict()

    # Toxicity stats
    tox_avg = round(float(DF["toxicity_score"].mean()), 3)
    sarcasm_pct = round(float(DF["sarcasm_detected"].sum() / len(DF) * 100), 1)

    # Top posts
    top = (DF.nlargest(5, "engagement_score")
             [["post_text", "platform", "sentiment_label", "engagement_score",
               "emotion_label", "toxicity_score"]]
             .fillna("").to_dict("records"))

    return {
        "total_posts": len(DF),
        "sentiment_counts": sentiment_counts,
        "platform_counts": platform_counts,
        "topic_counts": topic_counts,
        "emotion_wheel": emotion_wheel,
        "emotions": EMOTIONS,
        "platforms": PLATFORMS,
        "timeline_labels": tl_labels,
        "timeline_data": tl_data,
        "eng_by_sentiment": eng,
        "tox_avg": tox_avg,
        "sarcasm_pct": sarcasm_pct,
        "top_posts": top,
    }


DASHBOARD = build_dashboard()


# ── Routes ───────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html", stats=DASHBOARD)


@app.route("/analyze", methods=["POST"])
def analyze():
    text = (request.get_json() or {}).get("text", "")
    return jsonify(blob_sentiment(text))


@app.route("/upload-csv", methods=["POST"])
def upload_csv():
    file = request.files.get("file")
    if not file:
        return jsonify({"error": "No file"}), 400
    try:
        raw = file.read().decode("utf-8", errors="replace")
        reader = csv.DictReader(io.StringIO(raw))
        rows = list(reader)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    # Find text column (common names)
    text_col = None
    for candidate in ["post_text", "text", "content", "message", "body", "tweet", "comment"]:
        if any(candidate.lower() == h.lower() for h in reader.fieldnames or []):
            text_col = next(h for h in reader.fieldnames if h.lower() == candidate.lower())
            break
    if not text_col and reader.fieldnames:
        text_col = reader.fieldnames[0]

    results = []
    counts = {"Positive": 0, "Neutral": 0, "Negative": 0}
    for row in rows[:500]:  # cap at 500
        text = row.get(text_col, "")
        s = blob_sentiment(text)
        counts[s["label"]] += 1
        results.append({**row, "bv_sentiment": s["label"],
                        "bv_polarity": s["polarity"], "bv_subjectivity": s["subjectivity"]})

    return jsonify({
        "text_col": text_col,
        "total": len(results),
        "counts": counts,
        "preview": results[:10],   # first 10 rows for table
        "all": results,            # full for export
    })


@app.route("/export", methods=["POST"])
def export():
    data = request.get_json() or {}
    mode = data.get("mode", "summary")     # "summary" or "full"
    source = data.get("source", "dataset") # "dataset" or "upload"
    rows_data = data.get("rows", [])

    buf = io.StringIO()

    if mode == "summary":
        writer = csv.writer(buf)
        writer.writerow(["BrandVoice — Sentiment Report"])
        writer.writerow([])
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Total Posts", DASHBOARD["total_posts"]])
        for k, v in DASHBOARD["sentiment_counts"].items():
            writer.writerow([f"Sentiment: {k}", v])
        for k, v in DASHBOARD["platform_counts"].items():
            writer.writerow([f"Platform: {k}", v])
        writer.writerow(["Avg Toxicity Score", DASHBOARD["tox_avg"]])
        writer.writerow(["Sarcasm Detected %", f"{DASHBOARD['sarcasm_pct']}%"])
        writer.writerow([])
        writer.writerow(["Top Posts"])
        writer.writerow(["Platform", "Sentiment", "Emotion", "Engagement", "Text"])
        for p in DASHBOARD["top_posts"]:
            writer.writerow([p["platform"], p["sentiment_label"], p["emotion_label"],
                             p["engagement_score"], p["post_text"][:120]])
    else:
        # full uploaded rows
        if rows_data:
            fieldnames = list(rows_data[0].keys())
            writer = csv.DictWriter(buf, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows_data)

    buf.seek(0)
    return send_file(
        io.BytesIO(buf.getvalue().encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name="brandvoice_report.csv",
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    app.run(debug=True, port=port)
