import streamlit as st
import pandas as pd
import os

# ---------- CONFIG ----------
DATA_FILE = "match_results.csv"
players_file = "players.csv"

import datetime

# TEMP: Hardcoded list for seeding debug
HARDCODED_PLAYERS = [
    "Amber Parslow",
    "Andy Maidment",
    "Carlo Wotton",
    "David Barter",
    "Esme Parslow",
    "Fia (Sophie) White",
    "Jacob Keen",
    "Juliet Dowrick",
    "Keiron Noble-Vickrage",
    "Lee Billingham",
    "Mark Barrow",
    "Martin Cox",
    "Matthew Leaver",
    "Michael Coman",
    "Michael Vincent",
    "Rowan Powell"
]

NAME_ALIASES = {
    "Amber": "Amber Parslow",
    "Andy": "Andy Maidment",
    "Carlo": "Carlo Wotton",
    "David": "David Barter",
    "Esme": "Esme Parslow",
    "Fia": "Fia (Sophie) White",
    "Jacob": "Jacob Keen",
    "Juliet": "Juliet Dowrick",
    "Keiron": "Keiron Noble-Vickrage",
    "Lee": "Lee Billingham",
    "Mark": "Mark Barrow",
    "Martin": "Martin Cox",
    "Matt": "Matthew Leaver",
    "Mike": "Michael Coman",
    "Vinnie": "Michael Vincent",
    "Rowan": "Rowan Powell"
}

def generate_standings(df):
    # Load all known players from file
    all_players = HARDCODED_PLAYERS

    standings = pd.DataFrame(index=all_players, columns=[
        "Matches Played", "Matches Won", "Games Won", "Games Lost", "Game Win %"
    ]).fillna(0).infer_objects(copy=False)
    standings.index.name = "Player"

    for _, row in df.iterrows():
        a, b = row["Player A"], row["Player B"]
        ga, gb = row["Games A"], row["Games B"]

        standings.loc[a, "Matches Played"] += 1
        standings.loc[b, "Matches Played"] += 1

        if ga > gb:
            standings.loc[a, "Matches Won"] += 1
        elif gb > ga:
            standings.loc[b, "Matches Won"] += 1

        standings.loc[a, "Games Won"] += ga
        standings.loc[a, "Games Lost"] += gb
        standings.loc[b, "Games Won"] += gb
        standings.loc[b, "Games Lost"] += ga

    total_games = standings["Games Won"] + standings["Games Lost"]
    standings["Game Win %"] = (standings["Games Won"] / total_games).fillna(0).round(2)

    return standings

