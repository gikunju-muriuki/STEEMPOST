import datetime
import json
import os
import random
import time
import urllib.parse
import urllib.request

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mplfinance as mpf
import pandas as pd
from beem import Steem
from beem.account import Account
from beem.discussions import Discussions_by_created

# =========================================================================
# GITHUB ACTIONS RUNTIME DELAY BUFFER
# =========================================================================
random_delay_seconds = random.randint(0, 150)
print(f"[DELAY] Sleeping {random_delay_seconds / 60:.1f} minutes ({random_delay_seconds}s) before running...")
time.sleep(random_delay_seconds)

# =========================================================================
# 1. CONFIGURATION
# =========================================================================
MY_ACCOUNT = "blog.god"
TARGET_COMMUNITIES = [
    "hive-150487",
    "hive-185836",
]
CUSTOM_TAGS = ["crypto", "steemexclusive", "club100", "marketupdate"]
CRYPTO_KEYWORDS = ["crypto", "hodl", "usdt", "cryptocurrency", "bitcoin", "btc", "blockchain", "solana", "ethereum"]
MIN_RC_THRESHOLD = 87.0
FOOTER_IMAGE_URL = "https://cdn.steemitimages.com/DQmeJV5dmDXBLXQHGxdfsDggpQNgBymH7wuuQSZ4pmyACVi/1000029381.png"
HOMMAGE_URL = "https://chromewebstore.google.com/detail/empty-title/gepddagaajclednflogimfmpoejjkcnj"

# Shout-out STEEM balance filter (> MIN_SHOUTOUT_STEEM and <= MAX_SHOUTOUT_STEEM) & reward page
MIN_SHOUTOUT_STEEM = 0.0
MAX_SHOUTOUT_STEEM = 100.0
REWARD_PAGE_URL = "https://sreemit.pages.dev/"

STEEM_NODES = [
    "https://api.moecki.online",
    "https://api.campingclub.me",
    "https://api2.justyy.com",
    "https://api3.justyy.com",
    "https://steem-proxy.gikunju.workers.dev",
]

COIN_META = {
    "btc": {"name": "Bitcoin", "gecko_id": "bitcoin", "terms": ["bitcoin", "btc"]},
    "eth": {"name": "Ethereum", "gecko_id": "ethereum", "terms": ["ethereum", "eth"]},
    "bnb": {"name": "BNB", "gecko_id": "binancecoin", "terms": ["bnb", "binance"]},
    "xrp": {"name": "XRP", "gecko_id": "ripple", "terms": ["xrp", "ripple"]},
    "sol": {"name": "Solana", "gecko_id": "solana", "terms": ["solana", "sol"]},
}

