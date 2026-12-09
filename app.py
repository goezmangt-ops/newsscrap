import streamlit as st
import pandas as pd
import feedparser
from urllib.parse import quote_plus
from datetime import datetime

# ==========================================================
# PAGE CONFIG
# ==========================================================

st.set_page_config(
    page_title="Google News Explorer",
    page_icon="📰",
    layout="wide"
)

# ==========================================================
# CUSTOM CSS
# ==========================================================

st.markdown(
    """
    <style>

    .main-title{
        font-size:36px;
        font-weight:700;
        color:#1f77b4;
    }

    .sub-title{
        color:#666666;
        margin-bottom:20px;
    }

    .metric-container{
        padding:10px;
    }

    </style>
    """,
    unsafe_allow_html=True
)

# ==========================================================
# HEADER
# ==========================================================

st.markdown(
    '<div class="main-title">📰 Google News Explorer</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">Cari dan analisis berita dari Google News RSS</div>',
    unsafe_allow_html=True
)

# ==========================================================
# LANGUAGE CONFIG
# ==========================================================

LANGUAGES = {
    "Indonesia": ("id", "ID"),
    "English (US)": ("en", "US"),
    "French": ("fr", "FR"),
    "German": ("de", "DE"),
    "Japanese": ("ja", "JP"),
    "Chinese": ("zh-CN", "CN")
}

# ==========================================================
# FUNCTION
# ==========================================================

@st.cache_data(ttl=600)
def get_news(keyword, lang_code, country_code, max_results):

    query = quote_plus(keyword)

    rss_url = (
        f"https://news.google.com/rss/search?"
        f"q={query}"
        f"&hl={lang_code}"
        f"&gl={country_code}"
        f"&ceid={country_code}:{lang_code}"
    )

    feed = feedparser.parse(rss_url)

    rows = []

    for item in feed.entries[:max_results]:

        try:
            published = datetime(*item.published_parsed[:6])
        except:
            published = None

        try:
            media = item.source.title
        except:
            media = "Unknown"

        rows.append(
            {
                "Title": item.title,
                "Media": media,
                "Published": published,
                "Link": item.link
            }
        )

    return pd.DataFrame(rows)


# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:

    st.header("⚙️ Search Settings")

    keyword = st.text_input(
        "Keyword",
        placeholder="PLN, Nickel Mining, AI, Microsoft..."
    )

    language = st.selectbox(
        "Language",
        list(LANGUAGES.keys())
    )

    start_date = st.date_input(
        "Start Date"
    )

    end_date = st.date_input(
        "End Date"
    )

    max_results = st.selectbox(
        "Maximum Results",
        [10, 20, 50, 100],
        index=2
    )

    search_button = st.button(
        "🔍 Search News",
        use_container_width=True
    )

# ==========================================================
# SEARCH PROCESS
# ==========================================================

if search_button:

    if keyword.strip() == "":
        st.warning("Masukkan keyword pencarian.")
        st.stop()

    lang_code, country_code = LANGUAGES[language]

    with st.spinner("Mengambil data berita..."):

        df = get_news(
            keyword,
            lang_code,
            country_code,
            max_results
        )

    if df.empty:
        st.warning("Tidak ada berita ditemukan.")
        st.stop()

    df = df.drop_duplicates(subset=["Title"])

    df = df[
        (df["Published"].dt.date >= start_date)
        &
        (df["Published"].dt.date <= end_date)
    ]

    if df.empty:
        st.warning(
            "Tidak ada berita dalam rentang tanggal tersebut."
        )
        st.stop()

    # ======================================================
    # KPI SUMMARY
    # ======================================================

    total_news = len(df)

    total_media = df["Media"].nunique()

    latest_news_date = (
        df["Published"]
        .max()
        .strftime("%Y-%m-%d %H:%M")
    )

    st.subheader("📊 Summary")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        label="Total News",
        value=f"{total_news:,}"
    )

    c2.metric(
        label="Media Sources",
        value=f"{total_media:,}"
    )

    c3.metric(
        label="Latest News",
        value=latest_news_date
    )

    st.divider()

    # ======================================================
    # MEDIA STATISTICS
    # ======================================================

    st.subheader("📈 News by Media")

    media_count = (
        df["Media"]
        .value_counts()
        .reset_index()
    )

    media_count.columns = [
        "Media",
        "Count"
    ]

    st.bar_chart(
        media_count.set_index("Media")
    )

    st.divider()

    # ======================================================
    # FILTERS
    # ======================================================

    st.subheader("🔎 Result Filters")

    col_filter1, col_filter2 = st.columns(2)

    with col_filter1:

        media_options = sorted(
            df["Media"]
            .dropna()
            .unique()
            .tolist()
        )

        selected_media = st.multiselect(
            "Media",
            media_options
        )

    with col_filter2:

        sort_order = st.selectbox(
            "Sort Date",
            [
                "Newest First",
                "Oldest First"
            ]
        )

    result_df = df.copy()

    if selected_media:

        result_df = result_df[
            result_df["Media"]
            .isin(selected_media)
        ]

    result_df = result_df.sort_values(
        by="Published",
        ascending=(sort_order == "Oldest First")
    )

    # ======================================================
    # RESULT TABLE
    # ======================================================

    display_df = result_df.copy()

    display_df["Published"] = (
        display_df["Published"]
        .dt.strftime("%Y-%m-%d %H:%M:%S")
    )

    st.subheader("📰 News Results")

    st.dataframe(
        display_df,
        column_config={
            "Title": st.column_config.TextColumn(
                "Title",
                width="large"
            ),
            "Media": st.column_config.TextColumn(
                "Media"
            ),
            "Published": st.column_config.TextColumn(
                "Published"
            ),
            "Link": st.column_config.LinkColumn(
                "Article Link"
            )
        },
        use_container_width=True,
        hide_index=True
    )

    # ======================================================
    # DOWNLOAD
    # ======================================================

    csv_data = display_df.to_csv(index=False)

    st.download_button(
        label="⬇ Download CSV",
        data=csv_data,
        file_name=f"google_news_{keyword}.csv",
        mime="text/csv"
    )

else:

    st.info(
        "Masukkan keyword di panel sebelah kiri kemudian klik Search News."
    )