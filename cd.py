
import streamlit as st
import pandas as pd

import plotly.express as px

import matplotlib.pyplot as plt

import seaborn as sns

# streamlit page 

st.set_page_config(
    page_title="Global COVID-19 Impact Dashboard",
    page_icon="🌍",
    layout="wide"
)

st.markdown("""
<style>

/* Main page */
.stApp {
    background-color: white;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #EAF2FB;
}

/* Sidebar text */
section[data-testid="stSidebar"] * {
    color: black !important;
}

/* Select boxes */
[data-baseweb="select"] > div {
    background-color: #F0F2F6 !important;
}

/* Date inputs */
[data-testid="stDateInput"] input {
    background-color: #F0F2F6 !important;
}

/* KPI Cards */
[data-testid="stMetric"] {
    background-color: #F3F6FA;
    padding: 15px;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)

# data sets 

@st.cache_data
def load_data():

    # WHO daily COVID dataset
    global_df = pd.read_csv(
        "WHO-COVID-19-global-data.csv"
    )

    # WHO summary country dataset
    table_df = pd.read_csv(
        "WHO-COVID-19-global-table-data.csv"
    )

    return global_df, table_df


global_df, table_df = load_data()

# cleaning the data

global_df["Date_reported"] = pd.to_datetime(
    global_df["Date_reported"]
)

global_df.fillna(0, inplace=True)

table_df.fillna(0, inplace=True)

table_df["Cases - cumulative total"] = pd.to_numeric(
    table_df["Cases - cumulative total"],
    errors="coerce"
)

table_df["Deaths - cumulative total"] = pd.to_numeric(
    table_df["Deaths - cumulative total"],
    errors="coerce"
)

# Convert date column to datetime format
global_df["Date_reported"] = pd.to_datetime(
    global_df["Date_reported"]
)

# =====================================================
# REMOVE GLOBAL AGGREGATED ROWS
# =====================================================

global_df = global_df[
    global_df["Country"] != "Global"
]

table_df = table_df[
    table_df["Name"] != "Global"
]

# Dashboard Head 

st.title(" Global COVID-19 Impact Dashboard 🌍")

st.markdown("""
#### My Role : Senior Public Health Analyst at the World Health Organization (WHO)

### Stakeholders
- Government Health Officials
- Public Health Policymakers
- Pandemic Response Teams

### Dashboard Objective
Analyze the spread of COVID-19 across regions and countries
to identify trends, mortality patterns and lessons for future
pandemic preparedness.
""")

# summary

st.header("Executive Summary")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Total Cases",
        f"{global_df['New_cases'].sum():,.0f}"
    )

with col2:
    st.metric(
        "Total Deaths",
        f"{global_df['New_deaths'].sum():,.0f}"
    )

with col3:
    st.metric(
        "Countries Reported",
        table_df.shape[0]
    )


# Filters

st.sidebar.header("Dashboard Filters")

regions = ["All Regions"] + sorted(
    global_df["WHO_region"]
    .dropna()
    .astype(str)
    .unique()
    .tolist()
)

selected_region = st.sidebar.selectbox(
    "Select WHO Region",
    regions
)

if selected_region == "All Regions":
    filtered_df = global_df.copy()

else:
    filtered_df = global_df[
        global_df["WHO_region"] == selected_region
    ]

start_date = st.sidebar.date_input(
    "Start Date",
    global_df["Date_reported"].min()
)

end_date = st.sidebar.date_input(
    "End Date",
    global_df["Date_reported"].max()
)

filtered_df = filtered_df[
    (filtered_df["Date_reported"] >= pd.to_datetime(start_date))
    &
    (filtered_df["Date_reported"] <= pd.to_datetime(end_date))
]

# =====================================================
# GLOBAL COVID CASES WORLD MAP
# =====================================================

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
# =====================================================
# STEP 8: GLOBAL CASES TIMELINE
# =====================================================

st.header("Cases Over Time")

st.markdown("""
This visualization highlights the evolution of reported COVID-19 cases,
revealing the timing and intensity of major pandemic waves.
""")

daily_cases = filtered_df.groupby(
    "Date_reported"
)["New_cases"].sum().reset_index()

fig_cases = px.line(
    daily_cases,
    x="Date_reported",
    y="New_cases",
    title="Daily Reported Cases"
)

fig_cases.update_traces(
    line=dict(color="#005EB8", width=3)
)

st.plotly_chart(
    fig_cases,
    use_container_width=True
)

# =====================================================
# STEP 9: GLOBAL DEATHS TIMELINE
# =====================================================

st.header("Deaths Over Time")

st.markdown("""
Understanding mortality trends helps evaluate the severity of different
COVID-19 waves and the effectiveness of public health responses.
""")

daily_deaths = filtered_df.groupby(
    "Date_reported"
)["New_deaths"].sum().reset_index()

fig, ax = plt.subplots(
    figsize=(12, 5)
)

ax.plot(
    daily_deaths["Date_reported"],
    daily_deaths["New_deaths"],
    color="#005EB8",
    linewidth=2
)

ax.set_title("Daily Reported Deaths")

st.pyplot(fig)

# =====================================================
# STEP 13: CASES VS DEATHS BUBBLE CHART
# =====================================================

st.header("Relationship Between Cases and Deaths")

st.markdown("""
Each bubble represents a country. Larger bubbles indicate
higher mortality, helping stakeholders identify countries
that experienced the greatest overall burden.
""")

fig_bubble = px.scatter(
    table_df,
    x="Cases - cumulative total",
    y="Deaths - cumulative total",
    size="Deaths - cumulative total",
    color="WHO Region",
    hover_name="Name",
    title="Cases vs Deaths by Country"
)

fig_bubble.update_layout(
    paper_bgcolor="white",
    plot_bgcolor="white",
    font=dict(color="black")
)

st.plotly_chart(
    fig_bubble,
    use_container_width=True
) 

# =====================================================
# STEP 12A: COVID BURDEN TREEMAP
# =====================================================

st.header("Global COVID-19 Burden by Country")

st.markdown("""
The size of each rectangle represents cumulative COVID-19 cases.
This visualization highlights which countries contributed most
to the global burden.
""")

fig_tree = px.treemap(
    table_df,
    path=["WHO Region", "Name"],
    values="Cases - cumulative total",
    color="Deaths - cumulative total",
    color_continuous_scale="Blues"
)

fig_tree.update_layout(
    paper_bgcolor="white",
    font=dict(color="black")
)

st.plotly_chart(
    fig_tree,
    use_container_width=True
)

# =====================================================
# STEP 12: COUNTRIES WITH HIGHEST MORTALITY
# =====================================================

st.header("Countries with Highest Mortality")

top_deaths = table_df.nlargest(
    10,
    "Deaths - cumulative total"
)

fig_top_deaths = px.bar(
    top_deaths,
    x="Deaths - cumulative total",
    y="Name",
    orientation="h",
    color="Deaths - cumulative total",
    color_continuous_scale="Blues"
)

st.plotly_chart(
    fig_top_deaths,
    use_container_width=True
)

# =====================================================
# STEP 14: KEY FINDINGS
# =====================================================

st.header("Key Findings")

st.markdown("""
- Multiple waves of COVID-19 occurred throughout the pandemic.

- Europe and the Americas accumulated the largest number of reported cases.

- Mortality generally increased alongside case growth.

- Significant differences existed across WHO regions.

- Regional trends suggest varying effectiveness of public health responses.
""")
# =====================================================
# STEP 16: LIMITATIONS
# =====================================================

st.header("Limitations")

st.markdown("""
- Reporting quality varied across countries.

- Underreporting may have occurred.

- Testing availability changed over time.

- Delays in reporting may affect trend interpretation.
""")

# =====================================================
# STEP 17: DATA SOURCE
# =====================================================

st.markdown("---")

st.caption(
    "Source: World Health Organization (WHO) COVID-19 Data Repository"
)
