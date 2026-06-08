
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import pycountry
from streamlit_plotly_events import plotly_events

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="WHO COVID-19 Intelligence Center",
    page_icon="🌍",
    layout="wide"
)

# =====================================================
# STYLING
# =====================================================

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

# =====================================================
# LOAD DATA
# =====================================================

@st.cache_data
def load_data():
    global_df = pd.read_csv("WHO-COVID-19-global-data.csv")
    table_df = pd.read_csv("WHO-COVID-19-global-table-data.csv")
    return global_df, table_df

global_df, table_df = load_data()

# =====================================================
# CLEAN DATA
# =====================================================

global_df["Date_reported"] = pd.to_datetime(global_df["Date_reported"])

global_df = global_df[global_df["Country"].str.strip() != "Global"].copy()
table_df = table_df[table_df["Name"].str.strip() != "Global"].copy()

global_df["WHO_region"] = (
    global_df["WHO_region"]
    .dropna()
)

global_df = global_df[
    global_df["WHO_region"].astype(str).str.strip() != ""
].copy()

# Standardize region names between datasets
region_mapping = {
    "Africa": "AFRO",
    "Americas": "AMRO",
    "Eastern Mediterranean": "EMRO",
    "Europe": "EURO",
    "South-East Asia": "SEARO",
    "Western Pacific": "WPRO",
    "Other": "OTHER"
}

table_df["WHO Region"] = (
    table_df["WHO Region"]
    .replace(region_mapping)
)

table_df = table_df[
    table_df["WHO Region"].isin(global_df["WHO_region"].unique())
].copy()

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

    special_cases = {
        "XK": "XKX"
    }

    if pd.isna(code):
        return None

    code = str(code).strip()

    if code in special_cases:
        return special_cases[code]

    try:
        country = pycountry.countries.get(alpha_2=code)
        return country.alpha_3 if country else None
    except:
        return None

global_df["ISO3"] = global_df["Country_code"].apply(iso2_to_iso3)

# =====================================================
# HEADER
# =====================================================

st.title("🌍 WHO COVID-19 Intelligence Center")

st.markdown("""
### Role
Senior Public Health Analyst – World Health Organization (WHO)

### Stakeholders
- Government Health Officials
- Public Health Policymakers
- Pandemic Response Teams

### Dashboard Objective
Analyze the spread of COVID-19 across countries and regions to identify patterns, mortality burden, and lessons for future pandemic preparedness.
""")

# =====================================================
# SIDEBAR FILTERS
# =====================================================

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

# =====================================================
# KPI SECTION
# =====================================================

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

# =====================================================
# COUNTRY SNAPSHOT
# =====================================================

latest_country_data = (
    filtered_df
    .dropna(subset=["ISO3"])
    .sort_values("Date_reported")
    .groupby(["Country", "ISO3", "WHO_region"])
    .last()
    .reset_index()
)

# =====================================================
# MAP + PROFILE
# =====================================================

map_col, profile_col = st.columns([3, 1])

with map_col:

    st.subheader("🌎 Global Distribution of COVID‑19 Cases")

    fig_map = px.choropleth(
        latest_country_data,
        locations="ISO3",
        color="Cumulative_cases",
        hover_name="Country",
        color_continuous_scale="Blues",
        projection="natural earth"
    )

    if selected_region == "EURO":
        fig_map.update_geos(center=dict(lat=54, lon=15), projection_scale=3)

    elif selected_region == "AMRO":
        fig_map.update_geos(center=dict(lat=15, lon=-75), projection_scale=2)

    elif selected_region == "AFRO":
        fig_map.update_geos(center=dict(lat=0, lon=20), projection_scale=2.5)

    elif selected_region == "EMRO":
        fig_map.update_geos(center=dict(lat=25, lon=45), projection_scale=3)

    elif selected_region == "SEARO":
        fig_map.update_geos(center=dict(lat=15, lon=90), projection_scale=3)

    elif selected_region == "WPRO":
        fig_map.update_geos(center=dict(lat=20, lon=120), projection_scale=2.5)

    fig_map.update_layout(
        height=700,
        margin=dict(l=0, r=0, t=0, b=0)
    )

    selected_points = plotly_events(
        fig_map,
        click_event=True,
        key="worldmap"
    )

