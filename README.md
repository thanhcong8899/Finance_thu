
# finance-dashboard-thu (expanded demo)

This repository contains a Streamlit demo app that aggregates multiple asset classes:
- Crypto (CoinGecko)
- VN30 (vnstock or sample)
- Gold (Kitco & SJC scraping)
- Real estate news (Batdongsan, CafeF RSS)

## Files
- `app.py` - Streamlit app (tries live fetch; falls back to sample data)
- `requirements.txt` - Python packages
- `config.json` - list of coins, VN30 tickers, and RSS feeds (edit as needed)
- `sample_data/` - sample CSV files used when live fetching is not available

## How to deploy (manual upload to GitHub -> Streamlit Cloud)
1. Create a GitHub repository named `finance-dashboard-thu` (or any name you prefer).
2. Upload all files and folders from this zip to the repo (via web UI: Add file -> Upload files).
3. On Streamlit Cloud (https://share.streamlit.io/), sign in with GitHub and choose **New app**.
4. Select your repo, branch `main`, and file path `app.py`. Click **Deploy**.
5. If your app needs secrets (API keys), go to the app settings on Streamlit Cloud -> Secrets and add them.
6. Enjoy the public link produced by Streamlit Cloud.

## Running locally
1. Unzip repository.
2. (Optional) Create a virtual environment.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run:
   ```bash
   streamlit run app.py
   ```

## Notes & cautions
- Some sites block scraping. When deploying, ensure you follow Terms of Service and robots.txt.
- `vnstock` works only if the package supports the symbols listed; you may need to adjust tickers.
- The app uses sample data for demo offline use.
- For production, add caching, error handling, credentials management, and proper parsing.

If you want, I can also prepare a ready-to-upload `.zip` and step-by-step screenshots for uploading to GitHub. I can deploy to Streamlit Cloud for you if you add me as a collaborator or share a repo link where I can push the code.
