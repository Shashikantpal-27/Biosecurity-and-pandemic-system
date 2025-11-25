import streamlit as st
import requests
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Biosecurity Risk Dashboard", layout="wide")

backend = st.secrets.get("backend_url", "http://localhost:8000")
st.title("AI-Driven Biosecurity and Pandemic Detection")

col1, col2 = st.columns([1,3])
with col1:
    days = st.slider("Prediction Horizon (days)", min_value=7, max_value=60, value=28)
    if st.button("Run Prediction"):
        res = requests.get(f"{backend}/predict", params={"days": days}).json()
        st.session_state["res"] = res
    if st.button("Load Risk Map"):
        pts = requests.get(f"{backend}/risk_map").json()
        st.session_state["risk_points"] = pts

res = st.session_state.get("res")
if res:
    level_color = {"Low": "green", "Medium": "orange", "High": "red", "Critical": "darkred"}[res["level"]]
    st.metric("Risk Score", f"{res['risk_score']:.2f}")
    st.metric("Probability", f"{res['probability']:.2f}")
    st.markdown(f"<span style='color:{level_color};font-weight:bold;'>Level: {res['level']}</span>", unsafe_allow_html=True)
    st.write("Confidence Interval")
    st.write([round(x, 3) for x in res["confidence_interval"]])
    st.write(f"Prediction ID: {res['prediction_id']}")
    idx = pd.DataFrame({"timestamp_location": res["index"]})
    idx["timestamp"] = idx["timestamp_location"].str.split(",").str[0]
    fig = px.line(idx, x="timestamp", y=idx.index, labels={"y": "index"})
    st.plotly_chart(fig, use_container_width=True)

pts = st.session_state.get("risk_points", [])
if pts:
    dfm = pd.DataFrame(pts)
    figm = px.scatter_mapbox(dfm, lat="lat", lon="lon", color="level", size="score", color_discrete_map={"Low": "green", "Medium": "orange", "High": "red", "Critical": "darkred"}, hover_data=["score", "level"], zoom=3)
    figm.update_layout(mapbox_style="open-street-map", margin={"l":0,"r":0,"t":0,"b":0})
    st.plotly_chart(figm, use_container_width=True)