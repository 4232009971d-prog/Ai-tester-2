# SupplyChainAI — Streamlit Dashboard

A logistics operations dashboard powered by live order data, built with
Streamlit + Plotly + the Claude API. Works with the bundled sample data
(`Sample_Orders_1200.xlsx`) or any spreadsheet you upload with the same columns.

## Required spreadsheet columns

Your `.xlsx` or `.csv` must have exactly these column headers (any row order is fine):

```
Order ID | Date | Item | Quantity | Status | Customer | Region | Revenue
```

Upload a new file anytime from the sidebar — the whole dashboard recalculates
live, no redeploy needed. If the columns don't match, the app shows an error
and falls back to the bundled sample data rather than crashing.

## Run it locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Opens at `http://localhost:8501`.

### Enabling the real AI Copilot locally

1. Get an API key from **console.anthropic.com**
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`
3. Replace the placeholder with your real key
4. Restart `streamlit run app.py` — the AI Copilot tab will show "🟢 Online"

Without a key, the AI Copilot still works in a **limited keyword-matching mode**
(try "show pending orders", "top region by revenue", etc.) — it just can't
answer open-ended questions until a key is added.

## Deploy to Streamlit Community Cloud (free, no build step)

1. Push this **entire folder** to a GitHub repo. Structure should look like:
   ```
   your-repo/
     app.py
     requirements.txt
     data/
       orders.xlsx
     .streamlit/
       secrets.toml.example   (safe to commit — it's just a template)
   ```
   **Do not** commit a real `.streamlit/secrets.toml` — it's git-ignored on
   purpose. Your actual key goes into Streamlit Cloud's secrets manager instead
   (next step).

2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub.

3. Click **"New app"** → select your repo → branch `main` → main file `app.py`
   → **Deploy**.

4. To enable the AI Copilot: open your deployed app → click **⋮ → Settings →
   Secrets** → paste:
   ```
   ANTHROPIC_API_KEY = "sk-ant-your-real-key"
   ```
   → Save. The app restarts automatically and the AI Copilot goes live.

   Every future `git push` to `main` auto-redeploys the rest of the app.

## Pages

- **📊 Dashboard** — KPIs, monthly revenue trend, revenue by region/product,
  top customers, order status mix — all computed live from whichever dataset
  is active (bundled or uploaded).
- **📦 Orders** — full searchable, filterable order table with CSV export.
- **🤖 AI Copilot** — with an API key configured, ask anything in plain
  English about revenue, regions, customers, products, or trends — Claude
  reasons over a real summary of your data (not all raw rows, to keep it fast
  and cheap). Without a key, falls back to keyword-matched canned answers.

Sidebar filters (Region / Status / Item) apply globally to the Orders page.

## Cost note

Each AI Copilot question sends a compact data summary (not the full
spreadsheet) plus your question to Claude. This keeps cost low — typically a
fraction of a cent per question — but it is a paid API, billed through your
Anthropic console account, separate from any Claude.ai subscription.

## Notes / honest limitations

- I could not run `streamlit run app.py` or test the Anthropic SDK myself
  while building this (no network access in my sandbox) — Python syntax was
  compiled and checked, and all the pandas aggregation logic was verified
  independently, but please test locally before deploying in case anything
  needs a small tweak.
- The AI Copilot reasons over **aggregated statistics**, not raw row-by-row
  data — it can't answer something like "what was order ORD00451 exactly,"
  but it's well suited to questions about totals, breakdowns, rankings, and
  trends.
- No world map / container tracking / safety-stock widgets — the spreadsheet
  format has no GPS, carrier, or stock-threshold columns to drive those
  honestly.

