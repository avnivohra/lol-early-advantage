"""Run the SQL files, do the statistics, and save the charts and Tableau files."""
import glob
import os
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import proportion_confint, proportions_chisquare

BLUE = "#257de0"
DARK = "#191919"
GREY = "#666666"
EARLY = ["First kill", "First tower", "First dragon"]

os.makedirs("charts", exist_ok=True)
os.makedirs("tableau", exist_ok=True)
con = sqlite3.connect("data/lol.db")


# ---- run the SQL files in order, keep the last result of each ----
results = {}
for path in sorted(glob.glob("sql/*.sql")):
    name = os.path.basename(path)[:2]
    with open(path) as f:
        statements = f.read().split(";")
    for statement in statements:
        if not statement.strip():
            continue
        cur = con.execute(statement)
        if cur.description:
            cols = [d[0] for d in cur.description]
            results[name] = pd.DataFrame(cur.fetchall(), columns=cols)
            print(f"\n{path}\n{results[name].to_string(index=False)}")
con.commit()


def add_ci(df, n="games"):
    """Add a 95% Wilson interval to a table with wins and games."""
    low, high = proportion_confint(df["wins"], df[n], method="wilson")
    df["rate"] = 100 * df["wins"] / df[n]
    df["low"] = 100 * low
    df["high"] = 100 * high
    return df


overall = add_ci(results["04"])
by_year = add_ci(results["05"])
firsts = add_ci(results["06"], n="team_games")
even = add_ci(results["07"])

print("\nWin rates with 95% intervals")
print(overall.round(1).to_string(index=False))
print("\nEven matchups only")
print(even[even.matchup == "even"].round(1).to_string(index=False))


# ---- did the win rates change between years? (full years only) ----
print("\nChi-square test across 2020-2024")
for objective, g in by_year[by_year.year >= 2020].groupby("objective"):
    chi2, p, _ = proportions_chisquare(g["wins"], g["games"])
    print(f"{objective:13s} lowest {g.rate.min():.1f}%  highest {g.rate.max():.1f}%"
          f"  chi2 = {chi2:.1f}  p = {p:.2g}")


# ---- first tower: what if the games with no recorded killer all went one way? ----
total = con.execute("SELECT COUNT(*) FROM clean_games").fetchone()[0]
tower = overall[overall.objective == "First tower"].iloc[0]
missing = total - tower.games
print(f"\nClean games: {total}. First tower team unknown: {missing} "
      f"({100 * missing / total:.1f}%)")
print(f"First tower win rate if all of those lost: {100 * tower.wins / total:.1f}%, "
      f"if all won: {100 * (tower.wins + missing) / total:.1f}%")


# ---- games in the same match aren't independent, so resample whole matches ----
first = pd.read_sql("""SELECT f.*, c.match_id, c.date, c.year, c.league_name
                       FROM first_objectives f
                       JOIN clean_games c ON c.game_id = f.game_id""", con)
rng = np.random.default_rng(1)
print("\n95% intervals from resampling matches (2000 times)")
for objective in EARLY:
    m = first[first.objective == objective].groupby("match_id")["won"].agg(["sum", "size"])
    wins, games = m["sum"].to_numpy(), m["size"].to_numpy()
    rates = []
    for _ in range(2000):
        i = rng.integers(0, len(m), len(m))
        rates.append(100 * wins[i].sum() / games[i].sum())
    low, high = np.percentile(rates, [2.5, 97.5])
    print(f"{objective:13s} {low:.1f}% to {high:.1f}%")


# ---- logistic regression: each first with the others and team form held fixed ----
# One team per game (the lower team_id). Each first is 1 if this team got it,
# -1 if the other team did.
teams = pd.read_sql("""
    SELECT t.game_id, t.team_id, t.recent_win_rate, t.recent_games,
           p.win, c.match_id
    FROM team_form t
    JOIN clean_games c ON c.game_id = t.game_id
    JOIN (SELECT DISTINCT game_id, team_id, win FROM game_players_stats) p
      ON p.game_id = t.game_id AND p.team_id = t.team_id
    WHERE t.recent_games = 20
    ORDER BY t.game_id, t.team_id""", con)
teams = teams[teams.groupby("game_id")["team_id"].transform("size") == 2]
a = teams.groupby("game_id").first()
b = teams.groupby("game_id").last()
model = a[["team_id", "win", "match_id"]].copy()
model["form"] = 10 * (a.recent_win_rate - b.recent_win_rate)  # per 10 points
wide = first[first.objective.isin(EARLY)].pivot(index="game_id", columns="objective",
                                                values="team_id")
model = model.join(wide, how="inner").dropna()
for objective in EARLY:
    col = objective.lower().replace(" ", "_")
    model[col] = np.where(model[objective] == model.team_id, 1, -1)