with profile_col:

    st.subheader("Country Profile")

    selected_country = None

    if len(selected_points) > 0:
        idx = selected_points[0]["pointNumber"]
        selected_country = latest_country_data.iloc[idx]["Country"]

    if selected_country:

        country_row = latest_country_data[
            latest_country_data["Country"] == selected_country
        ].iloc[0]

        st.metric("Country", country_row["Country"])
        st.metric("Cases", f"{int(country_row['Cumulative_cases']):,}")
        st.metric("Deaths", f"{int(country_row['Cumulative_deaths']):,}")
        st.metric("Region", country_row["WHO_region"])

    else:
        st.info("Click a country on the map.")

# =====================================================
# MONTHLY ANALYSIS
# =====================================================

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

# =====================================================
# REGIONAL CONTRIBUTION ANALYSIS
# =====================================================

st.header("Regional Contribution to Global Cases")

regional_df = table_df.copy()

if selected_region != "All":
    regional_df = regional_df[
        regional_df["WHO Region"] == selected_region
    ]

regional_summary = (
    regional_df
    .groupby("WHO Region")[
        ["Cases - cumulative total", "Deaths - cumulative total"]
    ]
    .sum()
    .reset_index()
)

regional_long = regional_summary.melt(
    id_vars="WHO Region",
    value_vars=[
        "Cases - cumulative total",
        "Deaths - cumulative total"
    ],
    var_name="Metric",
    value_name="Total"
)

fig_regional = px.bar(
    regional_long,
    x="WHO Region",
    y="Total",
    color="Metric",
    barmode="group",
    title="Regional Contribution Comparison",
    color_discrete_sequence=["#1f77b4", "#d62728"]
)

fig_regional.update_layout(
    height=600,
    xaxis_title="WHO Region",
    yaxis_title="Total Count"
)

st.plotly_chart(fig_regional, use_container_width=True)


# =====================================================
# BUBBLE CHART
# =====================================================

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

if selected_region != "All":
    bubble_df = bubble_df[
        bubble_df["WHO Region"] == selected_region
    ]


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

# =====================================================
# TOP COUNTRIES
# =====================================================

left, right = st.columns(2)

with left:

    top_df = table_df.copy()

    if selected_region != "All":
        top_df = top_df[
            top_df["WHO Region"] == selected_region
        ]

    top_cases = top_df.nlargest(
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

    top_deaths = top_df.nlargest(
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

# =====================================================
# DYNAMIC INSIGHTS
# =====================================================

st.header("Interactive Insights")

if selected_region == "All":

    highest_cases = table_df.loc[
        table_df["Cases - cumulative total"].idxmax()
    ]

    st.success(
        f"🌍 {highest_cases['Name']} recorded the highest cumulative number of COVID‑19 cases globally."
    )

else:

    regional = table_df[
        table_df["WHO Region"] == selected_region
    ]

    if len(regional) > 0:

        highest_cases = regional.loc[
            regional["Cases - cumulative total"].idxmax()
        ]

        st.success(
            f"📊 Within {selected_region}, {highest_cases['Name']} recorded the highest cumulative number of COVID‑19 cases."
        )

if selected_country:

    st.info(
        f"🔍 Selected Country: {selected_country}. Use the map to compare countries and explore their pandemic burden."
    )

# =====================================================
# RECOMMENDATIONS
# =====================================================

st.header("Recommendations")

st.markdown("""
1. Strengthen disease surveillance systems.

2. Improve international data sharing.

3. Expand healthcare surge capacity.

4. Maintain emergency preparedness plans.

5. Invest in early warning systems.
""")

# =====================================================
# LIMITATIONS
# =====================================================

st.header("Limitations")

st.markdown("""
- Reporting quality varied across countries.

- Underreporting may have occurred.

- Testing capacity changed over time.

- Reporting delays may affect trend interpretation.
""")
