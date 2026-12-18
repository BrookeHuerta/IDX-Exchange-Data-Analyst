from pathlib import Path
import pandas as pd

"""
--------------------------------------------------------------------------------
1. Load engineered dataset
--------------------------------------------------------------------------------
"""
csv_dir = Path(__file__).resolve().parent / "csv"
input_file = csv_dir / "engineered_sold_residential.csv"

df = pd.read_csv(input_file, low_memory=False)

starting_rows = len(df)

"""
--------------------------------------------------------------------------------
2. Summarize numeric fields
--------------------------------------------------------------------------------
"""
numeric_columns = [
    "ClosePrice",
    "LivingArea",
    "DaysOnMarket",
]

for column in numeric_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

print("\nNumeric field summary:")
print(
    df[numeric_columns].describe(
        percentiles=[0.01, 0.25, 0.50, 0.75, 0.99]
    ).to_string()
)

"""
--------------------------------------------------------------------------------
2.5 Investigate extreme prices and ratios
--------------------------------------------------------------------------------
"""

investigation_columns = [
    "ClosePrice",
    "ListPrice",
    "OriginalListPrice",
    "LivingArea",
    "PricePerSqFt",
    "CloseToOriginalListRatio",
]

for column in investigation_columns:
    df[column] = pd.to_numeric(df[column], errors="coerce")

# Examine extreme percentiles
print("\nExtended numeric summary:")
print(
    df[investigation_columns].describe(
        percentiles=[
            0.001, 0.01, 0.25, 0.50,
            0.75, 0.99, 0.999, 0.9999
        ]
    ).round(2).to_string()
)

# Investigate unusually large close prices
print("\nExtreme close price counts:")

for threshold in [10_000_000, 25_000_000, 50_000_000,
                  100_000_000, 500_000_000]:

    count = (df["ClosePrice"] > threshold).sum()
    print(f"Above ${threshold:,}: {count:,}")

# Investigate unusually low original list prices
print("\nLow original list price counts:")

for threshold in [1, 100, 1_000, 10_000, 50_000]:

    count = (df["OriginalListPrice"] <= threshold).sum()
    print(f"At or below ${threshold:,}: {count:,}")

# Investigate extreme price ratios
print("\nExtreme price ratio counts:")

for threshold in [1.5, 2, 5, 10, 100, 1000]:

    count = (df["CloseToOriginalListRatio"] > threshold).sum()
    print(f"Ratio above {threshold}: {count:,}")

# Examine the most expensive transactions
print("\nTop 20 highest close prices:")
print(
    df.nlargest(20, "ClosePrice")[
        investigation_columns
    ].round(2).to_string(index=False)
)

# Examine the most extreme ratios
print("\nTop 20 highest price ratios:")
print(
    df.nlargest(20, "CloseToOriginalListRatio")[
        investigation_columns
    ].round(2).to_string(index=False)
)

# Check duplicate listing keys
print("\nDuplicate listing keys:")
print(df["ListingKey"].dropna().duplicated().sum())



"""
--------------------------------------------------------------------------------
3. Add business-rule and missing value flags
--------------------------------------------------------------------------------
"""
#Business-rule flags
df["invalid_close_price_flag"] = df["ClosePrice"] <= 0
df["invalid_living_area_flag"] = df["LivingArea"] <= 0 
df["negative_days_on_market_flag"] = df["DaysOnMarket"] < 0

#Missing-value flags
df["missing_close_price_flag"] = df["ClosePrice"].isna()
df["missing_living_area_flag"] = df["LivingArea"].isna()
df["missing_days_on_market_flag"] = df["DaysOnMarket"].isna()

flag_columns = [
    "invalid_close_price_flag",
    "invalid_living_area_flag",
    "negative_days_on_market_flag",
    "missing_close_price_flag",
    "missing_living_area_flag",
    "missing_days_on_market_flag",
]
print("\nInvaild and missing-value counts:")
print(df[flag_columns].sum())

"""
--------------------------------------------------------------------------------
4. Add IQR outlier flags
--------------------------------------------------------------------------------
"""
outlier_flag_columns = []
for column in numeric_columns:
    
    Q1 = df[column].quantile(0.25)
    Q3 = df[column].quantile(0.75)
    IQR = Q3 - Q1
    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR

    flag_column = f"{column}_iqr_outlier_flag"

    df[flag_column] = (df[column] < lower) | (df[column] > upper)
    outlier_flag_columns.append(flag_column)

    print(f"\n{column}:")
    print(f"  Lower boundary: {lower:,.2f}")
    print(f"  Upper boundary: {upper:,.2f}")
    print(f"  Outliers flagged: {df[flag_column].sum():,}")

