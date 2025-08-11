"""
Finance Dashboard (Expanded) - Streamlit app
Features (attempts live; falls back to sample data):
- Crypto (CoinGecko): BTC, ETH (can add)
- VN30: attempt to use vnstock or fallback sample CSV
- Gold: Kitco (scrape) and SJC (scrape) - may require network access
- Real estate news: Batdongsan & CafeF via RSS or scraping
- Configurable in config.json (add tickers/coins/feeds)

Usage:
- pip install -r requirements.txt
- streamlit run app.py
Notes:
- On Streamlit Cloud / your machine with internet, the app will fetch live data.
- If any library or network fails, sample data in /sample_data will be used.
"""

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json, time

st.set_page_config(page_title="Finance Dashboard (Thu) - Expanded", layout="wide")
st.title("Finance Dashboard — Expanded (Demo)")

# Load config
import os
cfg_path = os.path.join(os.path.dirname(__file__), 'config.json')
if os.path.exists(cfg_path):
    with open(cfg_path, 'r', encoding='utf-8') as f:
        CONFIG = json.load(f)
else:
    CONFIG = {
        "crypto": ["bitcoin","ethereum"],
        "vn30": [],
        "real_estate_feeds": [
            "https://batdongsan.com.vn/feeds/news.rss",
            "https://cafef.vn/rss/nhadat.rss"
        ]
    }

st.sidebar.header("Quick settings")
refresh = st.sidebar.selectbox("Refresh interval (demo, no auto-refresh in Streamlit free)", ["Manual","15min","60min"], index=0)
show_sample_note = st.sidebar.checkbox("Always use sample data (for offline demo)", value=False)

# Utilities: indicators
def calc_indicators(df, price_col=None):
    df = df.copy().dropna()
    if price_col is None:
        price_col = df.columns[0]
    df['MA9'] = df[price_col].rolling(9).mean()
    df['MA21'] = df[price_col].rolling(21).mean()
    delta = df[price_col].diff()
    up = delta.clip(lower=0).rolling(14).mean()
    down = -delta.clip(upper=0).rolling(14).mean()
    rs = up/(down.replace(0, np.nan))
    df['RSI14'] = 100 - 100/(1+rs)
    return df

# Load sample data helpers
SAMPLE_DIR = os.path.join(os.path.dirname(__file__), 'sample_data')
def load_sample_crypto():
    p = os.path.join(SAMPLE_DIR, 'sample_crypto.csv')
    df = pd.read_csv(p, parse_dates=['date']).set_index('date')
    return {'bitcoin': df[['btc_price']].rename(columns={'btc_price':'price'}),
            'ethereum': df[['eth_price']].rename(columns={'eth_price':'price'})}

def load_sample_vn30():
    p = os.path.join(SAMPLE_DIR, 'sample_vn30.csv')
    df = pd.read_csv(p, parse_dates=['date']).set_index('date')
    return {'VN30_SAMPLE': df}

# Live fetchers (try)
@st.cache_data(ttl=300)
def fetch_crypto_live(coins):
    try:
        from pycoingecko import CoinGeckoAPI
        cg = CoinGeckoAPI()
        out = {}
        for coin in coins:
            hist = cg.get_coin_market_chart_by_id(id=coin, vs_currency='usd', days=30)
            prices = hist.get('prices', [])
            df = pd.DataFrame(prices, columns=['ts','price'])
            df['date'] = pd.to_datetime(df['ts'], unit='ms')
            df = df.set_index('date').resample('1H').mean().ffill()
            out[coin] = df[['price']]
        return out, 'live'
    except Exception as e:
        return None, str(e)

@st.cache_data(ttl=600)
def fetch_vn30_live():
    try:
        # Try vnstock for VN market data
        from vnstock import stock
        # VN30 constituents: try to get from vnstock or fallback to known list in config
        # Here we attempt to fetch a VN30 list from config; if empty, only fetch VNINDEX history
        if CONFIG.get('vn30'):
            dfs = {}
            for sym in CONFIG['vn30']:
                df = stock.get_history(sym, start=(datetime.today()-pd.Timedelta(days=365)).strftime('%Y-%m-%d'), end=datetime.today().strftime('%Y-%m-%d'))
                # normalize close price column if exists
                if 'close' in df.columns:
                    dfs[sym] = df[['close']].rename(columns={'close':'price'})
                else:
                    dfs[sym] = df
            return dfs, 'live'
        else:
            df = stock.get_history('VNINDEX', start=(datetime.today()-pd.Timedelta(days=365)).strftime('%Y-%m-%d'), end=datetime.today().strftime('%Y-%m-%d'))
            return {'VNINDEX': df}, 'live'
    except Exception as e:
        return None, str(e)

