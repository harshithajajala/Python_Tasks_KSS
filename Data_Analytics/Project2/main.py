"""
PROJECT TITLE: Railway Gauges Data Analytics

DATASET:
railway_gauges.csv

LIBRARIES USED:
1. Pandas - Data loading, cleaning and feature engineering.
2. NumPy - Numerical calculations and array operations.
3. Matplotlib - Data visualization.
4. OS - Folder creation and file path handling.

SCENARIOS:
1. Basic Data Loading and Cleaning.
2. Simple Visualization - Line Graph.
3. Filtering and Grouped Bar Chart.
4. Feature Engineering and Pie Chart.
5. Advanced Analysis and Multiple Graphs.
"""

# Import required libraries
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

# Get the current project folder path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Create Graphs folder inside the project folder
GRAPH_DIR = os.path.join(BASE_DIR, "Graphs")
os.makedirs(GRAPH_DIR, exist_ok=True)


# ==========================================================
# SCENARIO 1: BASIC DATA LOADING AND CLEANING
# ==========================================================

"""
Task 1: Load the dataset into a Pandas DataFrame.
Task 2: Display the first 5 rows and column names.
Task 3: Check for missing values and replace them with 0.
Task 4: Convert all relevant gauge columns
        (Broad, Metre, Narrow, Total) to numeric types.
"""

# Task 1: Read the CSV dataset
df = pd.read_csv(os.path.join(BASE_DIR, "railway_gauges.csv"))

# Remove extra spaces from column names
df.columns = df.columns.str.strip()

# Task 2: Display the first five rows and column names
print("\nFIRST FIVE RECORDS:")
print(df.head())

print("\nCOLUMN NAMES:")
print(df.columns.tolist())

# Check whether all required columns are available
required_columns = [
    "Year",
    "Broad Gauge",
    "Metre Gauge",
    "Narrow Gauge",
    "Total"
]

for col in required_columns:
    if col not in df.columns:
        raise ValueError(f"Missing required column: {col}")

# Select only the required columns
df = df[required_columns].copy()

# Task 3: Check missing values
print("\nMISSING VALUES BEFORE CLEANING:")
print(df.isnull().sum())

# Replace missing values with 0 as specified in the report
df = df.fillna(0)

# Task 4: Convert gauge columns into numeric data types
gauge_columns = [
    "Broad Gauge",
    "Metre Gauge",
    "Narrow Gauge",
    "Total"
]

for col in gauge_columns:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# Replace invalid numeric values with 0
df[gauge_columns] = df[gauge_columns].fillna(0)

# Keep Year as a string because values are like 1964-65
df["Year"] = df["Year"].astype(str)

# Display cleaned dataset information
print("\nCLEANED DATASET:")
print(df.head())

print("\nDATASET INFORMATION:")
df.info()

print("\nSTATISTICAL SUMMARY:")
print(df[gauge_columns].describe())

print("\nSCENARIO 1 COMPLETED SUCCESSFULLY!")


# ==========================================================
# SCENARIO 2: SIMPLE VISUALIZATION - LINE GRAPH
# ==========================================================

"""
Task 1: Extract the Year and Total columns.
Task 2: Plot a line graph showing Total tracks over the Years.
Task 3: Add a descriptive title and X/Y axis labels.
Task 4: Identify whether the overall trend is increasing
        or decreasing and note the finding.
"""

# Task 1: Extract Year and Total columns
data = df[["Year", "Total"]].copy()

print("\nYEAR AND TOTAL TRACKS:")
print(data)

# Task 2: Create a line graph
plt.figure(figsize=(12, 6))

plt.plot(
    data["Year"],
    data["Total"],
    marker="o",
    label="Total Tracks"
)

# Task 3: Add title and axis labels
plt.title("Growth of Total Railway Network Over Time")
plt.xlabel("Year")
plt.ylabel("Total Railway Tracks")

plt.xticks(rotation=70)
plt.legend()
plt.grid(True)

# Save the graph
plt.tight_layout()
plt.savefig(os.path.join(GRAPH_DIR, "total_tracks_line.png"))
plt.show()
plt.close()

# Task 4: Identify the overall trend
if len(data) >= 2:
    first_value = data["Total"].iloc[0]
    last_value = data["Total"].iloc[-1]

    if last_value > first_value:
        print("\nOVERALL TREND: Increasing")
    elif last_value < first_value:
        print("\nOVERALL TREND: Decreasing")
    else:
        print("\nOVERALL TREND: No overall change")

    print("Initial Total:", first_value)
    print("Final Total:", last_value)

print("\nSCENARIO 2 COMPLETED SUCCESSFULLY!")


# ==========================================================
# SCENARIO 3: FILTERING + GROUPED BAR CHART
# ==========================================================