"""
--------------------------------------------------------------------------------
5. Create separate filtered dataset
--------------------------------------------------------------------------------
"""
#Combine the flags from section 3 with the IQR flags
all_flag_columns = flag_columns + outlier_flag_columns

#Identify rows with at least one flag
exclude_row = df[all_flag_columns].any(axis=1)

#Put unflagged rows in a separate dataset
filtered_df = df.loc[~exclude_row].copy()

print("\nRows before filtering:", len(df))
print("Rows after filtering:", len(filtered_df))
print("Rows excluded:", exclude_row.sum())

"""
--------------------------------------------------------------------------------
6. Compare before and after filtering
--------------------------------------------------------------------------------
"""
rows_removed = len(df) - len(filtered_df)
percent_removed = (rows_removed / len(df)) * 100

print("\nDataset size comparison:")
print(f"Before filtering: {len(df):,}")
print(f"After filtering: {len(filtered_df):,}")
print(f"Rows excluded: {rows_removed:,}")
print(f"Percentage excluded: {percent_removed:.2f}%")

median_comparison = pd.DataFrame({
    "MedianBefore": df[numeric_columns].median(),
    "MedianAfter": filtered_df[numeric_columns].median(),
})

median_comparison["Change"] = (
    median_comparison["MedianAfter"]
    - median_comparison["MedianBefore"]
)

print("\nMedian comparison:")
print(median_comparison.round(2).to_string())

"""
--------------------------------------------------------------------------------
7. Save datasets + written comparison
--------------------------------------------------------------------------------
"""
df.to_csv(csv_dir / "sold_residential_flagged.csv", index=False)
filtered_df.to_csv(csv_dir / "sold_residential_filtered.csv", index=False)


"""
--------------------------------------------------------------------------------
8. Prepare Tableau analysis dataset
--------------------------------------------------------------------------------
"""

tableau_df = df.copy()

# Calculate additional IQR boundaries
for column in ["CloseToOriginalListRatio", "PricePerSqFt"]:

    Q1 = tableau_df[column].quantile(0.25)
    Q3 = tableau_df[column].quantile(0.75)
    IQR = Q3 - Q1

    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR

    flag_column = f"{column}_iqr_outlier_flag"

    tableau_df[flag_column] = (
        (tableau_df[column] < lower)
        | (tableau_df[column] > upper)
    )

    print(f"\n{column}:")
    print(f"  Lower boundary: {lower:,.4f}")
    print(f"  Upper boundary: {upper:,.4f}")
    print(f"  Outliers flagged: {tableau_df[flag_column].sum():,}")


# Identify suspicious closing prices for review
valid_list_price = tableau_df["ListPrice"].where(
    tableau_df["ListPrice"] > 0
)

close_to_list = tableau_df["ClosePrice"] / valid_list_price

tableau_df["suspicious_close_price_flag"] = (
    tableau_df["ClosePrice_iqr_outlier_flag"]
    & (close_to_list > 10)
    & (tableau_df["CloseToOriginalListRatio"] > 10)
)

# Flag repeated listing keys for investigation
tableau_df["duplicate_listing_key_flag"] = (
    tableau_df["ListingKey"].notna()
    & tableau_df["ListingKey"].duplicated(keep=False)
)

# Exclude invalid closing prices from price calculations
invalid_price = (
    tableau_df["invalid_close_price_flag"]
    | tableau_df["missing_close_price_flag"]
    | tableau_df["suspicious_close_price_flag"]
)

tableau_df.loc[invalid_price, "ClosePrice"] = pd.NA

# Exclude invalid and IQR-flagged ratios from ratio metrics
invalid_ratio = (
    tableau_df["CloseToOriginalListRatio_iqr_outlier_flag"]
    | invalid_price
)

tableau_df.loc[
    invalid_ratio,
    ["PriceRatio", "CloseToOriginalListRatio"]
] = pd.NA

# Exclude invalid and IQR-flagged price-per-square-foot values
invalid_ppsf = (
    tableau_df["PricePerSqFt_iqr_outlier_flag"]
    | tableau_df["invalid_living_area_flag"]
    | tableau_df["missing_living_area_flag"]
    | invalid_price
)

tableau_df.loc[invalid_ppsf, "PricePerSqFt"] = pd.NA

# Exclude negative days on market
tableau_df.loc[
    tableau_df["negative_days_on_market_flag"],
    "DaysOnMarket"
] = pd.NA


