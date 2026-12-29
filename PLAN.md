# Ember Exchange

A single-player merchant game in a mining town. The player sees the world through an order book, a workshop and a casualty ledger. The long-term goal is to finance a successful expedition into the deepest vault and build a solvent guild.

## First playable release
1. Publish a static, local-save game shell. Every merge to main deploys through GitHub Pages.
2. Market. Gatherers compare expected payouts per trip, including funded buy orders. Artisans compete for inputs. Adventurers spend finite earnings on consumables and replacement gear according to need. Trades settle against real quantities at the resting price, best price then oldest order. A thin market should sometimes run dry. Show depth, trends, upcoming events and the reason for demand. No unlimited vendor.
3. Workshop. Learn recipes with practice and gold across smithing, tailoring and cooking. Show opportunity cost including stock already owned. Persistent workers earn mastery through production. Compare immediate profit with investing in a better recipe.
4. Expeditions. Hire disposable crews. Better equipment and food raise survival chances. Wounds cost time, deaths destroy gear, and survivors bring back tradable spoils. Keep workers distinct from mercenaries.
5. Playtest. Replay identical seeds with and without bids, measure empty shelves, inflation and attainable margins, exercise a fresh browser save through the opening loop, then tune. Add guidance where a decision is hard to read.

## Integration contract
Static ES modules, no build. main.js owns save, clock and navigation. Each feature exports render(s) returning HTML and act(s,action,data) returning a feedback string, from market-ui.js, workshop.js, raids.js. Use buttons data-action="..." with data-* arguments (dataset passed as data), read form fields from DOM. Shared CSS .panel .row .stack .grid .muted .gold .good .bad .primary .tag .section-title .item .price .empty, table, input, select, button. Dark charcoal/navy background, warm ivory text, gold accents, teal gains. Use icon(id) from icons.js returning inline SVG for items.
State s={day:1,gold:180,inv:{},log:[],seed:42,...}. core.js exports rand(s) [0,1), add(s,id,qty) inventory delta, log(s,text), count(s,id), ITEMS keyed by id with {name,base,type}, RECIPES array {id,job,level,inputs,cost} producing 1 of id, cost is unlock fee. Jobs Smithing, Tailoring, Cooking. Items ore coal flax hide grain herb crystal (type Material), blade mail (Smithing), cloak pack (Tailoring), stew tonic (Cooking). Market engine market.js exports initMarket(s), tickMarket(s), ask(s,id), bid(s,id) returning best prices or 0, and other APIs for market-ui. Workshop and raids export init(s), tick(s). All state JSON serializable. One day per manual advance. No direct imports of main.js.
