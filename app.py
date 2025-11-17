import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="AI Wholesaling MVP", layout="wide")
st.title("AI Wholesaling – Night-One MVP")

# Sidebar controls
st.sidebar.header("Assumptions")
buyer_profit_floor_pct = st.sidebar.slider("Buyer profit floor (% of ARV)", 5, 25, 12)
reno_per_sqft = st.sidebar.number_input("Renovation $/sqft (0–60)", min_value=0, max_value=200, value=25)
fee_pct = st.sidebar.slider("Closing/holding/fees (% of ARV)", 0, 10, 5)
condition_boost = st.sidebar.slider("Condition boost factor (0–6%)", 0.00, 0.06, 0.03, step=0.01)

st.sidebar.header("Data")
prop_file = st.sidebar.file_uploader("Upload properties.csv", type=["csv"])
comp_file = st.sidebar.file_uploader("Upload comps.csv", type=["csv"])

if prop_file is None or comp_file is None:
    st.info("Using sample data. Upload your own CSVs to replace.")
    props = pd.read_csv("data/properties.sample.csv")
    comps = pd.read_csv("data/comps.sample.csv")
else:
    props = pd.read_csv(prop_file)
    comps = pd.read_csv(comp_file)

# Basic cleaning
for col in ["sqft","list_price","beds","baths","year_built"]:
    if col in props.columns:
        props[col] = pd.to_numeric(props[col], errors="coerce")

for col in ["sqft","sold_price","beds","baths","year_built"]:
    if col in comps.columns:
        comps[col] = pd.to_numeric(comps[col], errors="coerce")

props = props.dropna(subset=["zip","list_price","sqft"])
comps = comps.dropna(subset=["zip","sold_price","sqft"])

# Compute neighborhood comp PPSQ medians (zip + beds ±1, baths rounded)
def round_baths(x):
    try:
        return int(np.round(float(x)))
    except:
        return np.nan

props["baths_r"] = props["baths"].apply(round_baths)
comps["baths_r"] = comps["baths"].apply(round_baths)

comps["ppsq_sold"] = comps["sold_price"] / comps["sqft"]
grp = comps.groupby(["zip","beds","baths_r"])["ppsq_sold"].median().reset_index()
grp.rename(columns={"ppsq_sold":"ppsq_comp_median"}, inplace=True)

# Merge with exact group first, fallback to zip-only median if missing
zip_median = comps.groupby("zip")["ppsq_sold"].median().rename("ppsq_zip_med").reset_index()
props = props.merge(grp, how="left", on=["zip","beds","baths_r"]).merge(zip_median, how="left", on="zip")
props["ppsq_base"] = props["ppsq_comp_median"].fillna(props["ppsq_zip_med"])
props["ppsq_list"] = props["list_price"] / props["sqft"]

# Condition proxy & ARV
cond_score = (
    (props["year_built"].fillna(props["year_built"].median()) - 1975)/50
).clip(lower=0, upper=1.5)
props["ARV"] = props["ppsq_base"] * props["sqft"] * (1 + condition_boost*cond_score.fillna(0))

# Costs & spreads
props["reno"] = reno_per_sqft * props["sqft"]
props["fees"] = (fee_pct/100.0) * props["ARV"]
props["buyer_cost"] = props["list_price"] + props["reno"] + props["fees"]
props["gross"] = props["ARV"] - props["buyer_cost"]
props["gross_pct_ARV"] = props["gross"] / props["ARV"]

# Z-score on PPSQ list vs base
props["ppsq_diff"] = props["ppsq_list"] - props["ppsq_base"]
props["ppsq_diff_z"] = (props["ppsq_diff"] - props["ppsq_diff"].mean()) / (props["ppsq_diff"].std(ddof=0) + 1e-6)

# Assignment capacity (your fee headroom)
buyer_floor = (buyer_profit_floor_pct/100.0) * props["ARV"]
props["assignment_cap"] = (props["gross"] - buyer_floor).clip(lower=0)

# Final score: margin %, undervaluation (negative z is good), DOM bonus
dom_bonus = (props["dom"].fillna(0) >= 30).astype(int) * 0.1
props["score"] = (
    0.6*props["gross_pct_ARV"].fillna(0) +
    0.3*(-props["ppsq_diff_z"].fillna(0)) +
    0.1*dom_bonus
)

ranked = props.sort_values("score", ascending=False)

st.subheader("Top Ranked Deals")
show_cols = ["address","zip","list_price","sqft","beds","baths","ARV","gross","gross_pct_ARV","assignment_cap","score","dom"]
st.dataframe(ranked[show_cols].head(50), use_container_width=True)

st.download_button(
    "Download ranked_deals.csv",
    ranked[show_cols].to_csv(index=False).encode("utf-8"),
    file_name="ranked_deals.csv",
    mime="text/csv"
)

# Seller call sheet scaffold
seller_cols = ["address","zip","list_price","sqft","beds","baths","ARV","assignment_cap"]
st.download_button(
    "Download seller_calls.csv",
    ranked[seller_cols].head(200).to_csv(index=False).encode("utf-8"),
    file_name="seller_calls.csv",
    mime="text/csv"
)

st.caption("MVP: manual CSVs today; replace with scrapers/APIs, CRM + SMS, and smarter ARV next.")
