"""Food Delivery Analytics Challenge dashboard. Run: streamlit run app.py."""
from pathlib import Path
import os
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Food Delivery Analytics", page_icon="🛵", layout="wide")
TARGET = "Time_taken (min)"
DATASET_PATH = Path(__file__).parent / "food_delivery_dataset.csv"
LOCAL_DATASETS = ("food_delivery_dataset.csv", "food_delivery.csv")

@st.cache_data(show_spinner=False)
def read_csv(upload):
    if upload is not None:
        return pd.read_csv(upload)
    return pd.read_csv(DATASET_PATH) if DATASET_PATH.exists() else None

def clean_data(raw):
    """Apply documented and reproducible cleaning rules."""
    data = raw.copy()
    data.columns = data.columns.str.strip()
    report = {"original_rows": len(raw), "duplicate_rows": int(data.duplicated().sum()),
              "missing_before": int(data.isna().sum().sum())}
    data = data.drop_duplicates().copy()
    for col in data.select_dtypes(include="object").columns:
        data[col] = data[col].astype("string").str.strip().replace({"": pd.NA, "nan": pd.NA, "NaN": pd.NA})
    for col in ("Delivery_person_Age", "Delivery_person_Ratings", "distance_km"):
        if col in data:
            data[col] = pd.to_numeric(data[col], errors="coerce")
            data[col] = data[col].fillna(data[col].median())
    if TARGET in data:
        data[TARGET] = pd.to_numeric(data[TARGET].astype(str).str.extract(r"([0-9]+\.?[0-9]*)")[0], errors="coerce")
        data = data.dropna(subset=[TARGET])
    if "Order_Date" in data:
        data["Order_Date"] = pd.to_datetime(data["Order_Date"], dayfirst=True, errors="coerce")
    report.update(clean_rows=len(data), missing_after=int(data.isna().sum().sum()))
    return data, report

def values(data, col):
    return sorted(data[col].dropna().astype(str).unique()) if col in data else []

def bar(data, group, title, color):
    means = data.groupby(group, as_index=False)[TARGET].mean().sort_values(TARGET, ascending=False)
    return px.bar(means, x=group, y=TARGET, title=title, color_discrete_sequence=[color],
                  labels={TARGET: "Average delivery time (minutes)", group: group.replace("_", " ")})

def ai_explanation(results):
    key = st.secrets.get("GROQ_API_KEY", os.environ.get("GROQ_API_KEY"))
    if not key:
        return None, "Set `GROQ_API_KEY` in the environment or Streamlit secrets to enable this feature."
    try:
        from groq import Groq
        prompt = f"""You are a food-delivery business analyst. Explain only these calculated results in exactly three concise plain-language paragraphs. Do not invent values or use bullets. Highest traffic condition: {results['traffic']} ({results['traffic_time']:.1f} min). Distance/time correlation: {results['correlation']:.2f}. Worst weather + traffic: {results['combo']} ({results['combo_time']:.1f} min)."""
        response = Groq(api_key=key).chat.completions.create(model="llama-3.3-70b-versatile", messages=[{"role": "user", "content": prompt}], temperature=0.2)
        return response.choices[0].message.content, None
    except Exception as exc:
        return None, f"AI explanation could not be generated: {exc}"

st.markdown("""<style>.block-container{max-width:1450px;padding-top:1.8rem}[data-testid="stMetric"]{background:#fff8f4;border:1px solid #ffdfcf;border-radius:12px;padding:12px}</style>""", unsafe_allow_html=True)
st.title("🛵 Food Delivery Analytics Challenge")
st.caption("Load → clean → analyze → visualize → interpret → explain")

# The dashboard always reads its bundled dataset; visitors never need to upload one.
raw = read_csv(None)
if raw is None:
    st.error("Dataset not found. Put `food_delivery_dataset.csv` (or `food_delivery.csv`) in the same folder as `app.py`, then refresh the app.")
    st.stop()
data, report = clean_data(raw)
if TARGET not in data:
    st.error(f"The CSV needs the `{TARGET}` column.")
    st.stop()
