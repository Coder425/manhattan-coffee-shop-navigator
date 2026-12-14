# Run with: streamlit run final_project_app.py
import streamlit as st #needed to build the website
import pandas as pd #allows the program to work with the dataset
import matplotlib.pyplot as plt #needed to make the charts
import pydeck as pdk #enables the interactivity for maps
import os

st.set_page_config(
    page_title = "Manhattan Coffee Shop Navigator",
    layout = "wide"
)

st.title("Manhattan Coffee Shop Navigator")
st.write("Explore Manhattan's coffee shops through health inspection grades, violation records, and interactive maps.")
st.caption("Data Source: NYC Department of Health and Mental Hygiene")

file_path = os.path.join(os.path.dirname(__file__), "manhattan_coffee_shop_violations.csv") #locates the dataset 

try:
    df = pd.read_csv(file_path)
except FileNotFoundError:
    st.error("The dataset could not be found.")
    st.stop()

if df.empty: #[INPUT_CHECK]
    st.error("No data in file")
    st.stop()

df["inspection_date"] = pd.to_datetime(df["inspection_date"], errors = "coerce") #converts inspection dates so users an filter by date
df["dba"] = df["dba"].str.strip().str.title() #[STR_CLEAN]#makes coffee shops names easier to read
df = df.drop_duplicates() #remove identical records without removing the ones with seperate violations

def filter_by_date(data, start_date = "2025-01-01"):
    return data[data["inspection_date"] >= pd.to_datetime(start_date)]

col1, col2 = st.columns(2)

col1.metric("Total Violation Records", len(df))
col2.metric("Total Coffee Shops", df["camis"].nunique())

st.divider()
st.header("🔍Search Coffee Shop Violations")
st.write("Filter coffee shop violations by ZIP code, critical status, and inspection date.")

zipcodes = sorted(df["zipcode"].dropna().astype(int).unique())
selected_zip = st.selectbox("Select a ZIP code", zipcodes)
critical_options = sorted(df["critical_flag"].dropna().unique())

selected_critical = st.selectbox("Select critical status", critical_options)

selected_date = st.date_input("Inspections on or after", value = pd.to_datetime("2025-01-01").date())

#filters the dataset based on user selection
filtered_df = df[df["zipcode"] == selected_zip] 
filtered_df = filtered_df[filtered_df["critical_flag"] == selected_critical] 
filtered_df = filter_by_date(filtered_df, selected_date)

#display matching violations
if filtered_df.empty:
    st.write("No violations match your selections.")
else:
    st.write("Number of matching violations:", len(filtered_df))

    display_df = filtered_df[["dba", "street", "violation_description", "inspection_date"]]
    display_df = display_df.rename(columns = {
        "dba": "Coffee Shop",
        "street": "Street",
        "violation_description": "Violation Description",
        "inspection_date": "Inspection Date"
    })
    st.dataframe(display_df, hide_index = True)

st.subheader("Most Common Violations")
#counts the five most common violations based on user selections
violation_counts = filtered_df["violation_description"].value_counts().head(5)

if violation_counts.empty:
    st.write("No violations available to display")
else:
    fig, ax = plt.subplots(figsize = (10,5))

    short_labels = []
    for description in violation_counts.index:
        short_labels.append(description[:45] + "...")
    violation_counts.index = short_labels
    violation_counts.plot(kind = "barh", color = "peru", ax = ax)
    ax.set_title("Top 5 Most Common Violations")
    ax.set_xlabel("Number of Violations")
    ax.set_ylabel("Violation Description")
    ax.invert_yaxis()

    plt.tight_layout()
    st.pyplot(fig, width = 900)

st.divider()
st.header("🗺️Explore Coffee Shops by Inspection Grade")
st.write("Locate coffee shops based on their health inspection grades.")

grades = ["A", "B", "C"]

selected_grade = st.selectbox("Select an inspection grade", grades)

map_date = st.date_input("Select a starting date for the map", value = pd.to_datetime("2025-01-01").date())

latest_grades = df[df["grade"].isin(grades)]
latest_grades = latest_grades.sort_values("inspection_date", ascending = False)
latest_grades = latest_grades.drop_duplicates(subset = ["camis"])

map_df = latest_grades.copy()

map_df = map_df[map_df["grade"] == selected_grade]
map_df = filter_by_date(map_df, map_date)
map_df = map_df.dropna(subset = ["latitude", "longitude"])
map_df = map_df[map_df["latitude"] != 0]
map_df = map_df[map_df["longitude"] != 0]

st.write("Number of matching coffee shops on the map:", len(map_df))

if map_df.empty:
    st.write("No coffee shops match your selections.")
else:
    map_df["display_date"] = map_df["inspection_date"].dt.strftime("%Y-%m-%d")

    layer = pdk.Layer(
        "ScatterplotLayer",
        data = map_df,
        get_position = ["longitude", "latitude"],
        get_color = [205, 133, 63],
        get_radius = 60,
        pickable = True
    )

    view = pdk.ViewState(
        latitude = 40.7831,
        longitude = -73.9712,
        zoom = 11
    )

    tooltip = {
        "text": "{dba}\nGrade: {grade}\nInspection date: {display_date}"
    }

    st.pydeck_chart(pdk.Deck(
        layers = [layer],
        initial_view_state = view,
        tooltip = tooltip
    ))

st.divider()
st.header("📊Compare Coffee Shop Inspection Grades")

st.write("Compare the number of coffee shops across different inspection grades.")

selected_grades = st.multiselect(
    "Select grades to compare",
    grades,
    default = grades
)

grade_df = latest_grades.copy()

grade_df = grade_df[grade_df["grade"].isin(selected_grades)]

grade_counts = grade_df["grade"].value_counts().sort_index()

if grade_counts.empty:
    st.write("No coffee shops match your selected grades.")
else:
    fig, ax = plt.subplots(figsize = (8, 4))
#[DICT_DRIVEN]
    grade_colors = {
        "A": "seagreen",
        "B": "goldenrod",
        "C": "firebrick"
    }
    bar_colors = [grade_colors[grade] for grade in grade_counts.index] #[LIST_COMP]

    grade_counts.plot(kind = "bar", color = bar_colors, ax = ax)

    ax.set_title("Coffee Shops by Inspection Grade")
    ax.set_xlabel("Inspection Grade")
    ax.set_ylabel("Number of Coffee Shops")
    ax.tick_params(axis = "x", rotation = 0)
    ax.bar_label(ax.containers[0])

    plt.tight_layout()
    st.pyplot(fig, width = 700)