"""
Task 1: Filter the dataset to include only years after 2000.
Task 2: Select Broad Gauge, Metre Gauge and Narrow Gauge
        columns for the filtered data.
Task 3: Plot a grouped bar chart comparing the three gauges.
Task 4: Add a legend and proper labels for the axes.
Task 5: Identify which gauge dominates in recent years
        (post-2000).
"""

# Create a numeric year column for filtering
# Example: 2001-02 becomes 2001
df["Year_Start"] = (
    df["Year"].str.split("-").str[0].astype(int)
)

# Task 1: Filter records after the year 2000
filtered_df = df[df["Year_Start"] > 2000].copy()

print("\nRAILWAY DATA AFTER YEAR 2000:")
print(filtered_df[["Year"] + gauge_columns])

# Task 2: Select the three gauge columns
selected_gauges = filtered_df[
    ["Year"] + gauge_columns[:3]
].set_index("Year")

# Task 3: Create grouped bar chart
ax = selected_gauges.plot(
    kind="bar",
    figsize=(12, 6),
    width=0.8
)

# Task 4: Add title, labels and legend
ax.set_title("Comparison of Railway Gauges After 2000")
ax.set_xlabel("Year")
ax.set_ylabel("Track Length")
ax.legend(title="Gauge Types")

plt.xticks(rotation=70)
plt.grid(axis="y", linestyle="--", alpha=0.5)

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_DIR, "gauge_comparison_bar.png"))
plt.show()
plt.close()

# Task 5: Identify the gauge that dominates after 2000
if not filtered_df.empty:

    gauge_totals_after_2000 = (
        filtered_df[gauge_columns[:3]].sum()
    )

    dominant_gauge = gauge_totals_after_2000.idxmax()

    print("\nDOMINANT GAUGE AFTER 2000:")
    print(gauge_totals_after_2000)

    print("\nDominant Gauge:", dominant_gauge)
    print(
        "Total Track Length:",
        gauge_totals_after_2000.max()
    )

else:
    print("\nNo records found after the year 2000.")

print("\nSCENARIO 3 COMPLETED SUCCESSFULLY!")


# ==========================================================
# SCENARIO 4: FEATURE ENGINEERING + PIE CHART
# ==========================================================

"""
Task 1: Calculate the total sum of each gauge
        (Broad, Metre and Narrow) across all available years.
Task 2: Create a Pandas Series or single-column DataFrame
        holding these three total values.
Task 3: Plot a pie chart using this new structure.
Task 4: Add percentage labels using autopct.
Task 5: Interpret which gauge contributes the most
        to the entire history of the railway network.
"""

# Task 1: Calculate the sum of each gauge across all years
gauge_totals = df[
    ["Broad Gauge", "Metre Gauge", "Narrow Gauge"]
].sum()

# Task 2: Create a Pandas Series
gauge_summary = pd.Series(
    gauge_totals,
    name="Total Track Length"
)

print("\nTOTAL CONTRIBUTION OF EACH GAUGE:")
print(gauge_summary)

# Task 3: Create a pie chart
plt.figure(figsize=(8, 8))

plt.pie(
    gauge_summary,
    labels=gauge_summary.index,
    autopct="%1.1f%%",
    startangle=90,
    explode=(0.05, 0, 0)
)

# Task 4: Percentage labels are displayed using autopct
plt.title("Percentage Contribution of Railway Gauges")
plt.axis("equal")

plt.tight_layout()
plt.savefig(os.path.join(GRAPH_DIR, "gauge_contribution_pie.png"))
plt.show()
plt.close()

# Task 5: Identify the gauge with the highest contribution
dominant_historical_gauge = gauge_summary.idxmax()

print("\nHISTORICAL DOMINANT GAUGE:")
print("Gauge:", dominant_historical_gauge)
print("Total:", gauge_summary.max())

print("\nSCENARIO 4 COMPLETED SUCCESSFULLY!")


# ==========================================================
# SCENARIO 5: ADVANCED ANALYSIS + MULTIPLE GRAPHS
# ==========================================================

"""
Task 1: Create percentage composition columns relative to
        Total tracks for Broad, Metre and Narrow Gauge.
Task 2: Use NumPy np.diff() to calculate yearly growth
        (change) of the Total tracks column.
Task 3:
        a) Plot one line graph showing all three percentage
           composition columns over the years.
        b) Plot a stacked bar chart showing raw gauge values.
Task 4:
        a) Identify the year(s) with the highest yearly growth.
        b) Identify a period showing significant decline
           in any particular gauge.
Task 5: Give a final conclusion based on the percentage
        composition line graph:
        Is the railway system shifting towards a single
        dominant gauge?
"""

# Task 1: Create percentage composition columns
analysis_df = df.copy()

for col in ["Broad Gauge", "Metre Gauge", "Narrow Gauge"]:

    percentage_col = "% " + col

    analysis_df[percentage_col] = np.where(
        analysis_df["Total"] != 0,
        (analysis_df[col] / analysis_df["Total"]) * 100,
        0
    )

