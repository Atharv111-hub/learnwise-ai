# New Year Learning Resolution & Course Intelligence

LearnWise AI helps students choose technical courses within their schedule and budget. It answers three questions. Which subjects attract enrollments in these samples? Which offerings match a new learner? What can they complete in the time available?

[Final report](reports/Report.md) · [Sources and licenses](reports/Sources.md) · [Presentation and demo script](reports/Presentation.md)

## Run locally

Unzip and open the project folder in VS Code. Select Python 3.12. Run these commands from the folder containing app.py.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Windows PowerShell users can activate with `.venv\Scripts\Activate.ps1`. Visit http://localhost:8501 and stop with Ctrl+C. All data and fitted artifacts are included. Load only trusted Joblib files. If versions change, rebuild before launching.

## Demonstrate the workflow

1. Home offers two starting points, Find a course and Build a roadmap. The four featured Harvard CS50 courses open on the official site. View all opens Free courses. Use Catalog overview for summary charts or Search the catalog for listings.
2. Open Find courses. Try Python, Beginner and a maximum price of 0. Require a certificate if you need one. Use More preferences for career goals, study hours and optional restrictions. Choose Find courses to refresh your matches. Compare results and match scores opens the table and radar chart.
3. Use Save favorite to add courses to Saved courses. My roadmap uses preferences for the selected catalog. Set the weeks and study hours. For Harvard CS50, expand Include Harvard CS50 courses to enter your own estimate of total lesson hours. Choose Track this resolution to synchronize checkmarks with Progress.
4. More tools opens course comparison, analytics, trending skills, simulated learner groups, and project sources. Catalog settings changes the sample and filters for Home, Course analytics and Trending skills. Export catalog offers CSV and PDF files. The hero and course illustrations use the tracked images in static/ from the public GitHub repository so they also load on Streamlit Community Cloud.
5. Choose 4, 12, 26 or 52 full weeks. The shorter challenges leave two or six buffer days. The planner spends at most 60% of each week on recorded lessons. Practice fills the remaining time. Monthly reviews use evenly spaced weeks. One course keeps the total cost within the entered limit. Separate exam fees are excluded. Check weeks and download progress before closing the session. SQLite is session-local and in memory. Refreshing or disconnecting may erase favorites and progress.

## Architecture and reproducibility

```text
data/raw → src/preprocessing.py → data/processed/catalog.csv
                                → src/recommendation.py → models/content.joblib
src/clustering.py → synthetic.csv + models/segments.joblib + reports/clusters.csv
app.py → pages/ → src/profile.py → src/roadmap.py + src/database.py
               → src/visualization.py → Plotly charts and PDF downloads
notebooks/   executed cleaning, exploration and training walkthroughs
tests/       unit and Streamlit integration checks
reports/     benchmark, findings, licenses and talk track
assets/      interface styles
static/      local dashboard artwork
```

Run `python build.py` to regenerate both models, the processed CSVs and evaluation tables from bundled inputs. Restart the server afterward. Fitted text matrix rows follow CSV order. Preserve the original index when filtering. Rebuild together after any catalog edit. The narrative report describes the bundled version.

* Cleaning first standardizes names and difficulty, parses localized numerals, converts minute values to hours and removes duplicates by snapshot, provider and source ID. Keep the first observation. Unknown numbers are excluded from calculations that need them. Upper-tail flags identify values above pooled 99th percentiles. Secondary features use log1p and min-max scaling after capping. Original values drive the displays.
* Text processing lowercases and removes punctuation except technical symbols. Ordered phrase rules cover the 18 requested domains plus individual tools. TF-IDF downweights common words and includes adjacent word pairs. A sparse cosine lookup compares the questionnaire with course documents without building a full similarity matrix.
* Ranking uses 36% text, 30% topic tag, 14% compatible level, 9% review-adjusted quality, 6% provider popularity percentile and 5% format keyword. The quality prior adds 20 hypothetical reviews at four stars for smoothing only. Education and skills provide query context. Known skills can reinforce familiar subjects. These weights are design choices. Price caps, platform, title script, certificates and duration constrain eligibility. Unknown teaching language and delivery mode need provider confirmation. Cross-provider budget filtering assumes the same numeric ceiling independently in each provider's units. Select one provider when money matters.
* Segmentation uses one-hot interests, goals and levels plus standardized weekly hours and budgets. Four simulated scenarios receive seeded noise. K-Means tries k from 2 through 9 with 15 starts. Inspect the elbow and choose the highest silhouette. The group suggestions use observed modal interests, levels and goals and median constraints from simulated groups. No user histories train these models.

