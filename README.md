# Ember Exchange

[Play Ember Exchange on GitHub Pages](https://guitarmusashi616.github.io/auction-sim/)

A single-player fantasy trading game. Fund gathering trips with bids, turn supplies into gear, and decide how much equipment to risk underground.

[Design and simulation plan](PLAN.md)

Serve the repository with `python3 -m http.server 8080` and open http://localhost:8080. Run the simulation tests with `node --test` on Node 22+. Pushes to main publish through GitHub Pages.

## First trade

Open the Workshop and buy the missing ingredients for an iron sword. Craft it and click its name to sell to a waiting buyer. If the bid disappears, set a limit price or keep the sword for a mercenary. Check Guild for five goals that complete your charter. You can keep playing afterward.

## How the economy works

Each day 19 gatherers, 12 competing artisans and 36 adventuring companies act on their own stock, funds and needs. Gatherers choose trips using expected payout, outstanding bids, shelf stock and a preference for familiar materials. Artisans bid for real ingredients. Adventurers earn outside income and consume purchases. Events shift their preferences every four days. NPC orders refresh daily. Player orders reserve gold or stock for up to five days.

Trades use price and time priority. The price chart uses daily volume-weighted fills or an estimate on quiet days. NPC estimates blend yesterday’s estimate, trades, supply pressure and reference values. Estimates are bounded to prevent runaway feedback. Actual trade prices follow orders. This is a single-player simulation with an external supply of wages and raw materials. It advances only on your command and saves locally in your browser.

## Balance checks

- In 24 paired towns, an 18-unit ore bid at 10g drew 494 units of new production versus 168 after just clearing existing stock.
- In a simulated year with no player trades, 8.3% of item-days had no seller. On 330 days at least one recipe had an immediate positive margin before unlock costs.
- A scripted trader using seed 42 completed the charter on day 52, including hiring an artisan, training, outfitting three vault mercenaries and ending with 506g.
- Expedition tests compare 1,000 trips per loadout and destination. They value recovered goods and lost gear at reference prices, excluding downtime. The market can pay less or leave loot unsold.

These scenarios are regression checks. Other strategies, market shocks and player choices can produce different outcomes.