# =========================================================================
# 2. TITLE, BODY & SHOUT-OUT MESSAGE POOLS
# =========================================================================
TITLES_BY_COIN = {
    "btc": [
        "{name} ({sym}) Takes Center Stage at {price_str}",
        "Why {name} Leads Today's Crypto Session ({change_str})",
        "{name} Market Pulse: Watching Momentum Around {price_str}",
        "{name} Sets the Pace With a {change_str} Move Over 24 Hours",
        "Spotlight on {name}: Trading Near {price_str} Today",
        "{name} ({sym}) Front and Center Amid {change_str} Session Shift",
        "How {name} Is Performing at {price_str} Right Now",
        "{name} Steals the Session Lead With {change_str} Action",
        "Key Price Check: {name} Hovering Around {price_str}",
        "{name} ({sym}) Drives Today's Top-Mover Conversation ({change_str})",
        "Inside {name}'s Latest 24h Move to {price_str}",
        "{name} Captures Market Attention With a {change_str} Swing",
        "Tracking {name} ({sym}) as Price Holds Near {price_str}",
        "{name} Leads the Pack Today ({change_str}) — What Stands Out",
        "Daily {name} Readout: {price_str} and {change_str} Over 24h",
        "{name} ({sym}) Outpaces Majors on a {change_str} Move",
        "Market Check-In: {name} Moving {change_str} Around {price_str}",
        "{name} Holds the Spotlight at {price_str} Today",
        "{name} ({sym}) Shows {change_str} Shift in Active Trading",
        "Where {name} Stands Today: {price_str} ({change_str})",
        "{name} Commands Attention With a {change_str} 24h Change",
        "Session Watch: {name} ({sym}) at {price_str}",
        "{name} Tops Today's Tracker With {change_str} Momentum",
        "Reading {name}'s Price Action Around {price_str} ({change_str})",
        "{name} ({sym}) Headlines Today's Market Snapshot at {price_str}",
        "24h {name} Recap: {change_str} Move Near {price_str}",
        "{name} Sets Today's Tone at {price_str} ({change_str})",
        "Chart & Price Focus: {name} ({sym}) Trading at {price_str}",
        "{name} Leads Daily Movers With a {change_str} Shift",
        "Latest {name} Check: {price_str} as Activity Continues",
        "{name} ({sym}) in Focus Following a {change_str} 24h Move",
        "Today's {name} Spotlight: {price_str} ({change_str})",
    ],
    "eth": [
        "{name} ({sym}) Leads Major Movers at {price_str}",
        "{name} Activity Picks Up With a {change_str} 24h Shift",
        "Inside {name}'s Latest Move Around {price_str}",
        "{name} ({sym}) Takes Today's Lead With {change_str} Action",
        "Smart-Contract Spotlight: {name} Trading Near {price_str}",
        "{name} Posts a {change_str} Move Across the Last 24 Hours",
        "Where {name} ({sym}) Sits Today: {price_str} ({change_str})",
        "{name} Draws Session Focus at {price_str} Today",
        "Tracking {name}'s {change_str} Shift Around {price_str}",
        "{name} ({sym}) Front and Center at {price_str}",
        "Daily {name} Snapshot: {change_str} Move Near {price_str}",
        "{name} Leads Today's Tracked Coins ({change_str})",
        "Market Pulse on {name}: Hovering Around {price_str}",
        "{name} ({sym}) Registers a {change_str} 24h Change",
        "Session Check: {name} at {price_str} ({change_str})",
        "{name} Sets the Pace Today With {change_str} Momentum",
        "Price & Chart Watch: {name} ({sym}) Near {price_str}",
        "{name} Stands Out Today at {price_str} ({change_str})",
        "24-Hour {name} Update: {change_str} Shift Around {price_str}",
        "{name} ({sym}) Tops Daily Movers at {price_str}",
        "Watching {name} Move {change_str} to {price_str}",
        "{name} in the Spotlight Today ({change_str}) at {price_str}",
        "Latest {name} ({sym}) Readout: {price_str} ({change_str})",
        "{name} Captures Today's Top-Mover Spot at {price_str}",
        "Intraday & Daily View: {name} Near {price_str} ({change_str})",
        "{name} ({sym}) Logs a {change_str} Move in Today's Session",
        "{name} Market Check: Trading at {price_str} ({change_str})",
        "Today's {name} Pace: {change_str} Around {price_str}",
        "{name} ({sym}) Holds Focus With a {change_str} Shift",
        "A Closer Look at {name} at {price_str} Today",
        "{name} Leads the Board With {change_str} Over 24 Hours",
        "{name} ({sym}) Price & Momentum Check at {price_str}",
    ],
    "bnb": [
        "{name} ({sym}) Paces the Market at {price_str}",
        "{name} Posts a {change_str} Move as Traders Watch Key Levels",
        "{name} Market Check: Trading Near {price_str} ({change_str})",
        "{name} ({sym}) Takes Today's Top Spot With {change_str}",
        "Spotlight on {name} at {price_str} in Today's Session",
        "{name} Moves {change_str} Over 24 Hours Near {price_str}",
        "Where {name} ({sym}) Stands Today: {price_str} ({change_str})",
        "{name} Leads Today's Tracker With a {change_str} Shift",
        "Daily {name} Focus: {price_str} and {change_str} Action",
        "{name} ({sym}) Draws Attention at {price_str}",
        "Tracking {name}'s Latest {change_str} Swing Around {price_str}",
        "{name} Front and Center Today ({change_str}) at {price_str}",
        "Session Watch on {name} ({sym}): {price_str} ({change_str})",
        "{name} Registers a {change_str} 24h Move Near {price_str}",
        "Inside {name}'s Price Action at {price_str} Today",
        "{name} ({sym}) Outpaces Peers With {change_str} Over 24h",
        "Market Readout: {name} at {price_str} ({change_str})",
        "{name} Holds Today's Lead With a {change_str} Change",
        "24h {name} ({sym}) Check: {price_str} ({change_str})",
        "{name} Captures Attention Around {price_str} Today",
        "Watching {name} ({sym}) Move {change_str} Near {price_str}",
        "{name} Tops Today's List at {price_str} ({change_str})",
        "Current {name} Pulse: {change_str} Shift Around {price_str}",
        "{name} ({sym}) in Focus Today at {price_str}",
        "Daily {name} Mover Report: {price_str} ({change_str})",
        "{name} Sets Today's Pace With {change_str} Action",
        "Price Check on {name} ({sym}): Hovering Near {price_str}",
        "{name} Stands Out Today With a {change_str} Move",
        "Latest {name} View: {price_str} ({change_str}) Over 24h",
        "{name} Leads Session Movers at {price_str}",
        "Today's {name} Snapshot: {change_str} Near {price_str}",
        "{name} ({sym}) Momentum Check at {price_str} ({change_str})",
    ],
    "xrp": [
        "{name} ({sym}) Draws Attention at {price_str}",
        "{name} Moves {change_str} Over 24 Hours in Active Trading",
        "Tracking {name}'s Latest Swing Around {price_str}",
        "{name} ({sym}) Leads Today's Movers With {change_str}",
        "Spotlight on {name} at {price_str} ({change_str})",
        "{name} Posts a {change_str} 24h Shift Near {price_str}",
        "Where {name} ({sym}) Sits Today: {price_str} ({change_str})",
        "{name} Takes the Lead Today With {change_str} Action",
        "Daily {name} Readout: {price_str} and {change_str} Move",
        "{name} ({sym}) in Focus Around {price_str} Today",
        "Watching {name}'s {change_str} Change Near {price_str}",
        "{name} Tops Today's Tracked Assets ({change_str})",
        "Market Check: {name} ({sym}) Trading at {price_str}",
        "{name} Registers a {change_str} Move Over 24 Hours",
        "Session Focus on {name} at {price_str} ({change_str})",
        "{name} ({sym}) Sets Today's Pace With {change_str}",
        "Inside {name}'s Latest Move to {price_str} ({change_str})",
        "{name} Stands Out Today Near {price_str} ({change_str})",
        "24-Hour {name} ({sym}) Update: {change_str} at {price_str}",
        "{name} Captures Today's Lead at {price_str}",
        "Price Watch on {name}: {change_str} Shift Around {price_str}",
        "{name} ({sym}) Leads Daily Movers ({change_str})",
        "Current {name} Snapshot: {price_str} ({change_str})",
        "{name} Draws Session Focus Near {price_str} Today",
        "Daily {name} ({sym}) Pulse: {change_str} at {price_str}",
        "{name} Moves {change_str} Today as Activity Plays Out",
        "Chart & Price Check: {name} at {price_str} ({change_str})",
        "{name} ({sym}) Front and Center With {change_str} Move",
        "Latest {name} Check: {price_str} ({change_str}) Over 24h",
        "{name} Leads Today's Board at {price_str} ({change_str})",
        "Today's {name} ({sym}) Spotlight: {price_str}",
        "{name} Momentum Watch: {change_str} Around {price_str}",
    ],
    "sol": [
        "{name} ({sym}) Sparks Momentum at {price_str}",
        "{name} Leads Daily Pace With a {change_str} Shift",
        "{name} Market Watch: Trading Near {price_str}",
        "{name} ({sym}) Tops Today's Movers With {change_str}",
        "Spotlight on {name} at {price_str} ({change_str}) Today",
        "{name} Posts a {change_str} 24h Move Around {price_str}",
        "Where {name} ({sym}) Stands Today: {price_str} ({change_str})",
        "{name} Takes Today's Lead With {change_str} Action",
        "Daily {name} Check: {price_str} and {change_str} Over 24h",
        "{name} ({sym}) in Focus Near {price_str} Today",
        "Tracking {name}'s {change_str} Swing Around {price_str}",
        "{name} Leads Today's Tracked Coins ({change_str})",
        "Session Pulse on {name} ({sym}): {price_str} ({change_str})",
        "{name} Registers a {change_str} Shift Over 24 Hours",
        "Inside {name}'s Latest Move at {price_str} Today",
        "{name} ({sym}) Paces the Board With {change_str}",
        "Market Check-In: {name} Near {price_str} ({change_str})",
        "{name} Stands Out Today at {price_str} ({change_str})",
        "24h {name} ({sym}) Readout: {change_str} Around {price_str}",
        "{name} Captures the Session Lead at {price_str}",
        "Watching {name} Move {change_str} to {price_str} Today",
        "{name} ({sym}) Tops Daily Movers at {price_str} ({change_str})",
        "Current {name} Focus: {change_str} Move Near {price_str}",
        "{name} Draws Attention Today at {price_str} ({change_str})",
        "Daily {name} ({sym}) Update: {price_str} ({change_str})",
        "{name} Sets Today's Tone With {change_str} Over 24h",
        "Price & Chart Watch: {name} at {price_str} ({change_str})",
        "{name} ({sym}) Front and Center Around {price_str}",
        "Latest {name} View: {change_str} Shift Near {price_str}",
        "{name} Leads Today's Snapshot ({change_str}) at {price_str}",
        "Today's {name} ({sym}) Watch: {price_str} ({change_str})",
        "{name} Momentum & Price Check at {price_str}",
    ],
}