print("\nPERCENTAGE COMPOSITION:")
print(
    analysis_df[
        [
            "Year",
            "% Broad Gauge",
            "% Metre Gauge",
            "% Narrow Gauge"
        ]
    ]
)

# Prepare NumPy arrays
years = analysis_df["Year"].to_numpy()

broad = analysis_df["Broad Gauge"].to_numpy()
metre = analysis_df["Metre Gauge"].to_numpy()
narrow = analysis_df["Narrow Gauge"].to_numpy()
total = analysis_df["Total"].to_numpy()

broad_percent = analysis_df["% Broad Gauge"].to_numpy()
metre_percent = analysis_df["% Metre Gauge"].to_numpy()
narrow_percent = analysis_df["% Narrow Gauge"].to_numpy()


# Task 2: Calculate yearly growth using NumPy np.diff()
yearly_growth = np.diff(total)

# The growth value belongs to the second year onward
growth_years = years[1:]

growth_df = pd.DataFrame({
    "Year": growth_years,
    "Yearly Growth": yearly_growth
})

print("\nYEARLY GROWTH IN TOTAL TRACKS:")
print(growth_df)

# Identify the year with the highest yearly growth
if len(yearly_growth) > 0:

    highest_growth = np.max(yearly_growth)

    highest_growth_years = growth_df[
        growth_df["Yearly Growth"] == highest_growth
    ]

    print("\nHIGHEST YEARLY GROWTH:")
    print(highest_growth_years)


# Task 3(a): Plot percentage composition line graph
plt.figure(figsize=(12, 6))

plt.plot(
    years,
    broad_percent,
    marker="o",
    label="Broad Gauge"
)

plt.plot(
    years,
    metre_percent,
    marker="o",
    label="Metre Gauge"
)

plt.plot(
    years,
    narrow_percent,
    marker="o",
    label="Narrow Gauge"
)

plt.title("Percentage Composition of Railway Gauges Over Time")
plt.xlabel("Year")
plt.ylabel("Percentage Composition (%)")
plt.xticks(rotation=70)
plt.legend()
plt.grid(True)

plt.tight_layout()
plt.savefig(
    os.path.join(GRAPH_DIR, "gauge_percentage_line.png")
)
plt.show()
plt.close()


# Task 3(b): Create stacked bar chart using raw gauge values
plt.figure(figsize=(12, 6))

plt.bar(years, broad, label="Broad Gauge")

plt.bar(
    years,
    metre,
    bottom=broad,
    label="Metre Gauge"
)

plt.bar(
    years,
    narrow,
    bottom=broad + metre,
    label="Narrow Gauge"
)

plt.title("Stacked Bar Chart of Railway Gauge Composition")
plt.xlabel("Year")
plt.ylabel("Track Length")
plt.xticks(rotation=70)
plt.legend()
plt.grid(axis="y", linestyle="--", alpha=0.5)

plt.tight_layout()
plt.savefig(
    os.path.join(GRAPH_DIR, "gauge_stacked_bar.png")
)
plt.show()
plt.close()


# Task 4(b): Identify significant declines in gauge values
print("\nGAUGE DECLINE ANALYSIS:")

for col in ["Broad Gauge", "Metre Gauge", "Narrow Gauge"]:

    gauge_change = np.diff(analysis_df[col].to_numpy())

    if len(gauge_change) > 0:

        decline_index = np.argmin(gauge_change)

        if gauge_change[decline_index] < 0:

            print(
                col,
                "largest yearly decline:",
                abs(gauge_change[decline_index]),
                "during",
                years[decline_index],
                "to",
                years[decline_index + 1]
            )

        else:
            print(col, "has no yearly decline.")


# Task 5: Final conclusion from percentage composition
print("\nFINAL CONCLUSION:")

if (
    broad_percent[-1] > broad_percent[0]
    and metre_percent[-1] < metre_percent[0]
    and narrow_percent[-1] < narrow_percent[0]
):
    print(
        "The railway system is shifting towards "
        "a single dominant gauge, Broad Gauge."
    )
else:
    print(
        "The percentage composition does not show "
        "a clear shift towards a single dominant gauge."
    )

print("\nSCENARIO 5 COMPLETED SUCCESSFULLY!")


# ==========================================================
# PROJECT COMPLETION
# ==========================================================

print("\nALL FIVE SCENARIOS COMPLETED SUCCESSFULLY!")
print("\nGENERATED GRAPH FILES:")

for file in sorted(os.listdir(GRAPH_DIR)):
    if file.endswith(".png"):
        print(file)

print("\nALL FIVE SCENARIOS COMPLETED SUCCESSFULLY!")

print("\nIGN GAME REVIEWS DATA ANALYTICS FINISHED!")