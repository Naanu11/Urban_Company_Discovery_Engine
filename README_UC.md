# Urban Company discovery engine: how to run it

Run on your own computer (collection) and on GitHub / Streamlit (the app). Nothing here logs in to Urban Company or scrapes its app.

## 0. One-time setup
```
pip install -r requirements-ingest.txt
export INGEST_SALT="any-secret-text"       # Windows: set INGEST_SALT=any-secret-text
python run_ingest.py --check               # must print the CUSTOMER app title, not "Partner"
```

## 1. Put the inputs in place
| Source | What to do | Folder / key |
|---|---|---|
| Play Store | automatic, equal number of reviews per star rating | nothing to do |
| App Store | automatic (Apple's public reviews feed, a few hundred at most) | nothing to do |
| YouTube comments | free key from Google Cloud (YouTube Data API v3), then `export YOUTUBE_API_KEY=...` | automatic |
| Shareholder letters and call transcripts | download the 4 PDFs listed in `config.yaml` by hand (NSE blocks scripts) | `data/company_docs/` |
| Reddit, Trustpilot, Quora, complaint forums, Facebook, Instagram | open the page, select all, copy, paste into a .txt file with a 3-line header (see `src/ingest/paste.py`). About 2 minutes per thread. Only copy what you can see without logging in, and respect each site's terms. | `data/paste/` |
| Public review datasets | optional CSV plus a `.license.txt` stating the licence | `data/datasets/` |
| Your survey | save the Google Sheet as `responses.csv` (or `.xlsx`) | `data/survey/` |

Facebook, Instagram, X and Quora do not allow scraping and give no public API for other people's posts, so use them only through the paste route, only for pages anyone can read.

## 2. Run
```
python run_ingest.py                       # collect, clean, tag, write data/clean/docs.csv and the survey summary
python run_pipeline.py extract             # AI reading (Gemini free key, or manual mode, or rules baseline)
python run_pipeline.py analyze             # counts, themes, opportunity scores, dashboard.json
```
Open `data/clean/relevance_qa_sample.csv` after the first step and check that the rows are about home services.

## 3. Extraction backends (config.yaml, `extraction.backend`)
`gemini` (free key from Google AI Studio, `export GEMINI_API_KEY=...`, check the model name), `anthropic`, `manual` (writes prompt files to `data/extracted/manual/`; paste each into a chatbot, save the JSON reply as `batch_001.json`, then `python run_pipeline.py import-manual`), or `rules` (keyword baseline, not AI, useful as a comparison).

## 4. Golden set and evidence log
```
python run_pipeline.py golden-sheet       # blind sheet of 20 public posts
# fill the human_* columns BEFORE looking at golden_ai.csv
python run_pipeline.py consistency        # optional, AI backends only
python run_pipeline.py golden-score       # agreement, F1, grounding, kappa, data/golden/evidence_log.csv
```

## 5. Publish
Commit `data/extracted/*.json` (dashboard, quant, themes, opportunities, survey summary, eval metrics, funnel, ingest report). Do NOT commit `data/clean`, `data/paste`, `data/survey` or `data/company_docs` (they are already in .gitignore). The app shows "Sample data" until `dashboard.json` is present.

## What the engine does about the two biases
1. Public posts lean one way: equal reviews per star, tone tagged on every post, findings reported by tone, Play Store results re-weighted to the app's real star mix.
2. Silent non-returners leave no trace: the survey and interviews cover them, and the survey's "why not" answers feed the opportunity scores as a second source.

## What was tested
Tested offline with the `rules` and `manual` backends on test posts, a test PDF and your real survey file. Play Store, App Store, YouTube and Gemini/Anthropic calls follow each provider's documented format but were not run live. Run `python run_ingest.py --sources playstore --limit 20` first and read the output.
