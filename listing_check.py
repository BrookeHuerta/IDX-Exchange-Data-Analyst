from pathlib import Path
import pandas as pd

csv_dir = Path(__file__).resolve().parent / "csv"

for month in ["202512", "202601", "202602"]:

    file = csv_dir / f"CRMLSListing{month}.csv"

    df = pd.read_csv(file, low_memory=False)

    residential = df[df["PropertyType"] == "Residential"]

    print(f"\nMonth: {month}")
    print("Total rows:", len(df))
    print("Residential rows:", len(residential))
    print("Unique listing keys:", residential["ListingKey"].nunique())

    dates = pd.to_datetime(
        residential["ListingContractDate"],
        errors="coerce"
    )

    print("Missing dates:", dates.isna().sum())
    print("Earliest date:", dates.min())
    print("Latest date:", dates.max())

    print("\nListing date distribution:")
    print(dates.dt.to_period("M").value_counts().sort_index())

    """
--------------------------------------------------------------------------------
Check daily January listing distribution
--------------------------------------------------------------------------------
"""

january = pd.read_csv(
    csv_dir / "CRMLSListing202601.csv",
    low_memory=False
)

january = january[
    january["PropertyType"] == "Residential"
].copy()

january["ListingContractDate"] = pd.to_datetime(
    january["ListingContractDate"],
    errors="coerce"
)

print("\nJanuary 2026 daily listing counts:")

daily_counts = (
    january["ListingContractDate"]
    .dt.day
    .value_counts()
    .sort_index()
    .reindex(range(1, 32), fill_value=0)
)

print(daily_counts.to_string())

print("\nJanuary 2026 county distribution:")

print(
    january["CountyOrParish"]
    .value_counts(dropna=False)
    .head(20)
    .to_string()
)

"""
--------------------------------------------------------------------------------
Cross-check January listings against sold data
--------------------------------------------------------------------------------
"""

sold = pd.read_csv(
    csv_dir / "engineered_sold_residential.csv",
    low_memory=False,
    dtype={"ListingKey": "string"}
)

sold["ListingContractDate"] = pd.to_datetime(
    sold["ListingContractDate"],
    errors="coerce"
)

print("\nSold dataset cross-check:")

for month in ["2025-12", "2026-01", "2026-02"]:

    monthly_sold = sold[
        sold["ListingContractDate"].dt.strftime("%Y-%m") == month
    ]

    print(f"\n{month}")
    print("Properties listed and subsequently sold:",
          monthly_sold["ListingKey"].nunique())