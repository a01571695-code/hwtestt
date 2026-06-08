
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import pycountry
from streamlit_plotly_events import plotly_events

#configuration

st.set_page_config(
    page_title="WHO COVID-19 Intelligence Center",
    page_icon="🌍",
    layout="wide"
)

#styling
st.markdown("""
<style>
.stApp {background-color:white;}
[data-testid="stMetric"]{
    background:#F3F6FA;
    padding:15px;
    border-radius:10px;
}
</style>
""", unsafe_allow_html=True)

# datasets 
@st.cache_data
def load_data():
    global_df = pd.read_csv("WHO-COVID-19-global-data.csv")
    table_df = pd.read_csv("WHO-COVID-19-global-table-data.csv")
    return global_df, table_df

global_df, table_df = load_data()

# cleaning data 
global_df["Date_reported"] = pd.to_datetime(global_df["Date_reported"])

global_df = global_df[global_df["Country"].str.strip() != "Global"].copy()
table_df = table_df[table_df["Name"].str.strip() != "Global"].copy()

global_df["WHO_region"] = (
    global_df["WHO_region"]
    .fillna("Unknown")
    .astype(str)
)

table_df["WHO Region"] = (
    table_df["WHO Region"]
    .fillna("Unknown")
    .astype(str)
)

numeric_cols_global = [
    "New_cases",
    "Cumulative_cases",
    "New_deaths",
    "Cumulative_deaths"
]

for col in numeric_cols_global:
    global_df[col] = pd.to_numeric(
        global_df[col],
        errors="coerce"
    ).fillna(0)

numeric_cols_table = [
    "Cases - cumulative total",
    "Deaths - cumulative total"
]

for col in numeric_cols_table:
    table_df[col] = pd.to_numeric(
        table_df[col],
        errors="coerce"
    ).fillna(0)

def iso2_to_iso3(code):
    try:
        return pycountry.countries.get(alpha_2=str(code)).alpha_3
    except:
        return None

global_df["ISO3"] = global_df["Country_code"].apply(iso2_to_iso3)

# title

st.title("🌍 WHO COVID-19 Intelligence Center")

# filters
st.sidebar.header("Dashboard Controls")

regions = ["All"] + sorted(
    global_df["WHO_region"]
    .unique()
    .tolist()
)

selected_region = st.sidebar.selectbox(
    "WHO Region",
    regions
)

if selected_region == "All":
    filtered_df = global_df.copy()
else:
    filtered_df = global_df[global_df["WHO_region"] == selected_region].copy()

st.sidebar.subheader("Date Range")

start_date = st.sidebar.date_input(
    "Start Date",
    filtered_df["Date_reported"].min()
)

end_date = st.sidebar.date_input(
    "End Date",
    filtered_df["Date_reported"].max()
)

filtered_df = filtered_df[
    (filtered_df["Date_reported"] >= pd.to_datetime(start_date))
    &
    (filtered_df["Date_reported"] <= pd.to_datetime(end_date))
]

# KPIs
latest_date = filtered_df["Date_reported"].max()

latest_snapshot = filtered_df[
    filtered_df["Date_reported"] == latest_date
]

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Cases",
        f"{int(latest_snapshot['Cumulative_cases'].sum()):,}"
    )

with col2:
    st.metric(
        "Total Deaths",
        f"{int(latest_snapshot['Cumulative_deaths'].sum()):,}"
    )

with col3:
    st.metric(
        "Countries",
        latest_snapshot["Country"].nunique()
    )

with col4:
    cfr = (
        latest_snapshot["Cumulative_deaths"].sum()
        / max(latest_snapshot["Cumulative_cases"].sum(), 1)
    ) * 100

    st.metric(
        "Fatality Rate",
        f"{cfr:.2f}%"
    )

# first visual
latest_country_data = (
    filtered_df
    .sort_values("Date_reported")
    .groupby(["Country", "ISO3", "WHO_region"])
    .last()
    .reset_index()
)

