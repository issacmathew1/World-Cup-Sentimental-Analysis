"""
Match Sentiment Analyzer
=========================
Enter two teams -> fetches YouTube comments + news articles about that match
-> runs sentiment analysis on every review -> returns an overall match verdict
plus a per-review breakdown.

Environment variables required:
  YOUTUBE_API_KEY   - from https://console.cloud.google.com (YouTube Data API v3)
  NEWS_API_KEY      - free tier key from https://newsapi.org

Optional:
  SENTIMENT_MODEL   - Hugging Face model id or local folder path
                      (default: cardiffnlp/twitter-roberta-base-sentiment-latest)
"""

import os
import re
import time

from flask import Flask, render_template, request, jsonify
import requests
from googleapiclient.discovery import build
from transformers import pipeline
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

os.environ.setdefault("USE_TF", "0")  # avoid loading TensorFlow alongside torch

YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()
NEWS_API_KEY = os.environ.get("NEWS_API_KEY", "").strip()

# Check for placeholder values and treat them as empty
if YOUTUBE_API_KEY.startswith("YOUR_") or YOUTUBE_API_KEY == "your_youtube_api_key":
    YOUTUBE_API_KEY = ""
if NEWS_API_KEY.startswith("YOUR_") or NEWS_API_KEY == "your_news_api_key":
    NEWS_API_KEY = ""
SENTIMENT_MODEL = os.environ.get("SENTIMENT_MODEL", "cardiffnlp/twitter-roberta-base-sentiment-latest")

MAX_YOUTUBE_VIDEOS = 5
MAX_COMMENTS_PER_VIDEO = 60
MAX_NEWS_ARTICLES = 10

LABEL_MAP = {
    "negative": "negative", "LABEL_0": "negative",
    "neutral": "neutral", "LABEL_1": "neutral",
    "positive": "positive", "LABEL_2": "positive",
}

app = Flask(__name__)

print(f"Loading sentiment model: {SENTIMENT_MODEL} ...")
sentiment_model = pipeline(
    "sentiment-analysis",
    model=SENTIMENT_MODEL,
    truncation=True,
    max_length=128,
    device=-1,  # CPU; change to 0 if you have a working GPU
)
print("Model loaded.")

youtube = None
if YOUTUBE_API_KEY:
    youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clean_text(text):
    text = str(text)
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    text = re.sub(r"[^A-Za-z0-9\s.,!?']", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fetch_youtube_reviews(query):
    """Search for match videos, pull comments from each. Returns list of review dicts."""
    if youtube is None:
        return []

    reviews = []
    try:
        search_response = youtube.search().list(
            part="snippet", q=f"{query} highlights reaction",
            type="video", maxResults=MAX_YOUTUBE_VIDEOS, order="relevance",
        ).execute()
    except Exception as e:
        print("YouTube search failed:", e)
        return []

    for item in search_response.get("items", []):
        video_id = item["id"]["videoId"]
        video_title = item["snippet"]["title"]
        try:
            comments_response = youtube.commentThreads().list(
                part="snippet", videoId=video_id,
                maxResults=MAX_COMMENTS_PER_VIDEO, textFormat="plainText", order="relevance",
            ).execute()
        except Exception as e:
            print(f"Skipping video {video_id}: {e}")
            continue

        for c in comments_response.get("items", []):
            snippet = c["snippet"]["topLevelComment"]["snippet"]
            text = clean_text(snippet["textDisplay"])
            if len(text) > 5:
                reviews.append({
                    "text": text,
                    "source": "youtube",
                    "source_name": video_title,
                    "likes": snippet.get("likeCount", 0),
                })

    return reviews


def fetch_news_reviews(query):
    """Search news articles about the match. Returns list of review dicts (one per article)."""
    if not NEWS_API_KEY:
        return []

    reviews = []
    try:
        response = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": query,
                "sortBy": "relevancy",
                "pageSize": MAX_NEWS_ARTICLES,
                "language": "en",
                "apiKey": NEWS_API_KEY,
            },
            timeout=10,
        )
        data = response.json()
    except Exception as e:
        print("News fetch failed:", e)
        return []

    if data.get("status") != "ok":
        print("News API error:", data.get("message"))
        return []

    for article in data.get("articles", []):
        title = article.get("title") or ""
        description = article.get("description") or ""
        text = clean_text(f"{title}. {description}")
        if len(text) > 5:
            reviews.append({
                "text": text,
                "source": "news",
                "source_name": article.get("source", {}).get("name", "News"),
                "url": article.get("url", ""),
            })

    return reviews


def analyze_reviews(reviews):
    """Run sentiment model over every review and attach predictions."""
    if not reviews:
        return reviews

    texts = [r["text"] for r in reviews]
    results = sentiment_model(texts, batch_size=8, truncation=True, max_length=128)

    for review, result in zip(reviews, results):
        review["sentiment"] = LABEL_MAP.get(result["label"], result["label"])
        review["confidence"] = round(float(result["score"]), 3)

    return reviews


def summarize_match(reviews):
    """Build the overall match verdict from individual review sentiments."""
    total = len(reviews)
    if total == 0:
        return {
            "total_reviews": 0,
            "positive_pct": 0, "neutral_pct": 0, "negative_pct": 0,
            "verdict_label": "No data", "verdict_score": 0,
        }

    counts = {"positive": 0, "neutral": 0, "negative": 0}
    for r in reviews:
        counts[r["sentiment"]] = counts.get(r["sentiment"], 0) + 1

    positive_pct = round(100 * counts["positive"] / total, 1)
    neutral_pct = round(100 * counts["neutral"] / total, 1)
    negative_pct = round(100 * counts["negative"] / total, 1)

    # verdict_score: -100 (universally panned) to +100 (universally loved)
    verdict_score = round(100 * (counts["positive"] - counts["negative"]) / total, 1)

    if verdict_score >= 40:
        verdict_label = "Fans loved it"
    elif verdict_score >= 10:
        verdict_label = "Mostly positive reaction"
    elif verdict_score > -10:
        verdict_label = "Mixed reaction"
    elif verdict_score > -40:
        verdict_label = "Mostly negative reaction"
    else:
        verdict_label = "Fans panned it"

    return {
        "total_reviews": total,
        "positive_pct": positive_pct,
        "neutral_pct": neutral_pct,
        "negative_pct": negative_pct,
        "verdict_label": verdict_label,
        "verdict_score": verdict_score,
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json(force=True)
    team_a = (data.get("team_a") or "").strip()
    team_b = (data.get("team_b") or "").strip()

    if not team_a or not team_b:
        return jsonify({"error": "Please provide both team names."}), 400

    query = f"{team_a} vs {team_b}"
    start = time.time()

    reviews = []
    reviews.extend(fetch_youtube_reviews(query))
    reviews.extend(fetch_news_reviews(query))

    if not reviews:
        return jsonify({
            "error": (
                "No reviews found. Check that YOUTUBE_API_KEY / NEWS_API_KEY are set, "
                "or try different team names."
            )
        }), 404

    reviews = analyze_reviews(reviews)
    summary = summarize_match(reviews)

    elapsed = round(time.time() - start, 1)
    print(f"Analyzed {len(reviews)} reviews for '{query}' in {elapsed}s")

    return jsonify({
        "query": query,
        "summary": summary,
        "reviews": reviews,
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