with st.sidebar:
    st.header("Analysis filters")
    traffic_filter = st.multiselect("Road traffic", values(data, "Road_traffic_density"), default=values(data, "Road_traffic_density"))
    weather_filter = st.multiselect("Weather", values(data, "Weather_conditions"), default=values(data, "Weather_conditions"))
    city_filter = st.multiselect("City", values(data, "City"), default=values(data, "City"))
    vehicle_filter = st.multiselect("Vehicle type", values(data, "Type_of_vehicle"), default=values(data, "Type_of_vehicle"))
    max_distance = float(data["distance_km"].max()) if "distance_km" in data and data["distance_km"].notna().any() else None
    distance_filter = st.slider("Distance (km)", 0.0, max_distance, (0.0, max_distance)) if max_distance else None
filtered = data.copy()
for col, selection in (("Road_traffic_density", traffic_filter), ("Weather_conditions", weather_filter), ("City", city_filter), ("Type_of_vehicle", vehicle_filter)):
    if col in filtered: filtered = filtered[filtered[col].astype(str).isin(selection)]
if distance_filter and "distance_km" in filtered: filtered = filtered[filtered["distance_km"].between(*distance_filter)]
if filtered.empty:
    st.warning("No records match the selected filters. Please widen them.")
    st.stop()

traffic_avg = filtered.groupby("Road_traffic_density")[TARGET].mean().sort_values(ascending=False)
combo_avg = filtered.groupby(["Weather_conditions", "Road_traffic_density"])[TARGET].mean().sort_values(ascending=False)
correlation = filtered["distance_km"].corr(filtered[TARGET]) if "distance_km" in filtered else np.nan
worst_combo = combo_avg.index[0]
results = {"traffic": traffic_avg.index[0], "traffic_time": traffic_avg.iloc[0], "correlation": correlation,
           "combo": f"{worst_combo[0]} + {worst_combo[1]}", "combo_time": combo_avg.iloc[0]}
overview, quality, questions, visuals, insight_tab = st.tabs(["Overview", "Data understanding & cleaning", "Competition questions", "Visualizations", "Insights & AI"])

with overview:
    speed = (filtered["distance_km"] / filtered[TARGET] * 60).replace([np.inf, -np.inf], np.nan).mean() if "distance_km" in filtered else np.nan
    cards = st.columns(6)
    for card, label, value in zip(cards, ["Total deliveries", "Average time", "Fastest delivery", "Longest delivery", "Average distance", "Average speed"], [f"{len(filtered):,}", f"{filtered[TARGET].mean():.1f} min", f"{filtered[TARGET].min():.0f} min", f"{filtered[TARGET].max():.0f} min", f"{filtered['distance_km'].mean():.1f} km" if "distance_km" in filtered else "—", f"{speed:.1f} km/h" if not np.isnan(speed) else "—"]): card.metric(label, value)
    left, right = st.columns(2)
    left.metric("Average courier rating", f"{filtered['Delivery_person_Ratings'].mean():.2f} / 5" if "Delivery_person_Ratings" in filtered else "—")
    right.metric("Average courier age", f"{filtered['Delivery_person_Age'].mean():.1f} years" if "Delivery_person_Age" in filtered else "—")
    st.caption("All metrics respond to sidebar filters; competition answers are calculated by Pandas, not hard-coded.")

with quality:
    st.subheader("A. Load & understand")
    cols = st.columns(4)
    for card, label, value in zip(cols, ["Rows loaded", "Columns", "Missing values (raw)", "Duplicate rows"], [f"{report['original_rows']:,}", raw.shape[1], f"{report['missing_before']:,}", f"{report['duplicate_rows']:,}"]): card.metric(label, value)
    st.dataframe(pd.DataFrame({"Column": raw.columns, "Raw data type": raw.dtypes.astype(str).values, "Missing values": raw.isna().sum().values}), hide_index=True, use_container_width=True)
    st.subheader("B. Cleaning decisions")
    st.write("Exact duplicates are removed. Text is trimmed and blank/text `NaN` values are treated as missing. Age, rating, and distance are converted to numeric values and their missing values use the median. Delivery-time text is converted to numeric minutes; records without a valid delivery time are excluded.")
    st.metric("Rows available after cleaning", f"{report['clean_rows']:,}")
    with st.expander("Preview cleaned data"): st.dataframe(data.head(20), hide_index=True, use_container_width=True)

