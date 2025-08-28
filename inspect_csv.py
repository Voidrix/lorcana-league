import pandas as pd

# Load the cleaned CSV
df = pd.read_csv("all_players_cleaned.csv")

print(f"Shape of cleaned data: {df.shape}\n")

# Print all entries
print("Player entries:")
for i, val in enumerate(df["Player"]):
    print(f"{i:2}: {repr(val)}")

# Check for problems
blank_rows = df[df["Player"].isna() | (df["Player"].str.strip() == "")]
if not blank_rows.empty:
    print("\n⚠️ Found unexpected blank or NaN rows:")
    print(blank_rows)
else:
    print("\n✅ All rows look valid.")