st.header("Global Distribution of COVID-19 Cases 💉 ")

st.markdown("""
This map shows the cumulative number of COVID-19 cases
reported by each country.
""")

latest_country_data = (
    global_df
    .groupby("Country")["Cumulative_cases"]
    .max()
    .reset_index()
)

fig_map = px.choropleth(
    latest_country_data,
    locations="Country",
    locationmode="country names",
    color="Cumulative_cases",
    hover_name="Country",
    color_continuous_scale="Blues",
    projection="natural earth",
    title="Cumulative COVID-19 Cases by Country"
)

fig_map.update_layout(
    paper_bgcolor="white",
    plot_bgcolor="white",
    font=dict(color="black")
)

st.plotly_chart(
    fig_map,
    use_container_width=True
)

# second visual
st.header("Pandemic Evolution")

monthly_df = filtered_df.copy()

monthly_df["Month"] = (
    monthly_df["Date_reported"]
    .dt.to_period("M")
    .astype(str)
)

monthly_summary = (
    monthly_df
    .groupby("Month")[["New_cases", "New_deaths"]]
    .sum()
    .reset_index()
)

c1, c2 = st.columns(2)

with c1:

    fig_cases = px.bar(
        monthly_summary,
        x="Month",
        y="New_cases",
        color="New_cases",
        color_continuous_scale="Blues",
        title="Monthly COVID-19 Cases"
    )

    st.plotly_chart(fig_cases, use_container_width=True)

with c2:

    fig_deaths = px.bar(
        monthly_summary,
        x="Month",
        y="New_deaths",
        color="New_deaths",
        color_continuous_scale="Reds",
        title="Monthly COVID-19 Deaths"
    )

    st.plotly_chart(fig_deaths, use_container_width=True)


# third visual
st.header("Cases vs Deaths vs Fatality Rate")

table_df["CFR"] = (
    table_df["Deaths - cumulative total"]
    / table_df["Cases - cumulative total"]
) * 100

table_df["CFR"] = table_df["CFR"].replace(
    [np.inf, -np.inf],
    np.nan
)

table_df["CFR"] = table_df["CFR"].fillna(0)

bubble_df = table_df[table_df["CFR"] >= 0].copy()

fig_bubble = px.scatter(
    bubble_df,
    x="Cases - cumulative total",
    y="Deaths - cumulative total",
    size="CFR",
    color="WHO Region",
    hover_name="Name",
    title="Country Burden Analysis"
)

st.plotly_chart(fig_bubble, use_container_width=True)

# fourth visual
left, right = st.columns(2)

with left:

    top_cases = table_df.nlargest(
        15,
        "Cases - cumulative total"
    )

    fig_top_cases = px.bar(
        top_cases,
        x="Cases - cumulative total",
        y="Name",
        orientation="h",
        color="Cases - cumulative total",
        title="Top 15 Countries by Cases"
    )

    st.plotly_chart(fig_top_cases, use_container_width=True)

with right:

    top_deaths = table_df.nlargest(
        15,
        "Deaths - cumulative total"
    )

    fig_top_deaths = px.bar(
        top_deaths,
        x="Deaths - cumulative total",
        y="Name",
        orientation="h",
        color="Deaths - cumulative total",
        title="Top 15 Countries by Deaths"
    )

    st.plotly_chart(fig_top_deaths, use_container_width=True)

# recs
st.header("Recommendations")

st.markdown("""
1. Strengthen disease surveillance systems.

2. Improve international data sharing.

3. Expand healthcare surge capacity.

4. Maintain emergency preparedness plans.

5. Invest in early warning systems.
""")

# limitations
st.header("Limitations")

st.markdown("""
- Reporting quality varied across countries.

- Underreporting may have occurred.

- Testing capacity changed over time.

- Reporting delays may affect trend interpretation.
""")
