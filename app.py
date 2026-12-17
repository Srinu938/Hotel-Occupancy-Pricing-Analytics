from pathlib import Path
import io
import pandas as pd
import streamlit as st
import plotly.express as px
from analytics import prepare, summarize, recommendations, BANDS

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Hotel Occupancy & Pricing", page_icon="🏨", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2.2rem; max-width: 1500px;}
[data-testid="stMetric"] {border: 1px solid #dbe6e5; border-radius: 12px; padding: 14px;}
[data-testid="stMetricValue"] {font-size: 1.75rem;}
</style>""", unsafe_allow_html=True)
st.title("Hotel occupancy & pricing analytics")
st.caption("Historical booking demand • cancellation risk • room rates • estimated revenue")
st.sidebar.header("Data & filters")
st.sidebar.caption("Krishna · Srinivas · Lokesh")
upload = st.sidebar.file_uploader("Upload hotel_bookings.csv", type=["csv"])
local = ROOT / "data" / "hotel_bookings.csv"

@st.cache_data(show_spinner="Preparing booking records…")
def load_data(payload: bytes):
    return prepare(pd.read_csv(io.BytesIO(payload)))

if upload is None and not local.is_file():
    st.info("Connect the hotel booking dataset to begin.")
    st.markdown("Upload your CSV in the sidebar or place it in `data/hotel_bookings.csv`. No sample or invented results are displayed.")
    st.link_button("Download the Hotel Booking Demand dataset", "https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand")
    st.stop()
try:
    d, audit = load_data(upload.getvalue() if upload is not None else local.read_bytes())
except (ValueError, OSError, pd.errors.ParserError) as e:
    st.error(f"Could not load the dataset: {e}")
    st.stop()
if d.empty:
    st.warning("No valid booking records remain after cleaning.")
    st.stop()
st.sidebar.success(f"{audit['cleaned_records']:,} valid records")
st.sidebar.caption(f"{audit['excluded_records']:,} excluded of {audit['original_records']:,} original rows.")
hotels = sorted(d.hotel.unique().tolist())
segments = sorted(d.market_segment.unique().tolist())
hotel = st.sidebar.multiselect("Hotel type", hotels, default=hotels)
segment = st.sidebar.multiselect("Market segment", segments, default=segments)
min_date, max_date = d.arrival_date.min().date(), d.arrival_date.max().date()
dates = st.sidebar.date_input("Arrival date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
if not isinstance(dates, (tuple, list)) or len(dates) != 2:
    st.info("Select both start and end dates.")
    st.stop()
start, end = dates
f = d.loc[d.hotel.isin(hotel) & d.market_segment.isin(segment) &
          d.arrival_date.between(pd.Timestamp(start), pd.Timestamp(end))].copy()
if f.empty:
    st.warning("No records match the selected filters.")
    st.stop()
m = summarize(f).iloc[0]
st.caption(f"{start:%d %b %Y} – {end:%d %b %Y}  |  {len(f):,} bookings in selection")
def amt(x):
    return "N/A" if pd.isna(x) else f"{x:,.2f}"
for c, (label, value) in zip(st.columns(3), [
    ("Total bookings", f"{m.bookings:,.0f}"),
    ("Non-canceled bookings", f"{m.non_canceled:,.0f}"),
    ("Cancellation rate", f"{m.cancellation_pct:.2f}%")]):
    c.metric(label, value)
for c, (label, value) in zip(st.columns(3), [
    ("Non-canceled booked room nights", f"{m.room_nights:,.0f}"),
    ("Estimated room revenue", amt(m.estimated_revenue)),
    ("Estimated realized ADR", amt(m.realized_adr))]):
    c.metric(label, value)
st.caption("Monetary values use the source ADR currency units. Room nights are a demand proxy, not an occupancy percentage; capacity is unavailable.")
colors = ["#087E83", "#DF9B45", "#5675A9", "#A16B91"]
def show(fig, key):
    fig.update_layout(template="plotly_white", margin=dict(l=15,r=15,t=25,b=15),
                      legend_title_text="", height=350, colorway=colors)
    st.plotly_chart(fig, width="stretch", key=key)
monthly = summarize(f, ["month", "hotel"]).sort_values("month")
byhotel = summarize(f, ["hotel"])
lead = summarize(f, ["lead_band"])
bysegment = summarize(f, ["market_segment"]).sort_values("bookings", ascending=False)
tabs = st.tabs(["Demand & occupancy proxy", "Pricing & revenue", "Cancellations", "Recommendations", "Data & methodology"])
with tabs[0]:
    a,b = st.columns(2)
    with a:
        st.subheader("Monthly booking demand")
        show(px.line(monthly,x="month",y="bookings",color="hotel",markers=True,labels={"month":"Arrival month","bookings":"Bookings"},color_discrete_sequence=colors),"demand")
    with b:
        st.subheader("Booked room nights by arrival month")
        show(px.line(monthly,x="month",y="room_nights",color="hotel",markers=True,labels={"month":"Arrival month","room_nights":"Non-canceled booked nights"},color_discrete_sequence=colors),"nights")
    st.subheader("Booking volume by hotel")
    show(px.bar(byhotel,x="hotel",y="bookings",color="hotel",text_auto=",",color_discrete_sequence=colors),"hotel")
with tabs[1]:
    a,b = st.columns(2)
    with a:
        st.subheader("Estimated realized ADR")
        show(px.line(monthly,x="month",y="realized_adr",color="hotel",markers=True,labels={"month":"Arrival month","realized_adr":"ADR (source units)"},color_discrete_sequence=colors),"adr")
    with b:
        st.subheader("Estimated room revenue")
        show(px.bar(monthly,x="month",y="estimated_revenue",color="hotel",labels={"month":"Arrival month","estimated_revenue":"Estimated revenue (source units)"},color_discrete_sequence=colors),"revenue")
    st.subheader("Pricing and revenue by hotel")
    st.dataframe(byhotel[["hotel","room_nights","realized_adr","estimated_revenue"]].round(2),hide_index=True,width="stretch")
with tabs[2]:
    a,b = st.columns(2)
    with a:
        st.subheader("Booking status")
        status=pd.DataFrame({"status":["Non-canceled","Canceled"],"bookings":[m.non_canceled,m.cancellations]})
        show(px.pie(status,names="status",values="bookings",hole=.55,color_discrete_sequence=colors),"status")
    with b:
        st.subheader("Cancellation rate by hotel")
        show(px.bar(byhotel,x="hotel",y="cancellation_pct",color="hotel",text_auto=".1f",labels={"cancellation_pct":"Cancellation rate (%)"},color_discrete_sequence=colors),"cancelhotel")
    st.subheader("Cancellation rate by lead time")
    show(px.bar(lead,x="lead_band",y="cancellation_pct",hover_data=["bookings"],category_orders={"lead_band":BANDS},labels={"lead_band":"Days before arrival","cancellation_pct":"Cancellation rate (%)"},color_discrete_sequence=colors),"lead")
    st.subheader("Market segments")
    st.dataframe(bysegment[["market_segment","bookings","cancellations","cancellation_pct","estimated_revenue"]].round(2),hide_index=True,width="stretch")
with tabs[3]:
    st.subheader("Pricing recommendations to test")
    for title, body in recommendations(f):
        st.markdown(f"**{title}**")
        st.write(body)
    st.write("Compare ADR with booked room nights and estimated revenue before changing rates. Use controlled tests and actual capacity data before implementing pricing changes.")
    st.info("These are descriptive hypotheses based on the current filters, not optimal price predictions or causal evidence.")
with tabs[4]:
    st.subheader("Methodology")
    st.markdown("""
- Invalid or missing required fields, nonnumeric values, negative ADR/lead time, invalid dates and zero-night bookings are excluded. Identical rows are retained.
- Cancellation rate = canceled records / all records × 100.
- Booked room nights = (weekday nights + weekend nights) × (1 − canceled flag).
- Estimated room revenue = ADR × non-canceled booked room nights.
- Estimated realized ADR = estimated revenue / non-canceled booked room nights.
- Nights and revenue are attributed to the arrival month, not spread across stay dates. Partial months must be interpreted carefully.
- Actual occupancy requires available room inventory. Revenue is not verified payment data. The app uses pandas; a separate optional Spark batch pipeline is provided.
""")
    st.download_button("Download filtered monthly summary",monthly.to_csv(index=False),"monthly_summary.csv","text/csv")
    st.download_button("Download filtered hotel summary",byhotel.to_csv(index=False),"hotel_summary.csv","text/csv")
    st.download_button("Download filtered lead-time summary",lead.to_csv(index=False),"lead_time.csv","text/csv")
    st.download_button("Download filtered overview",summarize(f).to_csv(index=False),"overview.csv","text/csv")
    st.dataframe(monthly.round(2),hide_index=True,width="stretch")
