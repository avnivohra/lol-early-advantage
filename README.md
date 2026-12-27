# Do early leads win pro League of Legends games?

In League of Legends, two teams of five try to destroy each other's base. Along the way they fight over kills, towers and neutral monsters like dragons. This project looks at how often the team that gets each of these first goes on to win, using about 37,000 professional games from September 2019 to September 2024.

Tools: SQL (SQLite), Python (pandas, statsmodels, matplotlib), Tableau

[Interactive dashboard on Tableau Public](https://public.tableau.com/views/EarlyleadsinproLeagueofLegends/EarlyleadsinproLeagueofLegends)

## Findings

![Win rate by objective](charts/win_rate_by_objective.png)

| Objective | Games | Win rate | 95% interval |
|---|---|---|---|
| First dragon | 37,383 | 58.7% | 58.2 to 59.2 |
| First herald | 37,131 | 59.3% | 58.8 to 59.8 |
| First kill | 36,495 | 61.1% | 60.6 to 61.6 |
| First tower | 28,832 | 68.5% | 68.0 to 69.1 |
| First baron | 35,464 | 84.7% | 84.3 to 85.0 |

**1. The first tower is the strongest of the three early signs.** The first kill and first dragon are worth less. First baron is higher still, but it comes at about 25 minutes on average, when many games are close to decided.

**2. They add up.** A team with the first kill, first tower and first dragon won 80% of the time. A team with two of the three won 61%.

![Win rate by number of firsts](charts/win_rate_by_number_of_firsts.png)

**3. It isn't only that better teams get there first.** I compared games where both teams had similar results over their previous 20 games (win rates within 10 points). The numbers only dropped by 0.2 to 1.9 points, and the first tower was still at 66.6%.

A logistic regression with all three firsts and recent form gives the same order. Holding the others fixed, the odds of winning were about 3.7 times higher with the first tower, 2.0 times with the first kill and 1.8 times with the first dragon.

**4. First dragon and first herald moved the most between years.** First dragon went from 61.5% in 2023 to 56.9% in 2024, while first herald went from 57.8% to 62.5%. First kill and first tower stayed within about 2.5 points from 2020 to 2024. The data doesn't say why. Rule changes between seasons would be the first thing to check.

![Win rate by year](charts/win_rate_by_year.png)

## Data

The data is from [PandaSkill](https://github.com/PandaScore/PandaSkill) by PandaScore (MIT license). It has three tables: game details, player stats and in-game events.

Problems I found and what I did:

- 8 games were listed as lasting between about 20 and 32 days. Dropped.
- 10 games had missing players. Dropped.
- Some games had events before 0:00. Dropped.
- If both teams got the same objective in the same second, or no killer was recorded, that objective is left out for that game.

That leaves 37,435 of 37,459 games.

## Limits

- **23% of games don't record who took the first tower.** If those games were very different, the 68.5% could be off. In the most extreme cases, where that team lost or won every one of them, it would be 52.8% or 75.8%.
- These are averages from past games. They don't prove that taking a tower causes a win, because a team that is already ahead finds it easier to take one.
- The objectives happen at different times. The first tower falls at about 14 minutes and the first kill at about 5, so part of the tower's advantage is that it comes later.
- Recent win rate is a rough measure of how good a team is, since leagues differ in strength.
- This is pro play only, so it may not hold for regular players.

## Running it

```
pip install -r requirements.txt
python load_data.py
python analysis.py
```

`load_data.py` downloads the data (about 150 MB) and builds the database. `analysis.py` runs the files in `sql/` in order, prints the results and saves the charts.