"""
--------------------------------------------------------------------------------
9. Validate Tableau dataset
--------------------------------------------------------------------------------
"""

print("\nTableau dataset validation:")

print("Total rows:", len(tableau_df))

print(
    "Suspicious close prices:",
    tableau_df["suspicious_close_price_flag"].sum()
)

print(
    "Rows with repeated listing keys:",
    tableau_df["duplicate_listing_key_flag"].sum()
)

print("\nUpdated numeric summary:")

tableau_columns = [
    "ClosePrice",
    "PricePerSqFt",
    "CloseToOriginalListRatio",
    "DaysOnMarket",
]

print(
    tableau_df[tableau_columns]
    .describe()
    .round(4)
    .to_string()
)

# Compare monthly price ratios
monthly_ratios = (
    tableau_df.groupby("YrMo")["CloseToOriginalListRatio"]
    .mean()
    .round(4)
)

print("\nMonthly average close-to-original-list ratios:")
print(monthly_ratios.to_string())

# Review remaining highest closing prices
print("\nTop 10 remaining close prices:")

print(
    tableau_df.nlargest(10, "ClosePrice")[
        ["ClosePrice", "ListPrice", "OriginalListPrice", "LivingArea"]
    ].to_string(index=False)
)

# Save separate Tableau analysis dataset
tableau_df.to_csv(
    csv_dir / "sold_residential_tableau.csv",
    index=False
)

print("\nTableau analysis dataset saved.")

"""
--------------------------------------------------------------------------------
10. Investigate duplicate transactions and remaining extreme values
--------------------------------------------------------------------------------
"""

# Identify all records with repeated listing keys
duplicates = df.loc[
    df["ListingKey"].notna()
    & df["ListingKey"].duplicated(keep=False)
].copy()

print("\nDuplicate transaction investigation:")

print("Rows with repeated keys:", len(duplicates))

print(
    "Unique repeated listing keys:",
    duplicates["ListingKey"].nunique()
)

print(
    "Completely identical duplicate rows:",
    duplicates.duplicated().sum()
)

# Check whether repeated keys have conflicting transaction details
duplicate_summary = (
    duplicates.groupby("ListingKey")
    .agg(
        RowCount=("ListingKey", "size"),
        UniqueClosePrices=(
            "ClosePrice",
            lambda x: x.nunique(dropna=False)
        ),
        UniqueCloseDates=(
            "CloseDate",
            lambda x: x.nunique(dropna=False)
        ),
        UniqueOffices=(
            "ListOfficeName",
            lambda x: x.nunique(dropna=False)
        )
    )
)

print("\nRepeated keys with different close prices:")
print((duplicate_summary["UniqueClosePrices"] > 1).sum())

print("\nRepeated keys with different close dates:")
print((duplicate_summary["UniqueCloseDates"] > 1).sum())

print("\nRepeated keys with different offices:")
print((duplicate_summary["UniqueOffices"] > 1).sum())

# Examine unusually low closing prices
print("\nLowest 20 remaining close prices:")

print(
    tableau_df.nsmallest(20, "ClosePrice")[
        [
            "ClosePrice",
            "ListPrice",
            "OriginalListPrice",
            "LivingArea"
        ]
    ].to_string(index=False)
)

# Examine unusually long market durations
print("\nHighest 10 days on market:")

print(
    tableau_df.nlargest(10, "DaysOnMarket")[
        [
            "DaysOnMarket",
            "ListingContractDate",
            "PurchaseContractDate",
            "CloseDate"
        ]
    ].to_string(index=False)
)

"""
--------------------------------------------------------------------------------
11. Additional Tableau data quality corrections
--------------------------------------------------------------------------------
"""

# Remove completely identical duplicate records
# Identify duplicates using the original unmodified data
exact_duplicates = df.duplicated(keep="first")

print("\nExact duplicate rows removed:")
print(exact_duplicates.sum())

tableau_df = tableau_df.loc[~exact_duplicates].copy()


# Identify suspiciously low closing prices
valid_list_price = tableau_df["ListPrice"].where(
    tableau_df["ListPrice"] > 0
)

valid_original_price = tableau_df["OriginalListPrice"].where(
    tableau_df["OriginalListPrice"] > 0
)

tableau_df["suspicious_low_close_price_flag"] = (
    (tableau_df["ClosePrice"] > 0)
    & (tableau_df["ClosePrice"] < 0.10 * valid_list_price)
    & (tableau_df["ClosePrice"] < 0.10 * valid_original_price)
)