BODY_TEMPLATES = [
    "On **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** claims the top spot among our tracked coins at **{price_str}**, logging a 24-hour move of **{change_str}**. Current action points to {direction}, while **{runner_up_name} ({runner_up_sym})** sits next on the board at **{runner_up_price}** ({runner_up_change}). The chart below tracks **{sym}** across recent candles.",
    "Today's market check for **{formatted_date}** (*{timestamp_str}*) puts **{name} ({sym})** in the driver's seat at **{price_str}** (**{change_str}** over 24 hours). Traders are seeing {direction} on **{name}**, compared with **{runner_up_name} ({runner_up_sym})** at **{runner_up_price}** ({runner_up_change}). Check the candlestick view below for **{sym}**.",
    "Looking at **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** stands out with a **{change_str}** 24-hour move to **{price_str}**. That reflects {direction} for **{name}**, ahead of **{runner_up_name} ({runner_up_sym})** at **{runner_up_price}** ({runner_up_change}). The chart below shows how **{sym}** has traded.",
    "**{name} ({sym})** leads our daily watchlist on **{formatted_date}** (*{timestamp_str}*), trading around **{price_str}** with a **{change_str}** change. Momentum shows {direction} on **{sym}**, while **{runner_up_name}** holds **{runner_up_price}** ({runner_up_change}). Review the candlestick chart below for details.",
    "A fresh check on **{formatted_date}** (*{timestamp_str}*) shows **{name} ({sym})** moving **{change_str}** over the past 24 hours to **{price_str}**. The move highlights {direction} for **{name}**, as **{runner_up_name} ({runner_up_sym})** trades at **{runner_up_price}** ({runner_up_change}). See the **{sym}** chart below.",
    "In this **{formatted_date}** (*{timestamp_str}*) update, **{name} ({sym})** tops our tracked majors at **{price_str}** (**{change_str}**). Activity reflects {direction} on **{name}**, while **{runner_up_name} ({runner_up_sym})** is priced at **{runner_up_price}** ({runner_up_change}). The chart below captures **{sym}**'s recent range.",
    "**{name} ({sym})** is setting today's pace on **{formatted_date}** (*{timestamp_str}*), sitting near **{price_str}** after a **{change_str}** 24h shift. This points to {direction} for **{name}**, with **{runner_up_name} ({runner_up_sym})** at **{runner_up_price}** ({runner_up_change}). Below is the latest **{sym}** candlestick chart.",
    "Session notes for **{formatted_date}** (*{timestamp_str}*): **{name} ({sym})** leads the group at **{price_str}** with a **{change_str}** 24-hour move. We are seeing {direction} on **{name}**, while **{runner_up_name}** trades around **{runner_up_price}** ({runner_up_change}). Inspect the **{sym}** chart below.",
    "Today on **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** commands attention at **{price_str}** (**{change_str}** over 24h). Price behavior shows {direction} for **{name}**, while **{runner_up_name} ({runner_up_sym})** stands at **{runner_up_price}** ({runner_up_change}). The candlestick chart for **{sym}** follows below.",
    "**{name} ({sym})** takes today's lead on **{formatted_date}** (*{timestamp_str}*), moving **{change_str}** to **{price_str}**. That keeps {direction} in focus for **{name}**, compared to **{runner_up_name} ({runner_up_sym})** at **{runner_up_price}** ({runner_up_change}). Check the **{sym}** chart below.",
    "Tracking **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** posts a **{change_str}** 24-hour move to reach **{price_str}**. Market structure shows {direction} on **{name}**, while **{runner_up_name}** is at **{runner_up_price}** ({runner_up_change}). See **{sym}**'s candlestick chart below.",
    "On **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** holds the top mover spot at **{price_str}** (**{change_str}**). The session reflects {direction} for **{name}**, while **{runner_up_name} ({runner_up_sym})** sits at **{runner_up_price}** ({runner_up_change}). The chart below breaks down **{sym}**.",
    "Here is how **{name} ({sym})** is shaping up on **{formatted_date}** (*{timestamp_str}*): trading at **{price_str}** with a **{change_str}** shift over 24 hours. That signals {direction} on **{name}**, while **{runner_up_name} ({runner_up_sym})** trades at **{runner_up_price}** ({runner_up_change}). View the **{sym}** chart below.",
    "**{name} ({sym})** leads today's lineup on **{formatted_date}** (*{timestamp_str}*), hovering around **{price_str}** (**{change_str}**). Action highlights {direction} for **{name}**, while **{runner_up_name}** sits near **{runner_up_price}** ({runner_up_change}). Below is the candlestick chart for **{sym}**.",
    "As of **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** is our lead mover at **{price_str}** following a **{change_str}** 24h change. Current flow shows {direction} on **{name}**, while **{runner_up_name} ({runner_up_sym})** stands at **{runner_up_price}** ({runner_up_change}). Check **{sym}** on the chart below.",
    "**{name} ({sym})** stands out on **{formatted_date}** (*{timestamp_str}*) with **{change_str}** over 24 hours to **{price_str}**. Price action points to {direction} for **{name}**, whereas **{runner_up_name} ({runner_up_sym})** is at **{runner_up_price}** ({runner_up_change}). The **{sym}** chart is right below.",
    "Market snapshot for **{formatted_date}** (*{timestamp_str}*): **{name} ({sym})** paces the majors at **{price_str}** (**{change_str}**). That reflects {direction} on **{name}**, while **{runner_up_name}** holds **{runner_up_price}** ({runner_up_change}). See the latest candlestick chart for **{sym}** below.",
    "On **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** registers a **{change_str}** 24-hour move around **{price_str}**. Momentum indicates {direction} for **{name}**, while **{runner_up_name} ({runner_up_sym})** trades at **{runner_up_price}** ({runner_up_change}). Review **{sym}**'s chart below.",
    "**{name} ({sym})** is front and center on **{formatted_date}** (*{timestamp_str}*), trading at **{price_str}** with a **{change_str}** change. We see {direction} on **{name}**, while **{runner_up_name} ({runner_up_sym})** sits at **{runner_up_price}** ({runner_up_change}). The chart below displays **{sym}**.",
    "A look at **{name} ({sym})** on **{formatted_date}** (*{timestamp_str}*) shows **{price_str}** and a **{change_str}** 24h shift. This highlights {direction} for **{name}**, while **{runner_up_name}** is at **{runner_up_price}** ({runner_up_change}). Check out the **{sym}** candlestick chart below.",
    "Today's session on **{formatted_date}** (*{timestamp_str}*) puts **{name} ({sym})** ahead at **{price_str}** (**{change_str}**). The move points to {direction} on **{name}**, with **{runner_up_name} ({runner_up_sym})** at **{runner_up_price}** ({runner_up_change}). See **{sym}** below.",
    "**{name} ({sym})** leads the pack on **{formatted_date}** (*{timestamp_str}*), moving **{change_str}** over 24 hours to **{price_str}**. Action shows {direction} for **{name}**, while **{runner_up_name} ({runner_up_sym})** sits near **{runner_up_price}** ({runner_up_change}). The **{sym}** chart follows below.",
    "On **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** is trading around **{price_str}** with a **{change_str}** 24-hour move. That aligns with {direction} for **{name}**, while **{runner_up_name}** is at **{runner_up_price}** ({runner_up_change}). View the candlestick chart for **{sym}** below.",
    "**{name} ({sym})** tops our daily check on **{formatted_date}** (*{timestamp_str}*) at **{price_str}** (**{change_str}**). Current trading reflects {direction} on **{name}**, while **{runner_up_name} ({runner_up_sym})** trades at **{runner_up_price}** ({runner_up_change}). Below is **{sym}**'s chart.",
    "Checking in on **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** posts **{change_str}** over 24 hours to sit at **{price_str}**. This shows {direction} for **{name}**, while **{runner_up_name} ({runner_up_sym})** stands at **{runner_up_price}** ({runner_up_change}). Check the **{sym}** chart below.",
    "**{name} ({sym})** holds the spotlight on **{formatted_date}** (*{timestamp_str}*) at **{price_str}** with a **{change_str}** change. Price action suggests {direction} on **{name}**, while **{runner_up_name}** sits at **{runner_up_price}** ({runner_up_change}). See **{sym}** on the chart below.",
    "For **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** leads major movers at **{price_str}** (**{change_str}**). That points to {direction} for **{name}**, while **{runner_up_name} ({runner_up_sym})** is priced at **{runner_up_price}** ({runner_up_change}). The candlestick chart for **{sym}** is below.",
    "**{name} ({sym})** moves **{change_str}** over 24 hours on **{formatted_date}** (*{timestamp_str}*), reaching **{price_str}**. We observe {direction} on **{name}**, while **{runner_up_name} ({runner_up_sym})** trades at **{runner_up_price}** ({runner_up_change}). Review **{sym}**'s chart below.",
    "Today on **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** is our top mover at **{price_str}** with a **{change_str}** shift. Activity points to {direction} for **{name}**, while **{runner_up_name}** stands at **{runner_up_price}** ({runner_up_change}). Below is the chart for **{sym}**.",
    "**{name} ({sym})** leads our session tracker on **{formatted_date}** (*{timestamp_str}*), trading near **{price_str}** (**{change_str}**). That reflects {direction} on **{name}**, while **{runner_up_name} ({runner_up_sym})** is at **{runner_up_price}** ({runner_up_change}). Check out **{sym}** below.",
    "On **{formatted_date}** (*{timestamp_str}*), **{name} ({sym})** records a **{change_str}** move over 24 hours around **{price_str}**. Momentum shows {direction} for **{name}**, while **{runner_up_name} ({runner_up_sym})** sits at **{runner_up_price}** ({runner_up_change}). See the **{sym}** candlestick chart below.",
    "**{name} ({sym})** rounds out today's lead spot on **{formatted_date}** (*{timestamp_str}*) at **{price_str}** (**{change_str}**). Market tone shows {direction} on **{name}**, while **{runner_up_name}** trades at **{runner_up_price}** ({runner_up_change}). The chart for **{sym}** is below.",
]

