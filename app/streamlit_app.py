"""Customer segmentation dashboard (RFM + K-Means).

Run from the project root:
    streamlit run app/streamlit_app.py
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
SEG_PATH = ROOT / "data" / "processed" / "customer_segments.csv"
COHORT_PATH = ROOT / "data" / "processed" / "cohort_retention.csv"

SEGMENT_ORDER = ["Champions", "Loyal", "Potential loyalists", "New", "Need attention", "At risk", "Hibernating"]
SEGMENT_COLOURS = {"Champions": "#2E7D32", "Loyal": "#66BB6A", "Potential loyalists": "#4C72B0", "New": "#8FB1E0",
                   "Need attention": "#DD8452", "At risk": "#C44E52", "Hibernating": "#9E9E9E"}
ACTIONS = {
    "Champions": "Protect: VIP perks, early access to the Christmas range, account manager for the largest buyers.",
    "Loyal": "Grow: volume discounts and cross-sell best-sellers to move them up to Champion.",
    "Potential loyalists": "Nurture: loyalty offer on their next order to build the habit.",
    "New": "Onboard: welcome series plus a second-order incentive within 30 days.",
    "Need attention": "Re-engage: new-season product reminders and a limited-time offer.",
    "At risk": "Win back: personalised offer before the Sep–Nov buying season. Highest-return campaign.",
    "Hibernating": "Low cost only: automated email, exclude from paid campaigns.",
}

st.set_page_config(page_title="Customer Segmentation", page_icon="🎯", layout="wide")


@st.cache_data
def load():
    seg = pd.read_csv(SEG_PATH, parse_dates=["first_purchase", "last_purchase"])
    cohort = pd.read_csv(COHORT_PATH, index_col=0)
    return seg, cohort


df, cohort = load()

st.title("🎯 Customer Segmentation Dashboard")
st.caption("UK online gift retailer, Dec 2009 – Dec 2011. Customers segmented with SQL-based RFM scoring and K-Means clustering.")

with st.sidebar:
    st.header("Filters")
    uk_only = st.radio("Market", ["All countries", "UK only", "International only"])
    segs = st.multiselect("RFM segment", SEGMENT_ORDER, default=SEGMENT_ORDER)
f = df[df["segment"].isin(segs)]
if uk_only == "UK only":
    f = f[f["Country"] == "United Kingdom"]
elif uk_only == "International only":
    f = f[f["Country"] != "United Kingdom"]

tab_seg, tab_cohort, tab_lookup = st.tabs(["Segments & actions", "Cohort retention", "Customer lookup"])

with tab_seg:
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Customers", f"{len(f):,}")
    k2.metric("Revenue", f"£{f['monetary'].sum() / 1e6:,.2f}m")
    k3.metric("Avg spend per customer", f"£{f['monetary'].mean():,.0f}" if len(f) else "–")
    k4.metric("Repeat customers", f"{(f['frequency'] > 1).mean():.0%}" if len(f) else "–")

    summary = (f.groupby("segment")
                .agg(customers=("CustomerID", "count"), revenue=("monetary", "sum"),
                     avg_recency_days=("recency_days", "mean"), avg_orders=("frequency", "mean"), avg_spend=("monetary", "mean"))
                .reindex([s for s in SEGMENT_ORDER if s in segs]).dropna().reset_index())
    summary["customer_share"] = summary["customers"] / summary["customers"].sum()
    summary["revenue_share"] = summary["revenue"] / summary["revenue"].sum()

    c1, c2 = st.columns(2)
    long = summary.melt(id_vars="segment", value_vars=["customer_share", "revenue_share"], var_name="measure", value_name="share")
    long["measure"] = long["measure"].map({"customer_share": "% of customers", "revenue_share": "% of revenue"})
    fig = px.bar(long, y="segment", x="share", color="measure", barmode="group", orientation="h",
                 color_discrete_sequence=["#4C72B0", "#C44E52"], title="Customers vs revenue by segment")
    fig.update_layout(xaxis_tickformat=".0%", yaxis_title="", xaxis_title="", legend_title="",
                      yaxis={"categoryorder": "array", "categoryarray": summary["segment"].tolist()[::-1]})
    c1.plotly_chart(fig, use_container_width=True)

    fig = px.scatter(f.sample(min(len(f), 3000), random_state=1), x="recency_days", y="monetary", color="segment",
                     size="frequency", size_max=25, log_y=True, opacity=0.6, color_discrete_map=SEGMENT_COLOURS,
                     category_orders={"segment": SEGMENT_ORDER}, title="Recency vs spend (size = orders)",
                     hover_data=["CustomerID", "Country", "frequency"])
    fig.update_layout(xaxis_title="Days since last order", yaxis_title="Total spend £ (log)")
    c2.plotly_chart(fig, use_container_width=True)

    st.subheader("Segment playbook")
    table = summary.assign(action=summary["segment"].map(ACTIONS))[
        ["segment", "customers", "customer_share", "revenue_share", "avg_recency_days", "avg_orders", "avg_spend", "action"]]
    st.dataframe(table, hide_index=True, use_container_width=True, column_config={
        "segment": "Segment", "customers": "Customers",
        "customer_share": st.column_config.NumberColumn("% customers", format="percent"),
        "revenue_share": st.column_config.NumberColumn("% revenue", format="percent"),
        "avg_recency_days": st.column_config.NumberColumn("Avg days since order", format="%.0f"),
        "avg_orders": st.column_config.NumberColumn("Avg orders", format="%.1f"),
        "avg_spend": st.column_config.NumberColumn("Avg spend £", format="%.0f"),
        "action": st.column_config.TextColumn("Recommended action", width="large")})

    st.subheader("Export a campaign list")
    pick = st.selectbox("Segment", [s for s in SEGMENT_ORDER if s in segs], index=0)
    camp = f[f["segment"] == pick].sort_values("monetary", ascending=False)[
        ["CustomerID", "Country", "recency_days", "frequency", "monetary", "rfm_code", "cluster_name"]]
    st.caption(f"{len(camp):,} customers · £{camp['monetary'].sum():,.0f} lifetime spend · {ACTIONS[pick]}")
    st.download_button(f"⬇️ Download {pick} list (CSV)", camp.to_csv(index=False), f"{pick.lower().replace(' ', '_')}_customers.csv", "text/csv")

with tab_cohort:
    st.subheader("Monthly cohort retention")
    st.caption("Share of each month's new customers who ordered again N months later (all customers; filters don't apply).")
    fig = px.imshow(cohort.values, x=[str(c) for c in cohort.columns], y=cohort.index.astype(str), text_auto=".0%",
                    color_continuous_scale="Blues", zmin=0, zmax=0.5, aspect="auto")
    fig.update_layout(xaxis_title="Months since first purchase", yaxis_title="First-purchase month", coloraxis_showscale=False, height=560)
    st.plotly_chart(fig, use_container_width=True)
    st.info("Only about 1 in 5 new customers orders again the next month, so the **second order is the biggest leak**. "
            "Retention rises each Sep–Nov as customers come back for the Christmas season.")

with tab_lookup:
    st.subheader("Look up a customer")
    ids = df.sort_values("monetary", ascending=False)["CustomerID"].tolist()  # highest spenders first
    cid = st.selectbox("Customer ID (type to search; sorted by spend)", ids, index=0)
    if cid is not None:
        c = df[df["CustomerID"] == cid].iloc[0]
        a, b, d, e = st.columns(4)
        a.metric("Segment", c["segment"]); b.metric("RFM code", str(c["rfm_code"]))
        d.metric("Cluster", c["cluster_name"]); e.metric("Country", c["Country"])
        a.metric("Days since last order", int(c["recency_days"])); b.metric("Orders", int(c["frequency"]))
        d.metric("Total spend", f"£{c['monetary']:,.0f}"); e.metric("Customer since", c["first_purchase"].strftime("%b %Y"))
        st.success(f"**Recommended action:** {ACTIONS[c['segment']]}")
