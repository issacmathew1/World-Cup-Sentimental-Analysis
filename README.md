# Match Sentiment

Enter two teams, get a sentiment verdict on the match drawn from YouTube comments
and news coverage.

## What it does

1. You enter `Team A` and `Team B`
2. The backend searches YouTube for highlight/reaction videos about that match
   and pulls comments from them
3. It searches news coverage of the match via NewsAPI (title + description per article)
4. Every piece of text — comment or article snippet — is run through a sentiment
   model (`cardiffnlp/twitter-roberta-base-sentiment-latest` by default)
5. You get:
   - An overall **verdict score** (-100 to +100) and label ("Fans loved it", "Mixed reaction", etc.)
   - A **possession bar** showing the positive/neutral/negative split
   - The full list of individual reviews, each tagged with its sentiment, source, and confidence

## Setup

```bash
pip install -r requirements.txt
```

Set your API keys as environment variables or in a `.env` file before running:

```bash
export YOUTUBE_API_KEY="YOUR_YOUTUBE_API_KEY"
export NEWS_API_KEY="YOUR_NEWS_API_KEY"
```

- **YouTube key**: free, from https://console.cloud.google.com — enable "YouTube Data API v3", create an API key
- **News key**: free tier, from https://newsapi.org — sign up, copy your key

(The app still runs with only one of the two keys set — it just pulls reviews from whichever source has a key.)

## Run it

```bash
python app.py
```

Then open http://localhost:5000 in your browser.

## Using your own fine-tuned model instead

If you have a fine-tuned sentiment model (e.g., from the Colab notebook), point
the app at it instead of the generic pretrained one:

```bash
export SENTIMENT_MODEL="/path/to/your/saved/model/folder"
```

The folder needs `config.json`, a tokenizer, **and the model weights file**
(`model.safetensors` or `pytorch_model.bin`) — without weights, the model can't
run inference, only describe its own architecture.

## Notes on data sources

- **YouTube**: comments are genuine real-time fan reactions, generally the
  richer signal.
- **News**: NewsAPI's free tier truncates article body text, so each article
  contributes one review built from its title + description — treat news
  sentiment as "how the headline framed it" rather than full-article nuance.
- Neither source is scraped from sites that prohibit it (e.g., no direct
  scraping of BBC/ESPN comment sections, which violates their ToS).

## Extending to a full tournament view

Right now this analyzes one match per request. To track sentiment across an
entire tournament, the natural next step is to loop this same `/api/analyze`
call across every match in a fixtures list and store results (e.g., in a
small SQLite file or just JSON files per match) so you can build a
tournament-wide dashboard on top of it.