with questions:
    st.subheader("D. Competition answers")
    q1, q2, q3 = st.columns(3)
    q1.info(f"**Q1 — Traffic impact**\n\n**{results['traffic']}** has the highest average delivery time: **{results['traffic_time']:.1f} minutes**.")
    direction = "positive" if correlation >= 0 else "negative"
    q2.info(f"**Q2 — Distance impact**\n\nDistance and delivery time have a **{direction} correlation of {correlation:.2f}**. See the scatter plot for the supporting data.")
    q3.info(f"**Q3 — Combined conditions**\n\n**{results['combo']}** is the slowest combination at **{results['combo_time']:.1f} minutes**.")
    st.caption("Answers reflect active filters. Reset them for full-dataset results.")

with visuals:
    left, right = st.columns(2)
    with left: st.plotly_chart(bar(filtered, "Road_traffic_density", "Chart 1 — Average delivery time by traffic density", "#f76c3f"), use_container_width=True)
    with right:
        scatter = px.scatter(filtered, x="distance_km", y=TARGET, color="Road_traffic_density", opacity=0.5, title="Chart 2 — Delivery distance vs. delivery time", labels={"distance_km": "Delivery distance (km)", TARGET: "Delivery time (minutes)"})
        points = filtered[["distance_km", TARGET]].dropna()
        if len(points) > 1:
            slope, intercept = np.polyfit(points["distance_km"], points[TARGET], 1); x = np.linspace(points["distance_km"].min(), points["distance_km"].max(), 100)
            scatter.add_trace(go.Scatter(x=x, y=slope*x+intercept, mode="lines", name="Trend line", line={"color":"#202124", "width":3}))
        st.plotly_chart(scatter, use_container_width=True)
    matrix = filtered.pivot_table(index="Weather_conditions", columns="Road_traffic_density", values=TARGET, aggfunc="mean")
    st.plotly_chart(px.imshow(matrix, text_auto=".1f", aspect="auto", color_continuous_scale="Oranges", title="Additional chart — Weather and traffic risk map", labels={"color":"Average minutes"}), use_container_width=True)
    lower_left, lower_right = st.columns(2)
    with lower_left:
        if "Weather_conditions" in filtered:
            st.plotly_chart(bar(filtered, "Weather_conditions", "Average delivery time by weather", "#5b5fef"), use_container_width=True)
    with lower_right:
        if "Type_of_vehicle" in filtered:
            vehicle_counts = filtered["Type_of_vehicle"].value_counts().rename_axis("Type_of_vehicle").reset_index(name="Deliveries")
            st.plotly_chart(px.bar(vehicle_counts, x="Type_of_vehicle", y="Deliveries", title="Delivery vehicle mix", color_discrete_sequence=["#2aa198"]), use_container_width=True)
    st.plotly_chart(px.histogram(filtered, x=TARGET, nbins=20, title="Delivery-time distribution", color_discrete_sequence=["#f76c3f"], labels={TARGET: "Delivery time (minutes)"}), use_container_width=True)

with insight_tab:
    st.subheader("F. Business insights")
    st.write(f"1. **Manage {results['traffic']} traffic:** it produces the longest delivery time ({results['traffic_time']:.1f} minutes). Plan routes, capacity, and customer ETA updates around it.")
    st.write(f"2. **Build distance into delivery promises:** the {direction} distance/time correlation ({correlation:.2f}) means delivery range should inform estimates and delivery-fee policy.")
    st.write(f"3. **Flag high-risk conditions:** {results['combo']} averages {results['combo_time']:.1f} minutes. Dispatch should add buffer time and reinforce driver safety in this scenario.")
    st.subheader("G. AI-powered explanation")
    st.caption("Only the pre-calculated Pandas results are sent to Groq; no API key is hard-coded.")
    if st.button("Generate AI business explanation", type="primary"):
        with st.spinner("Generating explanation..."): explanation, error = ai_explanation(results)
        if error: st.warning(error)
        else: st.success(explanation)
    st.download_button("Download filtered data", filtered.to_csv(index=False).encode(), "filtered_food_deliveries.csv", "text/csv")