print("\nSuspiciously low closing prices:")
print(tableau_df["suspicious_low_close_price_flag"].sum())

# Exclude suspicious prices from financial metrics
low_price_flag = tableau_df["suspicious_low_close_price_flag"]

tableau_df.loc[
    low_price_flag,
    [
        "ClosePrice",
        "PriceRatio",
        "CloseToOriginalListRatio",
        "PricePerSqFt"
    ]
] = pd.NA


# Calculate elapsed calendar days from listing to closing
listing_date = pd.to_datetime(
    tableau_df["ListingContractDate"],
    errors="coerce"
)

closing_date = pd.to_datetime(
    tableau_df["CloseDate"],
    errors="coerce"
)

elapsed_days = (closing_date - listing_date).dt.days

# Flag unusually long market durations that also
# substantially exceed the recorded transaction timeline
tableau_df["inconsistent_days_on_market_flag"] = (
    tableau_df["DaysOnMarket_iqr_outlier_flag"]
    & (elapsed_days >= 0)
    & (tableau_df["DaysOnMarket"] > elapsed_days + 30)
)

print("\nInconsistent days on market:")
print(tableau_df["inconsistent_days_on_market_flag"].sum())

tableau_df.loc[
    tableau_df["inconsistent_days_on_market_flag"],
    "DaysOnMarket"
] = pd.NA


"""
--------------------------------------------------------------------------------
12. Final Tableau dataset validation and export
--------------------------------------------------------------------------------
"""

print("\nFinal Tableau dataset validation:")

print(f"Original rows: {len(df):,}")
print(f"Final rows: {len(tableau_df):,}")
print(f"Rows removed: {len(df) - len(tableau_df):,}")

print("\nFinal numeric summary:")

print(
    tableau_df[
        [
            "ClosePrice",
            "PricePerSqFt",
            "CloseToOriginalListRatio",
            "DaysOnMarket"
        ]
    ].describe().round(4).to_string()
)

print("\nRemaining repeated listing key occurrences:")

print(
    tableau_df["ListingKey"]
    .dropna()
    .duplicated()
    .sum()
)

print("\nFinal missing metric counts:")

print(
    tableau_df[
        [
            "ClosePrice",
            "PricePerSqFt",
            "CloseToOriginalListRatio",
            "DaysOnMarket"
        ]
    ].isna().sum()
)

# Save updated Tableau dataset
tableau_df.to_csv(
    csv_dir / "sold_residential_tableau.csv",
    index=False
)

print("\nUpdated Tableau dataset saved.")

"""
--------------------------------------------------------------------------------
13. Investigate remaining repeated listing keys
--------------------------------------------------------------------------------
"""

remaining_duplicates = tableau_df[
    tableau_df["ListingKey"].notna()
    & tableau_df["ListingKey"].duplicated(keep=False)
].copy()

remaining_duplicates["CloseDate"] = pd.to_datetime(
    remaining_duplicates["CloseDate"],
    errors="coerce"
)

remaining_duplicates = remaining_duplicates.sort_values(
    ["ListingKey", "CloseDate"]
)

duplicate_analysis = (
    remaining_duplicates.groupby("ListingKey")
    .agg(
        RecordCount=("ListingKey", "size"),
        UniquePrices=("ClosePrice", lambda x: x.nunique(dropna=False)),
        EarliestClose=("CloseDate", "min"),
        LatestClose=("CloseDate", "max")
    )
)

duplicate_analysis["DaysBetweenClosings"] = (
    duplicate_analysis["LatestClose"]
    - duplicate_analysis["EarliestClose"]
).dt.days

print("\nRemaining duplicate key analysis:")

print("Repeated listing keys:", len(duplicate_analysis))

print("\nDays between closing dates:")
print(duplicate_analysis["DaysBetweenClosings"].describe())

print("\nRepeated keys with identical closing dates:")
print((duplicate_analysis["DaysBetweenClosings"] == 0).sum())

print("\nRepeated keys within 30 days:")
print(duplicate_analysis["DaysBetweenClosings"].between(1, 30).sum())

print("\nRepeated keys over 30 days apart:")
print((duplicate_analysis["DaysBetweenClosings"] > 30).sum())

print("\nSample repeated transactions:")

print(
    remaining_duplicates[
        [
            "ListingKey",
            "CloseDate",
            "ClosePrice",
            "OriginalListPrice",
            "LivingArea",
            "DaysOnMarket"
        ]
    ].head(20).to_string(index=False)
)