
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="COVID-19 Global Dashboard",
    page_icon="🌍",
    layout="wide"
)

st.title("COVID-19 Global Dashboard")
st.write(
    "Explore and compare historical COVID-19 cases and deaths "
    "across countries using Johns Hopkins CSSE data."
)

st.info(
    "This dataset covers January 22, 2020 to March 9, 2023. "
    "It is historical data, not a live COVID-19 tracker."
)

# Load data
@st.cache_data
def load_data():
    base_url = (
        "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/"
        "master/csse_covid_19_data/csse_covid_19_time_series/"
    )

    confirmed = pd.read_csv(
        base_url + "time_series_covid19_confirmed_global.csv"
    )

    deaths = pd.read_csv(
        base_url + "time_series_covid19_deaths_global.csv"
    )

    date_cols = confirmed.columns[4:]

    # Combine provinces into country totals
    confirmed = (
        confirmed.groupby("Country/Region")[date_cols]
        .sum()
        .reset_index()
    )

    deaths = (
        deaths.groupby("Country/Region")[date_cols]
        .sum()
        .reset_index()
    )

    # Convert to long format
    confirmed = confirmed.melt(
        id_vars="Country/Region",
        var_name="Date",
        value_name="Cumulative Cases"
    )

    deaths = deaths.melt(
        id_vars="Country/Region",
        var_name="Date",
        value_name="Cumulative Deaths"
    )

    df = confirmed.merge(
        deaths,
        on=["Country/Region", "Date"]
    )

    df["Date"] = pd.to_datetime(
        df["Date"],
        format="%m/%d/%y"
    )

    df = df.sort_values(
        ["Country/Region", "Date"]
    ).reset_index(drop=True)

    # Calculate daily counts
    for metric in ["Cases", "Deaths"]:
        df[f"Daily {metric}"] = (
            df.groupby("Country/Region")[f"Cumulative {metric}"]
            .diff()
            .fillna(df[f"Cumulative {metric}"])
        )

    # Improve country names for display
    df["Country"] = df["Country/Region"].replace({
        "US": "United States",
        "Taiwan*": "Taiwan"
    })

    return df


try:
    covid_df = load_data()
except Exception as e:
    st.error("Unable to load the Johns Hopkins CSSE dataset.")
    st.exception(e)
    st.stop()

# Sidebar controls
st.sidebar.header("Dashboard Controls")

countries = sorted(covid_df["Country"].unique())

default_countries = [
    country for country in ["United States", "Taiwan", "Japan"]
    if country in countries
]

selected_countries = st.sidebar.multiselect(
    "Select Countries",
    options=countries,
    default=default_countries
)

metric = st.sidebar.radio(
    "Select Metric",
    ["Cases", "Deaths"]
)

count_type = st.sidebar.radio(
    "Display",
    ["Daily", "Cumulative"]
)

min_date = covid_df["Date"].min().date()
max_date = covid_df["Date"].max().date()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if not selected_countries:
    st.warning("Please select at least one country.")
    st.stop()

if len(date_range) != 2:
    st.info("Please select both a start date and an end date.")
    st.stop()

start_date, end_date = date_range

# Filter selected countries and dates
filtered_df = covid_df[
    covid_df["Country"].isin(selected_countries)
    & covid_df["Date"].between(
        pd.Timestamp(start_date),
        pd.Timestamp(end_date)
    )
].copy()

selected_column = f"{count_type} {metric}"

# Summary information
st.subheader("Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Countries Selected", len(selected_countries))
col2.metric("Start Date", str(start_date))
col3.metric("End Date", str(end_date))

# Interactive line chart
st.subheader(f"{count_type} COVID-19 {metric} by Country")

fig = px.line(
    filtered_df,
    x="Date",
    y=selected_column,
    color="Country",
    labels={
        selected_column: f"{count_type} {metric}",
        "Date": "Date"
    }
)

fig.update_layout(
    height=550,
    hovermode="x unified",
    legend_title="Country"
)

st.plotly_chart(fig, use_container_width=True)

# Download selected data
st.subheader("Download Data")

st.download_button(
    label="Download Filtered CSV",
    data=filtered_df.to_csv(index=False),
    file_name="covid_filtered_data.csv",
    mime="text/csv"
)

# Data notes
with st.expander("Data Source and Limitations"):
    st.write(
        "Data source: Johns Hopkins University Center for "
        "Systems Science and Engineering (JHU CSSE)."
    )
    st.write(
        "Province-level records are summed to calculate "
        "country-level totals."
    )
    st.write(
        "Daily counts are calculated as differences between "
        "consecutive cumulative totals."
    )
    st.write(
        "Negative daily values may appear when historical "
        "records are corrected. These values are retained "
        "rather than replaced with zero."
    )
    st.write(
        "The source dataset stopped updating on March 9, 2023."
    )