def seed_players(df):
    all_players = pd.DataFrame({"Player": HARDCODED_PLAYERS})

    standings = generate_standings(df).reset_index()
    standings["Player"] = standings["Player"].astype(str).str.strip()

    full = pd.merge(all_players, standings, on="Player", how="left")

    if full["Player"].isna().any() or full.duplicated(subset=["Player"]).any():
        print("⚠️ Player mismatch or duplication detected:")
        print(full)

    if len(full) != 16:
        raise ValueError("Expected exactly 16 players in all_players.csv")

    no_match_mask = full["Matches Played"].isna() | (full["Matches Played"] == 0)
    no_matches = full[no_match_mask].copy()
    with_matches = full[~no_match_mask].copy()

    no_matches = no_matches.fillna(0)

    with_matches = with_matches.sort_values(
        by=["Matches Won", "Game Win %", "Games Lost"],
        ascending=[False, False, True]
    ).reset_index(drop=True)

    no_matches = no_matches.sample(frac=1, random_state=42).reset_index(drop=True)

    final = pd.concat([with_matches, no_matches], ignore_index=True)

    group_labels = ['A', 'B', 'C', 'D']
    group_assignments = [group_labels[i // 4] for i in range(len(final))]
    final["Group"] = group_assignments

    player_groups = final[["Player", "Group"]]
    player_groups.to_csv("players.csv", index=False)

    return player_groups


def archive_and_reset(df, standings, group_name):
    timestamp = datetime.datetime.now().strftime("%Y-%m")
    match_archive_file = f"archive/match_log_{group_name}_{timestamp}.csv"
    standings_file = f"archive/standings_{group_name}_{timestamp}.csv"
    global_history_file = "archive/global_match_history.csv"

    os.makedirs("archive", exist_ok=True)

    # Save monthly archives
    df.to_csv(match_archive_file, index=False, encoding="utf-8")
    standings.to_csv(standings_file, encoding="utf-8")

    # Append to global history
    df["Archive Timestamp"] = timestamp
    if os.path.exists(global_history_file):
        existing = pd.read_csv(global_history_file)
        combined = pd.concat([existing, df], ignore_index=True)
    else:
        combined = df
    combined.to_csv(global_history_file, index=False, encoding="utf-8")

    # Reset match log
    df = pd.DataFrame(columns=["Group", "Player A", "Player B", "Games A", "Games B"])
    df.to_csv(DATA_FILE, index=False, encoding="utf-8")
    return df

# ---------- LOAD DATA ----------
if os.path.exists(DATA_FILE):
    df = pd.read_csv(DATA_FILE)
else:
    df = pd.DataFrame(columns=["Group", "Player A", "Player B", "Games A", "Games B"])

# ---------- SIDEBAR INPUT ----------
st.sidebar.header("Record Match Result")
group = st.sidebar.text_input("Group Name (e.g., A, B)", value="A")
raw_player_a = st.sidebar.text_input("Player A")
raw_player_b = st.sidebar.text_input("Player B")
player_a = NAME_ALIASES.get(raw_player_a.strip(), raw_player_a.strip())
player_b = NAME_ALIASES.get(raw_player_b.strip(), raw_player_b.strip())
games_a = st.sidebar.number_input("Games won by A", min_value=0, max_value=3, step=1)
games_b = st.sidebar.number_input("Games won by B", min_value=0, max_value=3, step=1)

if st.sidebar.button("Submit Result"):
    if player_a and player_b and player_a != player_b:
        new_match = pd.DataFrame([{
            "Group": group.upper(),
            "Player A": player_a.strip(),
            "Player B": player_b.strip(),
            "Games A": games_a,
            "Games B": games_b
        }])
        df = pd.concat([df, new_match], ignore_index=True)
        df.to_csv(DATA_FILE, index=False)
        st.sidebar.success("Match result recorded.")
    else:
        st.sidebar.error("Enter two different player names.")
        
# Ensure new players are registered
if os.path.exists("all_players.csv"):
    players_df = pd.read_csv("all_players.csv")
    existing = set(players_df["Player"])
    new_players = {player_a.strip(), player_b.strip()} - existing
    if new_players:
        new_rows = pd.DataFrame({"Player": list(new_players)})
        updated = pd.concat([players_df, new_rows], ignore_index=True)
        updated = updated.drop_duplicates(subset=["Player"])
        updated = updated[updated["Player"].str.strip() != ""]  # Filter blanks
        updated.to_csv("all_players.csv", index=False)

else:
    pd.DataFrame({"Player": [player_a.strip(), player_b.strip()]}).to_csv("all_players.csv", index=False)


# ---------- MAIN APP ----------
st.title("🃏 Lorcana League Tracker")

if df.empty:
    st.info("No match data recorded yet.")
    st.stop()

valid_groups = df["Group"].dropna().astype(str).unique()
group_selected = st.selectbox("Select Group", sorted(valid_groups))
group_df = df[df["Group"] == group_selected]

st.subheader(f"Standings for Group {group_selected}")

# ---------- CALCULATE STANDINGS ----------
players = pd.unique(group_df[["Player A", "Player B"]].values.ravel())
standings = pd.DataFrame(index=players, columns=[
    "Matches Played", "Matches Won", "Games Won", "Games Lost", "Game Win %"
]).fillna(0).infer_objects(copy=False)

for _, row in group_df.iterrows():
    a = row["Player A"]
    b = row["Player B"]
    ga = row["Games A"]
    gb = row["Games B"]

    # Matches Played
    standings.loc[a, "Matches Played"] += 1
    standings.loc[b, "Matches Played"] += 1

    # Match Wins
    if ga > gb:
        standings.loc[a, "Matches Won"] += 1
    elif gb > ga:
        standings.loc[b, "Matches Won"] += 1
    # else: draw (not expected in Bo3)

    # Games
    standings.loc[a, "Games Won"] += ga
    standings.loc[a, "Games Lost"] += gb
    standings.loc[b, "Games Won"] += gb
    standings.loc[b, "Games Lost"] += ga

# Game Win %
# Game Win %
standings["Games Won"] = pd.to_numeric(standings["Games Won"], errors="coerce")
standings["Games Lost"] = pd.to_numeric(standings["Games Lost"], errors="coerce")

standings["Game Win %"] = (
    standings["Games Won"] /
    (standings["Games Won"] + standings["Games Lost"])
).round(2)


# Add raw sort columns
standings["Raw Games Lost"] = standings["Games Lost"]
standings["Raw Game Win %"] = standings["Game Win %"]

# --- STRENGTH OF SCHEDULE ---
# Strength of Schedule: average match win rate of opponents
sos_list = []
for player in standings.index:
    opponents = group_df[
        (group_df["Player A"] == player) | (group_df["Player B"] == player)
    ]

    opponent_names = []
    for _, row in opponents.iterrows():
        if row["Player A"] == player:
            opponent_names.append(row["Player B"])
        else:
            opponent_names.append(row["Player A"])

    # Avoid div by 0 or empty lists
    if opponent_names:
        # Only use opponents that exist in current standings
        valid_opponents = [op for op in opponent_names if op in standings.index]
        if valid_opponents:
            opp_stats = standings.loc[valid_opponents]
            sos_score = (opp_stats["Matches Won"] / opp_stats["Matches Played"]).mean()
            sos_list.append(sos_score)
        else:
            sos_list.append(0.0)
    else:
        sos_list.append(0.0)

standings["Strength of Schedule"] = sos_list
standings["Strength of Schedule"] = (standings["Strength of Schedule"] * 100).round(1)



# Initial sort by Matches Won
standings = standings.sort_values(by=["Matches Won"], ascending=False)

# --- HEAD-TO-HEAD TIEBREAKER ---
# Only apply to 2-way ties in match wins
def resolve_head_to_head(df, group_df):
    out = df.copy()
    ties = df["Matches Won"].value_counts()
    for mw in ties.index:
        if ties[mw] == 2:
            tied_players = df[df["Matches Won"] == mw].index.tolist()
            if len(tied_players) != 2:
                continue

            p1, p2 = tied_players
            p1_clean = p1.strip().lower()
            p2_clean = p2.strip().lower()
            group_df["Player A"] = group_df["Player A"].astype(str).str.strip().str.lower()
            group_df["Player B"] = group_df["Player B"].astype(str).str.strip().str.lower()

            h2h = group_df[
                ((group_df["Player A"] == p1_clean) & (group_df["Player B"] == p2_clean)) |
                ((group_df["Player A"] == p2_clean) & (group_df["Player B"] == p1_clean))
            ]

            if not h2h.empty:
                wins = {p1: 0, p2: 0}
                for _, row in h2h.iterrows():
                    if row["Games A"] > row["Games B"]:
                        wins[row["Player A"]] += 1
                    elif row["Games B"] > row["Games A"]:
                        wins[row["Player B"]] += 1

                if wins[p1] != wins[p2]:
                    sorted_players = sorted(wins, key=wins.get, reverse=True)
                    out_without_tied = out.loc[~out.index.isin(tied_players)]
                    sorted_df = out.loc[[p for p in sorted_players if p in out.index]]
                    out = pd.concat([sorted_df, out_without_tied])
    return out


standings = resolve_head_to_head(standings, group_df)


# Final fallback sort
standings = standings.sort_values(
    by=["Matches Won", "Game Win %", "Strength of Schedule", "Games Lost"],
    ascending=[False, False, False, True]
)

# Clean up
standings = standings.drop(columns=["Raw Games Lost", "Raw Game Win %"])

# ---------- PROMOTION / RELEGATION ----------
group_size = len(standings)
standings = standings.reset_index()
standings = standings.rename(columns={"index": "Player"})

labels = [""] * group_size

if group_size == 4:
    labels[0] = "🔼 Promote"
    labels[1] = "🔼 Promote"
    labels[2] = "🔽 Demote"
    labels[3] = "🔽 Demote"
elif group_size == 5:
    labels[0] = "🔼 Promote"
    labels[1] = "🔼 Promote"
    labels[3] = "🔽 Demote"
    labels[4] = "🔽 Demote"

standings["Movement"] = labels

standings = standings.set_index("Player")
st.dataframe(standings, use_container_width=True)

# ---------- ARCHIVE + RESET + MATCH LOG----------
if st.button(f"📦 Archive & Reset Group {group_selected}"):
    df = archive_and_reset(group_df, standings, group_selected)
    st.success(f"Group {group_selected} data archived and reset.")
    st.rerun()

with st.expander("📋 View Match History"):
    st.dataframe(group_df.sort_values(by=group_df.columns.tolist()))

# ---------- ONE-TIME SEEDING (MANUAL TRIGGER) ----------
st.subheader("🎯 Initial Seeding Tool (Run Only After Month 1)")

if os.path.exists(players_file):
    st.info("✅ Seeding has already been completed. If you need to reseed, delete 'players.csv'.")
else:
    with st.expander("⚠️ Run Initial Seeding (Only Do This Once)", expanded=False):
        st.warning("This will divide players into 4 groups based on initial match data. Do not run twice.")
        if st.checkbox("I understand. Show seeding button."):
            if st.button("Seed Players into Groups A/B/C/D"):
                    seeded = seed_players(df)
                    st.success("🎉 Seeding complete. Groups saved to players.csv.")
                    st.dataframe(seeded)


# ---------- LIFETIME STATS ----------
st.subheader("🏆 Lifetime Leaderboard (All Groups & Months)")

lifetime_df = df.copy()

if lifetime_df.empty:
    st.info("No matches recorded yet.")
else:
    all_players = pd.unique(lifetime_df[["Player A", "Player B"]].values.ravel())
    lifetime_stats = pd.DataFrame(index=all_players, columns=[
        "Matches Played", "Matches Won", "Games Won", "Games Lost", "Game Win %"
    ]).fillna(0).infer_objects(copy=False)

    for _, row in lifetime_df.iterrows():
        a = row["Player A"]
        b = row["Player B"]
        ga = row["Games A"]
        gb = row["Games B"]

        # Matches Played
        lifetime_stats.loc[a, "Matches Played"] += 1
        lifetime_stats.loc[b, "Matches Played"] += 1

        # Match Wins
        if ga > gb:
            lifetime_stats.loc[a, "Matches Won"] += 1
        elif gb > ga:
            lifetime_stats.loc[b, "Matches Won"] += 1

        # Games
        lifetime_stats.loc[a, "Games Won"] += ga
        lifetime_stats.loc[a, "Games Lost"] += gb
        lifetime_stats.loc[b, "Games Won"] += gb
        lifetime_stats.loc[b, "Games Lost"] += ga

    lifetime_stats["Game Win %"] = (lifetime_stats["Games Won"] / 
                                    (lifetime_stats["Games Won"] + lifetime_stats["Games Lost"])).round(2)

    # Sort by match wins, then game win %
    lifetime_stats = lifetime_stats.sort_values(by=["Matches Won", "Game Win %"], ascending=[False, False])

    lifetime_stats.index.name = "Player"
    st.dataframe(lifetime_stats, use_container_width=True)

