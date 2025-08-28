import pandas as pd

# Load CSV
df = pd.read_csv("all_players.csv")

print(f"Original shape: {df.shape}")

# Drop rows where the 'Player' column is empty or NaN
df_cleaned = df.dropna(subset=["Player"])
df_cleaned = df_cleaned[df_cleaned["Player"].str.strip() != ""]

print(f"After cleaning: {df_cleaned.shape}")

# Print cleaned list
print("\nCleaned player names:")
for i, val in enumerate(df_cleaned["Player"]):
    print(f"{i:2}: {val}")

# Save cleaned version (optional)
df_cleaned.to_csv("all_players_cleaned.csv", index=False)
print("\nSaved cleaned file as 'all_players_cleaned.csv'")
