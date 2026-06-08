
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
import matplotlib.pyplot as plt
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
.stApp {
    background-color:white;
}
[data-testid="stMetric"]{
    background-color:#F3F6FA;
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

global_df = global_df[global_df["Country"].str.strip() != "Global"]
table_df = table_df[table_df["Name"].str.strip() != "Global"]

def iso2_to_iso3(code):
    try:
        return pycountry.countries.get(alpha_2=code).alpha_3
    except:
        return None

global_df["ISO3"] = global_df["Country_code"].apply(iso2_to_iso3)

# =====================================================
# HEADER
# =====================================================

st.title("🌍 WHO COVID-19 Intelligence Center")

st.markdown("""
### Role
Senior Public Health Analyst – World Health Organization

### Stakeholders
- Government Health Officials
- Public Health Policymakers
- Pandemic Response Teams

### Key Questions
1. Which countries experienced the greatest COVID-19 burden?
2. How did the pandemic evolve over time?
3. Which regions were most affected?
4. How are cases and deaths related?
5. What lessons can improve future preparedness?
""")

# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.header("Dashboard Controls")

regions = ["All"] + sorted(global_df["WHO_region"].dropna().unique().tolist())

selected_region = st.sidebar.selectbox(
    "WHO Region",
    regions
)

if selected_region == "All":
    filtered_df = global_df.copy()
else:
    filtered_df = global_df[global_df["WHO_region"] == selected_region]

# =====================================================
# KPI CARDS
# =====================================================

col1,col2,col3,col4 = st.columns(4)

with col1:
    st.metric(
        "Total Cases",
        f"{int(filtered_df['New_cases'].sum()):,}"
    )

with col2:
    st.metric(
        "Total Deaths",
        f"{int(filtered_df['New_deaths'].sum()):,}"
    )

with col3:
    st.metric(
        "Countries",
        filtered_df["Country"].nunique()
    )

with col4:
    cfr = (
        filtered_df["New_deaths"].sum() /
        max(filtered_df["New_cases"].sum(),1)
    ) * 100

    st.metric(
        "Case Fatality Rate",
        f"{cfr:.2f}%"
    )

# =====================================================
# COUNTRY SNAPSHOT
# =====================================================

latest_country = (
    filtered_df
    .sort_values("Date_reported")
    .groupby(["Country","ISO3","WHO_region"])
    .last()
    .reset_index()
)

# =====================================================
# MAP + PROFILE
# =====================================================

left,right = st.columns([2,1])

with left:

    fig_map = px.choropleth(
        latest_country,
        locations="ISO3",
        color="Cumulative_cases",
        hover_name="Country",
        color_continuous_scale="Blues",
        projection="natural earth"
    )

    if selected_region != "All":
        fig_map.update_geos(fitbounds="locations")

    selected_points = plotly_events(
        fig_map,
        click_event=True,
        hover_event=False,
        key="map"
    )

with right:

    selected_country = None

    if len(selected_points) > 0:
        point_index = selected_points[0]["pointNumber"]
        selected_country = latest_country.iloc[point_index]["Country"]

    if selected_country:

        profile = latest_country[
            latest_country["Country"] == selected_country
        ].iloc[0]

        st.subheader("Country Profile")

        st.write(f"**Country:** {profile['Country']}")
        st.write(f"**Region:** {profile['WHO_region']}")
        st.write(f"**Cases:** {int(profile['Cumulative_cases']):,}")
        st.write(f"**Deaths:** {int(profile['Cumulative_deaths']):,}")

    else:
        st.info("Click a country on the map")

# =====================================================
# PANDEMIC EVOLUTION
# =====================================================

st.header("Pandemic Evolution")

colA,colB = st.columns(2)

timeline = (
    filtered_df
    .groupby("Date_reported")[["New_cases","New_deaths"]]
    .sum()
    .reset_index()
)

with colA:

    fig_cases = px.area(
        timeline,
        x="Date_reported",
        y="New_cases",
        title="Cases Through Time"
    )

    st.plotly_chart(fig_cases, use_container_width=True)

with colB:

    fig_deaths = px.area(
        timeline,
        x="Date_reported",
        y="New_deaths",
        title="Deaths Through Time",
        color_discrete_sequence=["red"]
    )

    st.plotly_chart(fig_deaths, use_container_width=True)

# =====================================================
# HEATMAP
# =====================================================

st.header("Regional Intensity Heatmap")

heat = filtered_df.copy()
heat["Year"] = heat["Date_reported"].dt.year

heat_table = heat.pivot_table(
    values="New_cases",
    index="WHO_region",
    columns="Year",
    aggfunc="sum"
)

fig,ax = plt.subplots(figsize=(10,5))
sns.heatmap(
    heat_table,
    cmap="Blues",
    annot=True,
    fmt=".0f",
    ax=ax
)

st.pyplot(fig)

# =====================================================
# ADVANCED BUBBLE CHART
# =====================================================

st.header("Cases vs Deaths Analysis")

table_df["CFR"] = (
    table_df["Deaths - cumulative total"] /
    table_df["Cases - cumulative total"]
) * 100

bubble = px.scatter(
    table_df,
    x="Cases - cumulative total",
    y="Deaths - cumulative total",
    size="CFR",
    color="WHO Region",
    hover_name="Name",
    title="Cases vs Deaths vs Fatality Rate"
)

st.plotly_chart(bubble, use_container_width=True)

# =====================================================
# TOP COUNTRIES
# =====================================================

colX,colY = st.columns(2)

with colX:

    top_cases = table_df.nlargest(
        15,
        "Cases - cumulative total"
    )

    fig = px.bar(
        top_cases,
        x="Cases - cumulative total",
        y="Name",
        orientation="h",
        title="Top Countries by Cases"
    )

    st.plotly_chart(fig, use_container_width=True)

with colY:

    top_deaths = table_df.nlargest(
        15,
        "Deaths - cumulative total"
    )

    fig = px.bar(
        top_deaths,
        x="Deaths - cumulative total",
        y="Name",
        orientation="h",
        title="Top Countries by Deaths"
    )

    st.plotly_chart(fig, use_container_width=True)

# =====================================================
# DYNAMIC INSIGHTS
# =====================================================

st.header("Dynamic Insights")

if selected_region == "All":

    highest = table_df.loc[
        table_df["Cases - cumulative total"].idxmax()
    ]

    st.success(
        f"The country with the highest cumulative cases globally is {highest['Name']}."
    )

else:

    region_table = table_df[
        table_df["WHO Region"] == selected_region
    ]

    if len(region_table) > 0:

        highest = region_table.loc[
            region_table["Cases - cumulative total"].idxmax()
        ]

        st.success(
            f"In {selected_region}, the country with the highest cumulative cases is {highest['Name']}."
        )

# =====================================================
# RECOMMENDATIONS
# =====================================================

st.header("Recommendations")

st.markdown("""
- Strengthen disease surveillance systems.
- Improve international data sharing.
- Increase healthcare surge capacity.
- Maintain emergency preparedness plans.
- Invest in early warning systems.
""")

# =====================================================
# LIMITATIONS
# =====================================================

st.header("Limitations")

st.markdown("""
- Reporting quality varied across countries.
- Underreporting may have occurred.
- Testing capacity changed over time.
- Reporting delays may affect trends.
""")