@st.cache_data(ttl=600)
def fetch_gold_prices():
    """Attempt to scrape Kitco and SJC. Returns dict with keys 'kitco_usd_per_oz' and 'sjc_vnd' if possible"""
    try:
        import requests
        from bs4 import BeautifulSoup
        out = {}
        # Kitco example scraping (structure may change)
        try:
            r = requests.get('https://www.kitco.com/market/')
            soup = BeautifulSoup(r.text, 'html.parser')
            # find a common pattern for price - fallback to None
            span = soup.find('span', {'id':'sp-bid'}) or soup.find('span', {'id':'ltp'})
            if span:
                out['kitco_usd_per_oz'] = span.text.strip()
        except Exception:
            out['kitco_usd_per_oz'] = None
        # SJC example (Vietnamese sites may block scraping)
        try:
            r2 = requests.get('https://www.sjc.com.vn/')
            soup2 = BeautifulSoup(r2.text, 'html.parser')
            # naive search for numbers
            txt = soup2.get_text()
            out['sjc_raw'] = txt[:200]
        except Exception:
            out['sjc_raw'] = None
        return out, 'live'
    except Exception as e:
        return None, str(e)

@st.cache_data(ttl=600)
def fetch_real_estate_news(feeds):
    try:
        import feedparser
        items = []
        for f in feeds:
            d = feedparser.parse(f)
            for entry in d.entries[:10]:
                items.append({'title': entry.get('title',''), 'link': entry.get('link',''), 'published': entry.get('published','')})
        return items, 'live'
    except Exception as e:
        return None, str(e)

# Load data (try live unless sample forced)
crypto_data, crypto_src = None, None
vn30_data, vn30_src = None, None
gold_data, gold_src = None, None
re_news, re_src = None, None

if not show_sample_note:
    crypto_data, crypto_src = fetch_crypto_live(CONFIG.get('crypto', []))
    vn30_data, vn30_src = fetch_vn30_live()
    gold_data, gold_src = fetch_gold_prices()
    re_news, re_src = fetch_real_estate_news(CONFIG.get('real_estate_feeds', []))

# Fallbacks
if crypto_data is None or show_sample_note:
    crypto_data = load_sample_crypto()
    crypto_src = 'sample'
if vn30_data is None or show_sample_note:
    vn30_data = load_sample_vn30()
    vn30_src = 'sample'
if gold_data is None or show_sample_note:
    gold_data = {'kitco_usd_per_oz': None, 'sjc_vnd': None}
    gold_src = 'sample'
if re_news is None or show_sample_note:
    re_news = [{'title':'Sample news: demo', 'link':'#', 'published': str(datetime.today())}]
    re_src = 'sample'

# UI Layout
tabs = st.tabs(["Overview","Crypto","VN30","Gold","Real Estate"])
with tabs[0]:
    st.header("Overview")
    st.markdown(f"- Crypto source: **{crypto_src}**  \n- VN data source: **{vn30_src}**  \n- Gold source: **{gold_src}**  \n- Real estate news: **{re_src}**")
    st.write("Quick snapshots:")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("Crypto (latest)")
        for coin, df in crypto_data.items():
            last = df['price'].dropna().iloc[-1]
            st.metric(coin.upper(), f"{last:,.2f}")
    with col2:
        st.subheader("VN30 sample movers")
        # show last prices of first 6 columns from VN30 sample
        sample_df = list(vn30_data.values())[0]
        cols = sample_df.columns.tolist()[:6]
        for c in cols:
            st.metric(c, f"{sample_df[c].dropna().iloc[-1]:,.2f}")
    with col3:
        st.subheader("Gold snapshot")
        st.write(gold_data)

with tabs[1]:
    st.header("Crypto")
    coin = st.selectbox("Coin", list(crypto_data.keys()))
    df = crypto_data[coin]
    df_ind = calc_indicators(df, 'price')
    st.line_chart(df_ind[['price','MA9','MA21']].dropna(), height=350)
    st.dataframe(df_ind.tail(20))

with tabs[2]:
    st.header("VN30")
    st.write("VN30 data (live if vnstock available, otherwise sample).")
    vdf = list(vn30_data.values())[0]
    cols = vdf.columns.tolist()
    sel = st.multiselect("Chọn mã để hiển thị (mẫu)", cols[:8], default=cols[:6])
    if sel:
        st.line_chart(vdf[sel], height=400)
        st.dataframe(vdf[sel].tail(10))

with tabs[3]:
    st.header("Gold")
    st.write("Kitco / SJC scraping (may fail if site blocks scrapers).")
    st.json(gold_data)

with tabs[4]:
    st.header("Real estate news")
    for item in re_news[:20]:
        st.markdown(f"- [{item['title']}]({item['link']}) — {item.get('published','')}")

st.markdown('---')
st.caption('Notes: This app is a demo prepared for the user. For production use, secure keys, parse site structures carefully, and respect robots.txt and site Terms of Service.')