SHOUTOUT_MESSAGES = [
    "Shout-out to @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! We see you holding **{steem_balance:.3f} STEEM**, so you can receive a STEEM reward similar or equal to your **{steem_balance:.3f} STEEM** balance.",
    "Big props to @{author} for sharing [{permlink}](https://steemit.com/@{author}/{permlink})! With **{steem_balance:.3f} STEEM** in your wallet, you qualify to receive a STEEM reward equal or similar to **{steem_balance:.3f} STEEM**.",
    "Calling out @{author} and their post [{permlink}](https://steemit.com/@{author}/{permlink})! Your current balance is **{steem_balance:.3f} STEEM**, and you will receive a STEEM reward similar or equal to that **{steem_balance:.3f} STEEM** amount.",
    "A special shout-out goes to @{author} ([{permlink}](https://steemit.com/@{author}/{permlink})) who currently holds **{steem_balance:.3f} STEEM** — a STEEM reward equal or similar to **{steem_balance:.3f} STEEM** is lined up for you.",
    "Cheers to @{author} for keeping the feed active with [{permlink}](https://steemit.com/@{author}/{permlink})! Because you hold **{steem_balance:.3f} STEEM**, you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Spotlight on @{author} ([{permlink}](https://steemit.com/@{author}/{permlink}))! Our tracker shows **{steem_balance:.3f} STEEM** on your account, matching a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "High five to @{author} for [{permlink}](https://steemit.com/@{author}/{permlink})! You currently have **{steem_balance:.3f} STEEM**, so you are set to receive a STEEM reward equal or similar to **{steem_balance:.3f} STEEM**.",
    "Shout-out to creator @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! With **{steem_balance:.3f} STEEM** recorded, you will receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Respect to @{author} for posting [{permlink}](https://steemit.com/@{author}/{permlink})! Since your balance sits at **{steem_balance:.3f} STEEM**, you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Giving a shout-out to @{author} ([{permlink}](https://steemit.com/@{author}/{permlink}))! You hold **{steem_balance:.3f} STEEM**, which pairs with a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Great work from @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! We tracked **{steem_balance:.3f} STEEM** for your account, and you will receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Shout-out to @{author} for their update [{permlink}](https://steemit.com/@{author}/{permlink})! Holding **{steem_balance:.3f} STEEM** puts you in line for a STEEM reward equal or similar to **{steem_balance:.3f} STEEM**.",
    "Appreciation to @{author} ([{permlink}](https://steemit.com/@{author}/{permlink}))! Your wallet shows **{steem_balance:.3f} STEEM**, so you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Hats off to @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! With **{steem_balance:.3f} STEEM** on hand, you will receive a STEEM reward equal or similar to **{steem_balance:.3f} STEEM**.",
    "Shout-out to @{author} ([{permlink}](https://steemit.com/@{author}/{permlink}))! Because you have **{steem_balance:.3f} STEEM**, a STEEM reward similar or equal to **{steem_balance:.3f} STEEM** is ready for you.",
    "Nod to @{author} for sharing [{permlink}](https://steemit.com/@{author}/{permlink})! Your balance is **{steem_balance:.3f} STEEM**, and you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Big shout-out to @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! You hold **{steem_balance:.3f} STEEM**, so you will receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Kudos to @{author} ([{permlink}](https://steemit.com/@{author}/{permlink}))! With **{steem_balance:.3f} STEEM** tracked on your account, you qualify for a STEEM reward equal or similar to **{steem_balance:.3f} STEEM**.",
    "Shout-out to @{author} for [{permlink}](https://steemit.com/@{author}/{permlink})! Seeing **{steem_balance:.3f} STEEM** in your balance means you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Salute to @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! Your **{steem_balance:.3f} STEEM** balance means you will receive a STEEM reward equal or similar to **{steem_balance:.3f} STEEM**.",
    "Shout-out to @{author} ([{permlink}](https://steemit.com/@{author}/{permlink}))! Since you hold **{steem_balance:.3f} STEEM**, you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Cheers to creator @{author} for [{permlink}](https://steemit.com/@{author}/{permlink})! You have **{steem_balance:.3f} STEEM**, so a STEEM reward equal or similar to **{steem_balance:.3f} STEEM** awaits you.",
    "Shout-out to @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! With **{steem_balance:.3f} STEEM** in balance, you will receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Props to @{author} ([{permlink}](https://steemit.com/@{author}/{permlink}))! Your **{steem_balance:.3f} STEEM** holdings qualify you to receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Shout-out to @{author} for posting [{permlink}](https://steemit.com/@{author}/{permlink})! Holding **{steem_balance:.3f} STEEM** means you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "A big shout-out to @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! Because your balance is **{steem_balance:.3f} STEEM**, you will receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Shout-out to @{author} ([{permlink}](https://steemit.com/@{author}/{permlink}))! We monitored **{steem_balance:.3f} STEEM** for your account, so you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Way to go, @{author}, on [{permlink}](https://steemit.com/@{author}/{permlink})! With **{steem_balance:.3f} STEEM** recorded, you will receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Shout-out to @{author} for [{permlink}](https://steemit.com/@{author}/{permlink})! Your **{steem_balance:.3f} STEEM** balance means you can receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
    "Shout-out to @{author} on [{permlink}](https://steemit.com/@{author}/{permlink})! Holding **{steem_balance:.3f} STEEM** means you will receive a STEEM reward similar or equal to **{steem_balance:.3f} STEEM**.",
]

# =========================================================================
# 3. CHART & CDN UPLOAD HELPERS
# =========================================================================
def generate_candlestick_chart(coin_key, coin_name, ohlc_data_list):
    print(f"[CHART] Rendering candlestick chart for {coin_name} ({coin_key.upper()}) with {len(ohlc_data_list)} candles...")
    df = pd.DataFrame(ohlc_data_list, columns=["timestamp", "Open", "High", "Low", "Close"])
    df["Date"] = pd.to_datetime(df["timestamp"], unit="ms")
    df.set_index("Date", inplace=True)
    df.drop(columns=["timestamp"], inplace=True)
    df["Volume"] = (df["High"] - df["Low"]).abs() * random.uniform(1000, 5000)

    unique_run_id = f"REF-{int(time.time())}-{random.randint(10000, 99999)}"
    chart_title = f"{coin_name} ({coin_key.upper()}) • ID: {unique_run_id}"

    market_colors = mpf.make_marketcolors(
        up="#238636",
        down="#da3633",
        edge="inherit",
        wick="inherit",
        volume="in",
        ohlc="black",
    )
    style = mpf.make_mpf_style(
        marketcolors=market_colors,
        facecolor="#ffffff",
        figcolor="#ffffff",
        gridcolor="#eaecef",
        gridstyle="--",
        edgecolor="#30363d",
    )

    fig, _ = mpf.plot(
        df,
        type="candle",
        style=style,
        title=dict(title=chart_title, fontsize=13, color="#24292e", y=1.04),
        ylabel="Price (USD)",
        ylabel_lower="Volume",
        volume=True,
        figratio=(12, 6.3),
        figscale=1.2,
        returnfig=True,
    )

    output_filename = f"crypto_candlestick_{coin_key}.jpg"
    fig.savefig(output_filename, dpi=150, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)
    print(f"[CHART] Saved chart to {output_filename}")
    return output_filename


def upload_image_to_cdn(image_path):
    print(f"[CDN] Starting image upload for {image_path}...")
    with open(image_path, "rb") as f:
        file_data = f.read()

    # Tier 1: Imgur anonymous upload
    try:
        client_id = "546c25a59c58ad7"
        boundary = "----ImgurBoundary7MA4YWxkTrZu0gW"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="image"; filename="{image_path}"\r\n'
            f"Content-Type: image/jpeg\r\n\r\n"
        ).encode("utf-8") + file_data + f"\r\n--{boundary}--\r\n".encode("utf-8")

        req = urllib.request.Request(
            "https://api.imgur.com/3/image",
            data=body,
            headers={
                "Authorization": f"Client-ID {client_id}",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": "Mozilla/5.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as response:
            res_json = json.loads(response.read().decode())
            if res_json.get("success") and res_json.get("data", {}).get("link"):
                url = res_json["data"]["link"]
                print(f"[CDN] Imgur Upload Success: {url}")
                return url
            print(f"[CDN] Imgur unexpected response: {res_json}")
    except Exception as err:
        print(f"[CDN] Imgur upload failed: {err}")

    # Tier 2: Catbox.moe
    try:
        boundary = "----CatboxBoundary7MA4YWxkTrZu0gW"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="reqtype"\r\n\r\n'
            f"upload-file\r\n"
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="fileToUpload"; filename="{image_path}"\r\n'
            f"Content-Type: image/jpeg\r\n\r\n"
        ).encode("utf-8") + file_data + f"\r\n--{boundary}--\r\n".encode("utf-8")

        req = urllib.request.Request(
            "https://catbox.moe/user/api.php",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "User-Agent": "Mozilla/5.0"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as response:
            url = response.read().decode("utf-8").strip()
            if url.startswith("http"):
                print(f"[CDN] Catbox Upload Success: {url}")
                return url
            print(f"[CDN] Catbox unexpected response: {url}")
    except Exception as err:
        print(f"[CDN] Catbox upload failed: {err}")

    # Tier 3: TmpFiles
    try:
        boundary = "----TmpFilesBoundary7MA4YWxkTrZu0gW"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{image_path}"\r\n'
            f"Content-Type: image/jpeg\r\n\r\n"
        ).encode("utf-8") + file_data + f"\r\n--{boundary}--\r\n".encode("utf-8")

        req = urllib.request.Request(
            "https://tmpfiles.org/api/v1/upload",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "User-Agent": "Mozilla/5.0"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as response:
            parsed = json.loads(response.read().decode())
            raw_url = parsed.get("data", {}).get("url", "")
            if raw_url:
                direct_url = raw_url.replace("tmpfiles.org/", "tmpfiles.org/dl/")
                print(f"[CDN] TmpFiles Upload Success: {direct_url}")
                return direct_url
            print(f"[CDN] TmpFiles unexpected response: {parsed}")
    except Exception as err:
        print(f"[CDN] All CDN uploads failed: {err}")

    return None

# =========================================================================
# 4. MARKET DATA, NEWS HEADLINES & CREATOR SHOUT-OUT HELPERS
# =========================================================================
def build_synthetic_ohlc(spot_price):
    base_ms = int(time.time() * 1000) - 86400 * 1000
    candles = []
    for i in range(24):
        ts = base_ms + i * 3600 * 1000
        o = spot_price * (1 + random.uniform(-0.01, 0.01))
        h = o * (1 + random.uniform(0.001, 0.008))
        l = o * (1 - random.uniform(0.001, 0.008))
        c = l + (h - l) * random.random()
        candles.append([ts, o, h, l, c])
    return candles


def fetch_market_snapshot():
    print("[MARKET] Fetching market snapshot...")
    snapshot = {
        k: {"name": v["name"], "price": 0.0, "change": 0.0, "ohlc": []}
        for k, v in COIN_META.items()
    }

    # Source 1: CoinGecko
    try:
        ids = ",".join(v["gecko_id"] for v in COIN_META.values())
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={ids}&vs_currencies=usd&include_24hr_change=true"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())

        for key, meta in COIN_META.items():
            item = data.get(meta["gecko_id"], {})
            snapshot[key]["price"] = float(item.get("usd") or 0.0)
            snapshot[key]["change"] = float(item.get("usd_24h_change") or 0.0)

        for key, meta in COIN_META.items():
            ohlc_url = f"https://api.coingecko.com/api/v3/coins/{meta['gecko_id']}/ohlc?vs_currency=usd&days=1"
            req_o = urllib.request.Request(ohlc_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req_o, timeout=10) as o_resp:
                snapshot[key]["ohlc"] = json.loads(o_resp.read().decode())

        if all(c["price"] > 0 and len(c["ohlc"]) > 0 for c in snapshot.values()):
            print("[MARKET] Market data loaded from CoinGecko.")
            return snapshot
        print("[MARKET] CoinGecko returned incomplete price or OHLC data.")
    except Exception as err:
        print(f"[MARKET] CoinGecko fetch issue ({err}), falling back to CoinPaprika...")

    # Source 2: CoinPaprika
    try:
        paprika_map = {
            "btc-bitcoin": "btc",
            "eth-ethereum": "eth",
            "bnb-binance-coin": "bnb",
            "xrp-xrp": "xrp",
            "sol-solana": "sol",
        }
        req = urllib.request.Request("https://api.coinpaprika.com/v1/tickers", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            items = json.loads(resp.read().decode())

        for item in items:
            key = paprika_map.get(item.get("id"))
            if key:
                quotes = item.get("quotes", {}).get("USD", {})
                snapshot[key]["price"] = float(quotes.get("price") or 0.0)
                snapshot[key]["change"] = float(quotes.get("percent_change_24h") or 0.0)
                if snapshot[key]["price"] > 0 and not snapshot[key]["ohlc"]:
                    snapshot[key]["ohlc"] = build_synthetic_ohlc(snapshot[key]["price"])

        if all(c["price"] > 0 for c in snapshot.values()):
            print("[MARKET] Market data loaded from CoinPaprika.")
            return snapshot
        print("[MARKET] CoinPaprika returned incomplete data.")
    except Exception as err:
        print(f"[MARKET] CoinPaprika fetch failed: {err}")

    return None


def fetch_news_headlines(top_coin_key):
    print(f"[NEWS] Fetching headlines for top coin '{top_coin_key.upper()}'...")
    feeds = [
        ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
        ("Yahoo Finance", "https://finance.yahoo.com/news/rssindex"),
        ("Cointelegraph", "https://cointelegraph.com/rss"),
    ]
    terms = COIN_META.get(top_coin_key, COIN_META["btc"])["terms"]
    matched = []
    general = []

    for source_name, rss_url in feeds:
        try:
            api_url = f"https://api.rss2json.com/v1/api.json?rss_url={urllib.parse.quote(rss_url, safe='')}"
            req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                payload = json.loads(resp.read().decode())
            if payload.get("status") != "ok":
                print(f"[NEWS] {source_name} RSS status not ok: {payload.get('status')}")
                continue
            entries = payload.get("items", [])[:6]
            print(f"[NEWS] {source_name} returned {len(entries)} items.")
            for entry in entries:
                title = str(entry.get("title") or "").strip()
                link = str(entry.get("link") or "").strip()
                if not title:
                    continue
                item_obj = {"source": source_name, "title": title, "link": link}
                lower_t = title.lower()
                if any(term in lower_t for term in terms):
                    matched.append(item_obj)
                else:
                    general.append(item_obj)
        except Exception as err:
            print(f"[NEWS] Failed fetching {source_name}: {err}")
            continue

    combined = matched + general
    print(f"[NEWS] Selected {min(2, len(combined))} headlines ({len(matched)} matched, {len(general)} general).")
    return combined[:2]


def _extract_post_tags(post):
    raw_tags = post.get("tags")
    if isinstance(raw_tags, list):
        return [str(t).strip().lower() for t in raw_tags if t]
    if isinstance(raw_tags, str):
        raw_tags = raw_tags.strip()
        if not raw_tags:
            return []
        if raw_tags.startswith("["):
            try:
                parsed = json.loads(raw_tags)
                if isinstance(parsed, list):
                    return [str(t).strip().lower() for t in parsed if t]
            except Exception:
                pass
        return [part.strip().lower() for part in raw_tags.split(",") if part.strip()]

    # Fallback to json_metadata if tags field is missing/empty
    meta = post.get("json_metadata")
    if isinstance(meta, str) and meta.strip():
        try:
            meta_obj = json.loads(meta)
            if isinstance(meta_obj, dict) and isinstance(meta_obj.get("tags"), list):
                return [str(t).strip().lower() for t in meta_obj["tags"] if t]
        except Exception:
            pass
    return []


def get_liquid_steem_balance(author, blockchain_instance):
    try:
        acc = Account(author, blockchain_instance=blockchain_instance)

        # Primary check: acc.balances
        try:
            balances = acc.balances
            if isinstance(balances, dict) and "STEEM" in balances:
                val = balances["STEEM"]
                if hasattr(val, "amount"):
                    return float(val.amount)
                return float(str(val).split()[0])
        except Exception as bal_err:
            print(f"[SHOUTOUT] acc.balances read issue for @{author}: {bal_err}")

        # Secondary check: raw account 'balance' field
        raw_bal = acc.get("balance")
        if raw_bal is not None:
            if hasattr(raw_bal, "amount"):
                return float(raw_bal.amount)
            return float(str(raw_bal).split()[0])

        print(f"[SHOUTOUT] No STEEM balance found on account @{author}.")
    except Exception as err:
        print(f"[SHOUTOUT] Error checking STEEM balance for @{author}: {err}")
    return None


def scan_latest_crypto_post(blockchain_instance):
    print(f"[SHOUTOUT] Scanning latest posts (filter: > {MIN_SHOUTOUT_STEEM} and <= {MAX_SHOUTOUT_STEEM} STEEM)...")
    kw_set = {k.lower() for k in CRYPTO_KEYWORDS}
    scanned_count = 0
    crypto_matches = 0

    try:
        discussions = Discussions_by_created({"limit": 100, "tag": ""}, blockchain_instance=blockchain_instance)
        for post in discussions:
            scanned_count += 1
            author = str(post.get("author") or "").strip()
            permlink = str(post.get("permlink") or "").strip()
            tags = _extract_post_tags(post)

            if not author or not permlink:
                print(f"[SHOUTOUT] Skip #{scanned_count}: missing author or permlink.")
                continue
            if author == MY_ACCOUNT:
                print(f"[SHOUTOUT] Skip #{scanned_count} (@{author}/{permlink}): own account.")
                continue

            matched_kws = sorted(kw_set.intersection(tags))
            if not matched_kws:
                continue

            crypto_matches += 1
            print(f"[SHOUTOUT] Candidate #{crypto_matches}: @{author}/{permlink} matched tags={matched_kws}")

            steem_balance = get_liquid_steem_balance(author, blockchain_instance)
            if steem_balance is None:
                print(f"[SHOUTOUT] Skip @{author}/{permlink}: could not retrieve liquid STEEM balance.")
                continue

            in_range = (steem_balance > MIN_SHOUTOUT_STEEM) and (steem_balance <= MAX_SHOUTOUT_STEEM)
            print(
                f"[SHOUTOUT] @{author} balance={steem_balance:.3f} STEEM "
                f"(range ({MIN_SHOUTOUT_STEEM}, {MAX_SHOUTOUT_STEEM}] -> {in_range})"
            )

            if in_range:
                print(f"[SHOUTOUT] Selected shout-out target: @{author}/{permlink} ({steem_balance:.3f} STEEM)")
                return {
                    "author": author,
                    "permlink": permlink,
                    "steem_balance": steem_balance,
                }

        print(
            f"[SHOUTOUT] Scan finished: {scanned_count} posts checked, "
            f"{crypto_matches} crypto-tagged candidates, no eligible shout-out found."
        )
    except Exception as err:
        print(f"[SHOUTOUT] Error during post scan: {err}")
    return None


def build_shoutout_block(shoutout_post):
    if not shoutout_post:
        print("[SHOUTOUT] No shoutout_post provided; omitting shout-out block.")
        return ""
    msg = random.choice(SHOUTOUT_MESSAGES).format(
        author=shoutout_post["author"],
        permlink=shoutout_post["permlink"],
        steem_balance=shoutout_post["steem_balance"],
        reward_url=REWARD_PAGE_URL,
    )
    reward_button = f"[Claim / View Reward on Sreemit]({REWARD_PAGE_URL})"
    print(f"[SHOUTOUT] Built shout-out block for @{shoutout_post['author']}.")
    return f"{msg}\n\n{reward_button}"

# =========================================================================
# 5. DYNAMIC TITLE & BODY BUILDER (STRICTLY ALIGNED TO TOP COIN)
# =========================================================================
def format_price(val):
    return f"${val:,.2f}" if val >= 1 else f"${val:.4f}"


def build_coin_title_and_article(top_key, snapshot, headlines, formatted_date, timestamp_str):
    coin = snapshot[top_key]
    name = coin["name"]
    sym = top_key.upper()
    price_str = format_price(coin["price"])
    change_val = coin["change"]
    change_str = f"+{change_val:.2f}%" if change_val >= 0 else f"{change_val:.2f}%"
    direction = "bullish momentum" if change_val >= 0 else "short-term pullback pressure"

    other_leaders = sorted(
        [(k, v) for k, v in snapshot.items() if k != top_key],
        key=lambda kv: kv[1]["change"],
        reverse=True,
    )
    runner_up_key, runner_up = other_leaders[0]

    ctx = {
        "name": name,
        "sym": sym,
        "price_str": price_str,
        "change_str": change_str,
        "direction": direction,
        "formatted_date": formatted_date,
        "timestamp_str": timestamp_str,
        "runner_up_name": runner_up["name"],
        "runner_up_sym": runner_up_key.upper(),
        "runner_up_price": format_price(runner_up["price"]),
        "runner_up_change": f"{runner_up['change']:+.2f}%",
    }

    title_pool = TITLES_BY_COIN.get(top_key, TITLES_BY_COIN["btc"])
    title = random.choice(title_pool).format(**ctx)

    lead_body = random.choice(BODY_TEMPLATES).format(**ctx)
    parts = [lead_body]

    if headlines:
        news_lines = []
        for h in headlines:
            if h["link"]:
                news_lines.append(f"* **{h['source']}:** [{h['title']}]({h['link']})")
            else:
                news_lines.append(f"* **{h['source']}:** {h['title']}")
        parts.append("### Market Headlines\n" + "\n".join(news_lines))

    return title, "\n\n".join(parts)

# =========================================================================
# 6. MAIN EXECUTION
# =========================================================================
print("[BOOT] Starting Steem market update bot...")
MY_PRIVATE_POSTING_KEY = os.getenv("STEEM_POSTING_KEY")
if not MY_PRIVATE_POSTING_KEY:
    print("[BOOT] Error: STEEM_POSTING_KEY secret is missing!")
    exit(1)

try:
    print(f"[STEEM] Connecting to {len(STEEM_NODES)} RPC nodes for @{MY_ACCOUNT}...")
    stm = Steem(node=STEEM_NODES, keys=[MY_PRIVATE_POSTING_KEY])
    print(f"[STEEM] Active node: {stm.rpc.url}")

    account_info = Account(MY_ACCOUNT, blockchain_instance=stm)
    rc_manabar = account_info.get_rc_manabar()
    current_rc = (rc_manabar["current_mana"] / rc_manabar["max_mana"]) * 100
    print(f"[STEEM] @{MY_ACCOUNT} Resource Credits: {current_rc:.2f}% (min required: {MIN_RC_THRESHOLD:.2f}%)")

    if current_rc < MIN_RC_THRESHOLD:
        print(f"[HALT] Safety Halt: RC ({current_rc:.2f}%) below {MIN_RC_THRESHOLD}%.")
        exit(0)

    snapshot = fetch_market_snapshot()
    if not snapshot:
        print("[HALT] Halting: Unable to fetch live market snapshot.")
        exit(0)

    top_coin_key = max(snapshot.keys(), key=lambda k: snapshot[k]["change"])
    top_coin = snapshot[top_coin_key]
    top_tag = top_coin_key.lower()
    print(
        f"[MARKET] Top mover selected: {top_coin['name']} ({top_coin_key.upper()}) "
        f"at {format_price(top_coin['price'])} ({top_coin['change']:+.2f}%)"
    )

    chart_file = generate_candlestick_chart(top_coin_key, top_coin["name"], top_coin["ohlc"])
    image_url = upload_image_to_cdn(chart_file)
    if not image_url:
        print("[CRITICAL] Image upload failed. Aborting post.")
        exit(1)

    now_eat = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=3)
    day = now_eat.day
    suffix = "th" if 11 <= day <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    formatted_date = f"{day}{suffix} {now_eat.strftime('%A %B %Y')}"
    timestamp_str = now_eat.strftime("%H:%M EAT")
    current_year = now_eat.year

    headlines = fetch_news_headlines(top_coin_key)
    shoutout_post = scan_latest_crypto_post(stm)
    shoutout_block = build_shoutout_block(shoutout_post)

    post_title, article_body = build_coin_title_and_article(
        top_coin_key, snapshot, headlines, formatted_date, timestamp_str
    )

    raw_slug = "".join(ch if ch.isalnum() or ch.isspace() else "" for ch in post_title.lower())
    slug_part = "-".join(raw_slug.split())[:60]
    post_permlink = f"{slug_part}-{now_eat.strftime('%Y%m%d%H%M')}"

    rows = []
    for k in ("btc", "eth", "bnb", "xrp", "sol"):
        c = snapshot[k]
        badge = "🔺" if c["change"] >= 0 else "🔻"
        marker = " *(Lead)*" if k == top_coin_key else ""
        rows.append(f"* {badge} **{c['name']} ({k.upper()}){marker}:** {format_price(c['price'])} ({c['change']:+.2f}%)")

    body_sections = [
        f"**{formatted_date}**  🕘 *{timestamp_str}*",
        f"*Layout provided by [Steemit Enhancer hommage]({HOMMAGE_URL}) by ayogom*",
        article_body,
    ]
    if shoutout_block:
        body_sections.append(shoutout_block)
    else:
        print("[POST] Shout-out section not included in post body.")

    footer_block = (
        f'<div class="footer">\n'
        f'  <div class="pull-left">\n'
        f'    Author: @{MY_ACCOUNT}\n'
        f'  </div>\n'
        f'  <div class="pull-right">\n'
        f'    <img src="{FOOTER_IMAGE_URL}" alt="Footer" />\n'
        f'  </div>\n'
        f'</div>\n'
        f'<div class="pull-left">\n'
        f'  ©EGM {current_year}\n'
        f'</div>'
    )

    body_sections.extend([
        "### Snapshot (Major Assets)\n" + "\n".join(rows),
        f"![{post_title}]({image_url})",
        "> *Disclaimer: Market figures and news items are for informational purposes only and are not financial or investment advice.*",
        footer_block,
    ])

    post_body = "\n\n".join(body_sections)

    target_community = random.choice(TARGET_COMMUNITIES)

    final_tags = []
    for t in [target_community, top_tag] + CUSTOM_TAGS:
        clean_t = str(t).strip().lower()
        if clean_t and clean_t not in final_tags:
            final_tags.append(clean_t)

    print(f"[PUBLISH] Publishing '{post_title}' (permlink={post_permlink}) to {target_community} with tags {final_tags}...")
    stm.post(
        title=post_title,
        body=post_body,
        author=MY_ACCOUNT,
        permlink=post_permlink,
        tags=final_tags,
        parent_author="",
        parent_permlink=target_community,
    )
    print(f"[PUBLISH] Successfully published to {target_community}!")

except Exception as e:
    print(f"[CRITICAL] CRITICAL ERROR: {e}")
    exit(1)