## Data dictionary

| Field | Meaning |
|---|---|
| id, sample, source, url | Composite listing key, catalog slice, provider and reconstructed link |
| title, description, course | Original name, short summary and source topic where supplied |
| category, skills, text | First matching domain or Other, overlapping comma-separated tags, cleaned document |
| language, difficulty, certificate | Title script proxy, mapped level and listed certificate status including Unknown |
| fee, price | Free, Paid or Unknown and numeric source amount. No exchange conversion |
| hours | Older matched Udemy duration or archive content hours |
| rating, reviews_count, students_count | Course mean on 1–5 scale, review count and cumulative registrations |
| created, published, instructors_id | Earlier creation timestamp, archive publication timestamp and available instructor identifier. Names unavailable |
| popularity | Enrollment percentile within provider and sample |
| *_tail, *_scaled | Extreme-value flag and normalized feature for hours, price or registrations |
| interest, goal, level, weekly, budget, segment | Synthetic profile topic, objective, experience, hours per week, spending ceiling and cluster |
| inertia, silhouette, DB | Within-cluster squared distances, separation score and Davies–Bouldin index |
| coverage, diversity, tag_overlap | Unique item fraction, mean pairwise cosine distance and average requested-tag hit fraction at ten |

## Testing and notebooks

```bash
python -m unittest discover -s tests -v
python -m tests.ui
python -m pip install -r requirements-dev.txt
```

Open notebooks in VS Code with the Jupyter extension and the same Python environment. Run data_cleaning, eda and model_training in order. They write processed files and validation tables. Use build.py for a complete refresh. Unit checks cover row alignment, budget and time limits, fallback, schedule totals and session isolation. AppTest renders all pages and exercises favorites, plan progress and snapshot changes. For release testing also check narrow screens, themes, provider URLs and exported files manually. Some scripts may lack PDF glyphs. CSV preserves Unicode.

## Streamlit Community Cloud

Create a GitHub repository with this folder's contents at the root, including data, models and .streamlit/config.toml. Keep the source and license notes. Exclude virtual environments and private data. At [Community Cloud](https://share.streamlit.io/) choose Create app, select the repository and branch, enter app.py and choose Python 3.12 in advanced settings. Deploy and inspect build logs. Verify the demo steps after deployment. The app needs no API keys. For persistent multi-user tracking add authenticated storage and a consent and retention policy. No public deployment is included.

## Session and test notes

Use My profile for an optional display name. Saved courses collects favorites from both catalogs. Compare courses supports up to four listings. The source currency is unknown. Run `python -m tests.flows` to check the saved course and progress workflows.

## Free courses

The Free Courses page lists eight Harvard CS50 courses and 133 Udemy web courses from the historical archive. For current free certificate options, select Harvard CS50. Select Free courses under Catalog settings for a combined view, or set the recommendation budget to 0. If you require a certificate, leave maximum course hours blank for CS50. Enter your own estimate of total lesson hours on My roadmap. Certificate requirements are separate from lesson completion.

src/free_courses.py adds data/raw/cs50.csv at runtime using the fitted vocabulary. The Programming view has 4,237 rows including these eight. The original processed CSV, evaluation and notebooks preserve the source snapshot. Run python -m tests.free for integration checks.