fit = smf.logit("win ~ first_kill + first_tower + first_dragon + form", data=model).fit(
    disp=0, cov_type="cluster", cov_kwds={"groups": model.match_id})
print(f"\nLogistic regression, {len(model)} games")
ci = fit.conf_int()
for col in ["first_kill", "first_tower", "first_dragon", "form"]:
    k = 1 if col == "form" else 2  # going from -1 to 1 is two steps
    print(f"{col:13s} odds ratio {np.exp(k * fit.params[col]):.2f} "
          f"({np.exp(k * ci.loc[col, 0]):.2f} to {np.exp(k * ci.loc[col, 1]):.2f})")


# ---- charts ----
plt.rcParams.update({
    "font.size": 11, "text.color": DARK, "axes.labelcolor": GREY,
    "xtick.color": GREY, "ytick.color": GREY, "axes.edgecolor": "#cccccc",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
})

# chart 1: win rate by objective
fig, ax = plt.subplots(figsize=(8, 3.9))
d = overall.sort_values("rate")
ax.barh(d.objective, d.rate, height=0.5, color=BLUE)
for y, (rate, minute) in enumerate(zip(d.rate, d.avg_minute)):
    ax.text(rate + 1, y, f"{rate:.1f}%", va="center")
ax.axvline(50, color=GREY, lw=1.5, ls=(0, (6, 4)))
ax.text(50, len(d) - 0.45, "50%: no advantage", ha="center", color=GREY, fontsize=10)
ax.set_yticks(range(len(d)), [f"{o}\n(avg minute {m:.0f})"
                              for o, m in zip(d.objective, d.avg_minute)])
ax.tick_params(axis="y", length=0)
ax.set_xlim(0, 100)
ax.set_xlabel("Win rate of the team that got it first (%)")
ax.set_title("The team that takes the first tower wins about 2 in 3 games", pad=22, x=-0.2)
fig.tight_layout()
fig.savefig("charts/win_rate_by_objective.png", dpi=160)

# chart 2: number of firsts
fig, ax = plt.subplots(figsize=(6.5, 4))
ax.bar(firsts.firsts, firsts.rate, width=0.45, color=BLUE)
for x, rate in zip(firsts.firsts, firsts.rate):
    ax.text(x, rate + 1.5, f"{rate:.0f}%", ha="center")
ax.set_xticks(range(4), ["None", "One", "Two", "All three"])
ax.tick_params(axis="x", length=0)
ax.set_ylim(0, 100)
ax.set_ylabel("Win rate (%)")
ax.set_xlabel("How many of first kill, first tower and first dragon")
ax.set_title("Getting all three firsts wins 4 in 5 games")
fig.tight_layout()
fig.savefig("charts/win_rate_by_number_of_firsts.png", dpi=160)

# chart 3: by year
fig, axes = plt.subplots(1, 4, figsize=(11, 3.6), sharey=True)
for ax, objective in zip(axes, ["First kill", "First tower", "First dragon", "First herald"]):
    d = by_year[(by_year.objective == objective) & (by_year.year >= 2020)]
    ax.fill_between(d.year, d.low, d.high, color=BLUE, alpha=0.15, lw=0)
    ax.plot(d.year, d.rate, color=BLUE, lw=2, marker="o", ms=6)
    for i in (0, -1):
        ax.annotate(f"{d.rate.iloc[i]:.1f}", (d.year.iloc[i], d.high.iloc[i]),
                    xytext=(0, 5), textcoords="offset points", ha="center", fontsize=10)
    ax.set_title(objective, fontsize=11)
    ax.set_xticks([2020, 2022, 2024])
    ax.set_xlim(2019.5, 2024.5)
    ax.grid(axis="y", color="#e6e6e6", lw=1)
    ax.set_axisbelow(True)
axes[0].set_ylim(50, 75)
axes[0].set_ylabel("Win rate (%)")
fig.suptitle("Win rate by year (shaded: 95% interval, axis starts at 50%)",
             x=0.01, ha="left", fontsize=13, fontweight="bold")
fig.tight_layout()
fig.savefig("charts/win_rate_by_year.png", dpi=160)


# ---- files for Tableau ----
gap = pd.read_sql("SELECT game_id, form_gap FROM matchups", con)
out = first.merge(gap, on="game_id", how="left")
out["matchup"] = np.where(out.form_gap.isna(), "Not enough history",
                          np.where(out.form_gap <= 0.1000001, "Even", "Uneven"))
out["minute"] = (out.seconds / 60).round(2)
out["date"] = out.date.str[:10]
out[["game_id", "date", "year", "league_name", "objective", "minute", "won",
     "matchup"]].to_csv("tableau/first_objectives.csv", index=False)
firsts[["firsts", "team_games", "wins", "win_pct"]].to_csv(
    "tableau/number_of_firsts.csv", index=False)
con.close()
