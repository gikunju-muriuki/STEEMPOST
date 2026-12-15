import datetime
import hashlib
import os
import random
import re
import sys
import time
import uuid

from beem import Steem
from beem.account import Account

# =========================================================================
# STEP 0: GITHUB ACTIONS RUNTIME DELAY BUFFER
# =========================================================================
MIN_DELAY_SECONDS = 0
MAX_DELAY_SECONDS = 0  # Wider jitter
random_delay_seconds = random.randint(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS)
print("[BOOT] Initializing Multi-Account Steem Persona Bot...")
print(
    f"[DELAY] Sleeping {random_delay_seconds / 60:.1f} minutes "
    f"({random_delay_seconds}s) to stagger execution..."
)
time.sleep(random_delay_seconds)

# =========================================================================
# 1. CONFIGURATION & SCALABLE PERSONA SYSTEM
# =========================================================================
ACCOUNTS = [
    "jehan11",
    "hima159",
    "cryptoza",
    "molly16",
    "fodom",
    "lifewith-jess",
    "kelvintonge",
]

IMAGE_URL =[
    "https://cdn.steemitimages.com/DQmVPZ7rcW6z4VchAQCfAxBeuZdQwByeCAKPXRuPCpqVkWk/1000005579.jpg",
    "https://cdn.steemitimages.com/DQmcxdH51vvakDDXsqUaNBgBfwC6HxRZxUvQjefUEwMpJzr/1000005562.jpg",
    "https://cdn.steemitimages.com/DQmc3z38hafraGGnDKRAwm9KbNf2zfixv188apLkQ5gy19C/1000005572.jpg",
    "https://cdn.steemitimages.com/DQmPMt3egCo8qcAtfNiTaJmjHqUrka7jA3WEudRCK1AUPdW/1000005573.jpg",
    "https://cdn.steemitimages.com/DQmafXs8R1p54rwZAfx2xgv45cavPxwsb8DnJTCDigMzoma/1000005574.jpg",
    "https://cdn.steemitimages.com/DQmYqK1pLb8EjP7RPpYJK5exSrTvMnGf7rjhi3poQFVKsmj/1000005578.jpg",
    "https://cdn.steemitimages.com/DQmfHQFN8nfJ75RERZQoCSnktWsW3uaAb1NFoqBt1a2fUWi/1000005567.png",
    "https://cdn.steemitimages.com/DQmQXWKAvNJgw5DUndHFBeRdGAa3wkchExMubUHNDrssNue/1000005568.jpg",
    "https://cdn.steemitimages.com/DQmTQjX6MfGvg7aXkHuFYmuJNk7rF5efLER3amuPJqp8UZe/1000005569.jpg",
    "https://cdn.steemitimages.com/DQmZG7eqrKacbcAAdJDwB5drUyfR35KcK9zrpaEShWREVGP/1000005570.jpg",
    "https://cdn.steemitimages.com/DQmYsCAgEdPtMcrpBrzcRQKqSAFabq5gGjBuGcLMBPWpjPL/1000005571.jpg",
    "https://cdn.steemitimages.com/DQmeV2b9NMi5k7tURoNTezuuMBqvS2WWL3v3gnyUADvwrin/1000005565.jpg",
]

# Single target community (preserved as requested)
TARGET_COMMUNITIES = [
    "hive-166405",
]

MIN_RC_THRESHOLD = 10.0
POST_COOLDOWN_MINUTES = 10
POST_COOLDOWN_SECONDS = POST_COOLDOWN_MINUTES * 60
BENEFICIARY_ACCOUNT = "steemtax"
BENEFICIARY_WEIGHT = 10000  # 10000 = 100.00% on Steem
HISTORY_SCAN_LIMIT = 30     # Posts checked per account to prevent repeats
POST_RETRY_ATTEMPTS = 3

INCLUDE_FOOTER = False

STEEM_NODES = [
    "https://api.moecki.online",
    "https://api.campingclub.me",
    "https://api2.justyy.com",
    "https://api3.justyy.com",
    "https://steem-proxy.gikunju.workers.dev",
]

# Use Steemit frontend identifier so posts display the Steemit icon instead of the globe
APP_IDENTIFIERS = [
    "steemit/0.1",
    "steemit/0.2",
]

# Reusable Personas: Add new accounts to ACCOUNT_PERSONA_MAP below,
# or leave them unmapped to auto-assign a consistent persona deterministically.
PERSONAS = {
    "analytical_explainer": {
        "markdown_style": "clean_essay",
        "permlink_style": "slug_short_hash",
        "tag_pool": ["life"],
    },
    "cultural_essayist": {
        "markdown_style": "clean_essay",
        "permlink_style": "slug_short_hash",
        "tag_pool": ["daily"],
    },
    "curious_mythbuster": {
        "markdown_style": "clean_essay",
        "permlink_style": "slug_short_hash",
        "tag_pool": ["thoughts"],
    },
    "sensory_storyteller": {
        "markdown_style": "clean_essay",
        "permlink_style": "topic_slug",
        "tag_pool": ["city"],
    },
    "micro_fact_curator": {
        "markdown_style": "compact_note",
        "permlink_style": "slug_short_hash",
        "tag_pool": ["december"],
    },
    "reflective_philosopher": {
        "markdown_style": "clean_essay",
        "permlink_style": "slug_short_hash",
        "tag_pool": ["lifestyle"],
    },
}

# Map existing accounts to personas (expandable as you add more accounts)
ACCOUNT_PERSONA_MAP = {
    "jehan11": "analytical_explainer",
    "hima159": "reflective_philosopher",
    "cryptoza": "reflective_philosopher",
    "molly16": "micro_fact_curator",
    "fodom": "sensory_storyteller",
    "lifewith-jess": "curious_mythbuster",
    "kelvintonge": "cultural_essayist",
}

# =========================================================================
# 2. IN-SCRIPT POSTS POOL (60 SHORT, NATURAL, HUMAN-LIKE POSTS — 1 TAG EACH)
# =========================================================================
POSTS_POOL = [
    # --- analytical_explainer (10 posts) ---
    {
        "persona": "analytical_explainer",
        "heading": "Hello Guys",
        "tags": ["beautiful"],
        "story": "My city looks extra beautiful today. The sun is shining bright and the air feels so crisp.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "Morning coffee hit different today",
        "tags": ["morning"],
        "story": "Stepped outside with a hot mug and watched the street wake up. Cold air and warm coffee is an undefeated combo.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "Clear skies all afternoon",
        "tags": ["weather"],
        "story": "Not a single cloud in sight right now. Everything feels a little lighter when the sun stays out like this.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "Quick walk around the block",
        "tags": ["walking"],
        "story": "Needed a short break from screens so I went for a ten-minute walk. Best decision I made all day.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "City lights coming on early",
        "tags": ["city"],
        "story": "Sun sets so early this time of year, but the streetlights make the whole neighborhood glow. Love this view.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "Good energy today",
        "tags": ["life"],
        "story": "Woke up feeling rested and actually got through my to-do list before noon. Wishing everyone a smooth day ahead.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "Fresh winter breeze",
        "tags": ["winter"],
        "story": "A bit chilly out there, but the sunshine makes up for it. Definitely jacket weather now.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "Quiet Friday evening",
        "tags": ["friday"],
        "story": "Finally done with work for the week. Just going to relax, eat something warm, and enjoy the quiet.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "Golden hour from my window",
        "tags": ["sunset"],
        "story": "The sky turned soft orange and pink right before five. Sometimes you just have to stop and look up.",
    },
    {
        "persona": "analytical_explainer",
        "heading": "Simple wins",
        "tags": ["daily"],
        "story": "Clean desk, warm tea, and zero rush tonight. Small things really do make the whole day better.",
    },

    # --- cultural_essayist (10 posts) ---
    {
        "persona": "cultural_essayist",
        "heading": "Street food smells on the corner",
        "tags": ["food"],
        "story": "Walked past a busy food stall on my way home and the aroma stopped me in my tracks. Nothing beats hot street food on a cool night.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Busy downtown streets",
        "tags": ["citylife"],
        "story": "Everyone is out rushing around with bags and warm coats today. The city has a great buzz this month.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Old neighborhood bakery",
        "tags": ["baking"],
        "story": "Stopped by the corner bakery and grabbed fresh bread straight out of the oven. The whole street smelled amazing.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Sunday morning pace",
        "tags": ["sunday"],
        "story": "Streets are half empty and nobody seems to be in a hurry. Love how calm the city gets on Sunday mornings.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Music in the park",
        "tags": ["music"],
        "story": "Someone was playing acoustic guitar near the park bench earlier. Made my whole afternoon walk feel like a movie.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Favorite local cafe",
        "tags": ["coffee"],
        "story": "Found a quiet corner seat by the window today. Watching people pass by while sipping espresso never gets old.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Lights up on Main Street",
        "tags": ["december"],
        "story": "They finally put up the seasonal lights along the trees downtown. Looks magical once it gets dark.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Friendly neighbors",
        "tags": ["community"],
        "story": "Had a quick chat with my neighbor on the stairs today. A simple hello really brightens up the building.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Weekend market run",
        "tags": ["market"],
        "story": "Picked up fresh fruit and some flowers at the morning market. Everything looked so colorful and fresh.",
    },
    {
        "persona": "cultural_essayist",
        "heading": "Late evening bus ride",
        "tags": ["evening"],
        "story": "Heading home on a quiet bus watching the city lights blur past the window. Peaceful end to a long day.",
    },

    # --- curious_mythbuster (10 posts) ---
    {
        "persona": "curious_mythbuster",
        "heading": "Short days, bright sun",
        "tags": ["sunshine"],
        "story": "Days are getting shorter, but today's sunshine felt so warm on my face. Trying to soak up every bit of daylight I can.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Rain cleared the air",
        "tags": ["rain"],
        "story": "It rained lightly earlier and now the whole city looks washed and clean. Love how fresh everything smells afterward.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Early bird vibes",
        "tags": ["morning"],
        "story": "Actually woke up before my alarm for once. Watching the sky turn blue from dark is worth the early start.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Stars out tonight",
        "tags": ["night"],
        "story": "Sky is super clear tonight and you can actually spot a few bright stars above the rooftops. Cool and quiet out here.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Afternoon tea break",
        "tags": ["tea"],
        "story": "Taking ten minutes away from the desk with a warm cup of green tea. Little pauses keep the afternoon from dragging.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Crisp air this morning",
        "tags": ["weather"],
        "story": "Stepped out the door and that cold breeze woke me up faster than coffee. Feels good to be outside.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Blue sky kind of day",
        "tags": ["sky"],
        "story": "Looked up between the buildings and saw the brightest blue sky. Hard to stay in a bad mood on a day like this.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Midweek check-in",
        "tags": ["life"],
        "story": "Halfway through the week already. Hope everyone is hanging in there and finding time to breathe.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Pigeons on the plaza",
        "tags": ["city"],
        "story": "Watched a flock of birds swoop across the square in the afternoon sun. Little moments like that make the city feel alive.",
    },
    {
        "persona": "curious_mythbuster",
        "heading": "Cozy weather ahead",
        "tags": ["winter"],
        "story": "Temperatures are dipping this week, which means hoodies and warm soup are officially back on the menu.",
    },

    # --- sensory_storyteller (10 posts) ---
    {
        "persona": "sensory_storyteller",
        "heading": "Sunlight on the buildings",
        "tags": ["city"],
        "story": "Late afternoon sun hitting the brick buildings made the whole street glow gold. My city really knows how to show off.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Warm soup weather",
        "tags": ["food"],
        "story": "Made a quick bowl of hot soup for dinner tonight. Nothing warms you up faster when the evening gets chilly.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Sound of the rain",
        "tags": ["rain"],
        "story": "Listening to light rain tap against the window while staying cozy indoors. Best background noise there is.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Freshly brewed espresso",
        "tags": ["coffee"],
        "story": "That rich smell of fresh coffee filling the kitchen first thing in the morning never fails to put me in a good mood.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Trees in the breeze",
        "tags": ["nature"],
        "story": "Sat on a park bench for a bit and watched the last autumn leaves dance in the wind. Super peaceful.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Bright December morning",
        "tags": ["december"],
        "story": "Woke up to bright sun pouring through the curtains. December is off to a really nice start.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Evening walk by the water",
        "tags": ["walking"],
        "story": "Took a slow stroll near the waterfront before dark. The reflections on the water looked so calm.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Warm toast and butter",
        "tags": ["breakfast"],
        "story": "Kept breakfast super simple today—just warm toast, butter, and hot tea. Sometimes simple is best.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Quiet street at dawn",
        "tags": ["morning"],
        "story": "Love how still the neighborhood is before traffic picks up. Just birds chirping and cool morning air.",
    },
    {
        "persona": "sensory_storyteller",
        "heading": "Soft clouds drifting by",
        "tags": ["sky"],
        "story": "Big fluffy clouds moving slowly across the sky today. Took a minute on the balcony just to watch them pass.",
    },

    # --- micro_fact_curator (10 posts) ---
    {
        "persona": "micro_fact_curator",
        "heading": "Good day to be outside",
        "tags": ["outdoors"],
        "story": "Sun is out and the breeze is light. Even twenty minutes outside makes a huge difference in my mood.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "December is already here",
        "tags": ["december"],
        "story": "Can't believe it's already the last month of the year. Time really flies when you're busy.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "Quick lunch break",
        "tags": ["daily"],
        "story": "Stepped away from the laptop to eat lunch in peace today. Feels good not to rush every meal.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "City skyline today",
        "tags": ["city"],
        "story": "The skyline looked crystal clear from the bridge this afternoon. Always love seeing the city from that angle.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "Stay hydrated",
        "tags": ["health"],
        "story": "Almost forgot to drink water all morning because it's chilly out. Quick reminder to grab a glass.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "Good playlist, good mood",
        "tags": ["music"],
        "story": "Put on an old favorite album while cleaning up today. Music makes chores go by twice as fast.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "Weekend plans",
        "tags": ["weekend"],
        "story": "No big plans for the weekend and honestly I'm happy about it. Just going to catch up on sleep and take it easy.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "Warm sunset glow",
        "tags": ["sunset"],
        "story": "Caught the last five minutes of sunset on my walk home. The whole sky looked painted.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "Fresh start",
        "tags": ["motivation"],
        "story": "New month, fresh energy. Taking things one step at a time and keeping it simple.",
    },
    {
        "persona": "micro_fact_curator",
        "heading": "Late night quiet",
        "tags": ["night"],
        "story": "Everything finally went quiet outside. Time to put the phone down and get some rest.",
    },

    # --- reflective_philosopher (10 posts) ---
    {
        "persona": "reflective_philosopher",
        "heading": "Slowing down a bit",
        "tags": ["mindfulness"],
        "story": "Tried not to rush through my morning today and it felt great. Not everything needs to be done at full speed.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "Grateful for today",
        "tags": ["gratitude"],
        "story": "Good health, sunny weather, and a peaceful home. Plenty to be thankful for right now.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "Little things matter",
        "tags": ["life"],
        "story": "A kind smile from a stranger or a sunny afternoon can turn a whole day around. Never underestimate the small stuff.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "Wrapping up the year",
        "tags": ["december"],
        "story": "December always makes me look back on the year. Grateful for the lessons and ready for what's next.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "Peace of mind",
        "tags": ["peace"],
        "story": "Protecting your peace is worth it. Stepped back from unnecessary stress today and already feel lighter.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "Keep it simple",
        "tags": ["thoughts"],
        "story": "Most days don't need big plans—just good food, a little fresh air, and some quiet time.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "One day at a time",
        "tags": ["mindset"],
        "story": "Focused on just getting today right instead of worrying about next month. Feels much calmer this way.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "Evening reflection",
        "tags": ["evening"],
        "story": "Looking back on today with zero complaints. Hope tomorrow brings the same calm energy.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "Good company",
        "tags": ["friends"],
        "story": "Caught up with an old friend over a quick call today. Good conversations always recharge the battery.",
    },
    {
        "persona": "reflective_philosopher",
        "heading": "Rest is productive too",
        "tags": ["rest"],
        "story": "Giving myself permission to do nothing tonight. You can't run on empty forever.",
    },
]


def sanitize_tag(raw_tag):
    cleaned = re.sub(r"[^a-z0-9-]", "", str(raw_tag).strip().lower())
    return cleaned[:24]


def slugify(text, max_len=26):
    raw_slug = "".join(ch if ch.isalnum() or ch.isspace() else "" for ch in text.lower())
    return "-".join(raw_slug.split())[:max_len].strip("-")


def normalize_title(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def get_persona_for_account(account_name):
    """Returns the assigned persona, or deterministically maps any newly added account."""
    if account_name in ACCOUNT_PERSONA_MAP:
        return ACCOUNT_PERSONA_MAP[account_name]
    persona_names = list(PERSONAS.keys())
    idx = int(hashlib.md5(account_name.encode("utf-8")).hexdigest(), 16) % len(persona_names)
    return persona_names[idx]


def get_posting_key_for_account(account_name):
    normalized_upper = f"{account_name.replace('-', '_').upper()}_POSTING_KEY"
    exact_lower = f"{account_name}_posting_key"
    exact_upper = f"{account_name.upper()}_POSTING_KEY"

    for env_name in (normalized_upper, exact_lower, exact_upper):
        val = os.getenv(env_name)
        if val and val.strip():
            return val.strip(), env_name

    return None, normalized_upper


def get_seconds_since_last_post(acc_info, now_utc):
    """Returns seconds elapsed since the account's last root post, or None if unavailable."""
    raw_ts = acc_info.get("last_root_post")
    if not raw_ts:
        return None
    if isinstance(raw_ts, str):
        raw_ts = datetime.datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
    if isinstance(raw_ts, datetime.datetime):
        if raw_ts.tzinfo is None:
            raw_ts = raw_ts.replace(tzinfo=datetime.timezone.utc)
        return (now_utc - raw_ts).total_seconds()
    return None


def get_used_posts_history(accounts, blockchain_instance, limit_per_account=30):
    """Fetches recent titles AND permlinks across all accounts to prevent repeats."""
    used_titles = set()
    used_permlinks = set()
    for acc_name in accounts:
        try:
            acc = Account(acc_name, blockchain_instance=blockchain_instance)
            for post in acc.get_blog(limit=limit_per_account):
                if post.get("author") == acc_name:
                    if post.get("title"):
                        used_titles.add(normalize_title(post["title"]))
                    if post.get("permlink"):
                        used_permlinks.add(post["permlink"].strip().lower())
        except Exception as err:
            print(f"[HISTORY] Could not read recent posts for @{acc_name}: {err}")
    return used_titles, used_permlinks


def is_post_used(post_item, used_titles, used_permlinks):
    title_norm = normalize_title(post_item["heading"])
    if title_norm in used_titles:
        return True
    base_slug = slugify(post_item["heading"], max_len=26)
    if base_slug and any(p == base_slug or p.startswith(f"{base_slug}-") for p in used_permlinks):
        return True
    return False


def build_permlink(title, tags, style):
    """Generates a short permlink with a 4-char random hash to avoid collisions."""
    short_hash = uuid.uuid4().hex[:4]
    if style == "topic_slug":
        prefix = sanitize_tag(tags[0])[:10] if tags else "note"
        slug = slugify(title, max_len=18) or "post"
        return f"{prefix}-{slug}-{short_hash}"
    slug = slugify(title, max_len=26) or "post"
    return f"{slug}-{short_hash}"


def format_post_body(post_item, markdown_style, footer_attribution=""):
    """Formats the post body cleanly."""
    core = post_item["story"]
    if footer_attribution:
        return f"{core}\n\n{footer_attribution}"
    return core


def build_unique_tags(target_community, post_tags, persona_tag_pool):
    """Builds the community + single topic tag list for each post."""
    final_tags = [sanitize_tag(target_community)]
    candidates = list(post_tags) + list(persona_tag_pool)
    for t in candidates:
        clean_t = sanitize_tag(t)
        if clean_t and clean_t not in final_tags:
            final_tags.append(clean_t)
            break
    return final_tags


def is_non_retryable_account_error(err):
    """Returns True for blockchain rejections that retrying the same account won't fix."""
    msg = str(err).lower()
    non_retryable_markers = (
        "please wait to transact",
        "needs ",
        "steem_min_root_comment_interval",
        "already has beneficiaries",
        "missing required posting authority",
    )
    return any(marker in msg for marker in non_retryable_markers)


def broadcast_with_retries(steem_client, post_kwargs, attempts=3):
    """Broadcasts a post with backoff for transient RPC errors, failing fast on account errors."""
    last_err = None
    for attempt in range(1, attempts + 1):
        try:
            return steem_client.post(**post_kwargs)
        except Exception as err:
            last_err = err
            if is_non_retryable_account_error(err):
                raise err
            if attempt < attempts:
                wait_sec = 4 * attempt
                print(f"[RETRY] Broadcast attempt {attempt}/{attempts} failed ({err}). Retrying in {wait_sec}s...")
                time.sleep(wait_sec)
    raise last_err


# =========================================================================
# 3. MAIN EXECUTION
# =========================================================================
if __name__ == "__main__":
    try:
        print(f"[STEP 1/7] Loaded {len(POSTS_POOL)} unique posts across {len(PERSONAS)} personas.")
        print(f"[STEP 2/7] Connecting to Steem RPC nodes ({len(STEEM_NODES)} available)...")

        stm_reader = Steem(node=STEEM_NODES, timeout=15, num_retries=3)
        print(f"[STEEM] Connected to active RPC node: {stm_reader.rpc.url}")

        print(f"[STEP 3/7] Checking RC across all {len(ACCOUNTS)} accounts to build eligible pool...")
        eligible_pool = []

        for acc_name in ACCOUNTS:
            posting_key, expected_secret_name = get_posting_key_for_account(acc_name)
            if not posting_key:
                print(f"[ACCOUNT] Skipping @{acc_name}: missing GitHub secret '{expected_secret_name}'.")
                continue

            try:
                acc_info = Account(acc_name, blockchain_instance=stm_reader)
                rc_manabar = acc_info.get_rc_manabar()
                current_rc = (rc_manabar["current_mana"] / rc_manabar["max_mana"]) * 100
                print(f"[ACCOUNT] @{acc_name} -> RC: {current_rc:.2f}% (Minimum required: {MIN_RC_THRESHOLD:.2f}%)")

                if current_rc >= MIN_RC_THRESHOLD:
                    eligible_pool.append({
                        "name": acc_name,
                        "key": posting_key,
                        "rc": current_rc,
                        "info": acc_info,
                    })
            except Exception as acc_err:
                print(f"[ACCOUNT] Error checking @{acc_name}: {acc_err}")

        if not eligible_pool:
            print(f"[HALT] No eligible account found with RC >= {MIN_RC_THRESHOLD:.2f}% and valid key. Exiting cleanly.")
            sys.exit(0)

        print(f"[POOL] {len(eligible_pool)} eligible account(s): {[a['name'] for a in eligible_pool]}")

        print(f"[STEP 4/7] Scanning up to {HISTORY_SCAN_LIMIT} recent posts per account to prevent duplicates...")
        used_titles, used_permlinks = get_used_posts_history(ACCOUNTS, stm_reader, limit_per_account=HISTORY_SCAN_LIMIT)

        unused_posts = [p for p in POSTS_POOL if not is_post_used(p, used_titles, used_permlinks)]
        if not unused_posts:
            print("[HISTORY] Full pool exhausted; resetting pool.")
            unused_posts = POSTS_POOL

        published = False
        while eligible_pool:
            random.shuffle(eligible_pool)
            candidate = eligible_pool.pop(0)
            selected_account = candidate["name"]
            selected_posting_key = candidate["key"]
            selected_rc = candidate["rc"]
            now_utc = datetime.datetime.now(datetime.timezone.utc)

            seconds_since = get_seconds_since_last_post(candidate["info"], now_utc)
            if seconds_since is not None and seconds_since < POST_COOLDOWN_SECONDS:
                print(
                    f"[COOLDOWN] @{selected_account} posted {seconds_since / 60:.1f}m ago "
                    f"(< {POST_COOLDOWN_MINUTES}m). Discarding and re-shuffling remaining pool..."
                )
                continue

            persona_name = get_persona_for_account(selected_account)
            persona_cfg = PERSONAS[persona_name]
            print(f"[STEP 5/7] Authenticating @{selected_account} (Persona: {persona_name})...")

            try:
                stm = Steem(node=STEEM_NODES, keys=[selected_posting_key], timeout=15, num_retries=3)

                # Prefer posts written for this account's persona; fall back to any unused post if exhausted
                persona_matches = [p for p in unused_posts if p.get("persona") == persona_name]
                pool_to_pick = persona_matches if persona_matches else unused_posts

                selected_post = random.choice(pool_to_pick)
                post_title = selected_post["heading"]
                print(f"[POST] Selected: '{post_title}' (Persona pool: {len(pool_to_pick)}, Total unused: {len(unused_posts)})")

                post_graphics = list(dict.fromkeys(IMAGE_URL))
                post_image = random.choice(post_graphics)
                post_body = f"![cover]({post_image})\n\n" + format_post_body(selected_post, persona_cfg["markdown_style"])
                
                unique_communities = list(dict.fromkeys(TARGET_COMMUNITIES))
                target_community = random.choice(unique_communities)

                final_tags = build_unique_tags(target_community, selected_post["tags"], persona_cfg["tag_pool"])
                post_permlink = build_permlink(post_title, selected_post["tags"], persona_cfg["permlink_style"])

                while post_permlink in used_permlinks:
                    post_permlink = build_permlink(post_title, selected_post["tags"], persona_cfg["permlink_style"])

                post_kwargs = {
                    "title": post_title,
                    "body": post_body,
                    "author": selected_account,
                    "permlink": post_permlink,
                    "tags": final_tags,
                    "parent_author": "",
                    "parent_permlink": target_community,
                    "json_metadata": {
                        "tags": final_tags,
                        "image": [post_image],
                        "app": random.choice(APP_IDENTIFIERS),
                        "format": "markdown",
                    },
                }

                if selected_account.lower() != BENEFICIARY_ACCOUNT.lower():
                    post_kwargs["beneficiaries"] = [
                        {"account": BENEFICIARY_ACCOUNT, "weight": BENEFICIARY_WEIGHT}
                    ]
                    print(f"[REWARDS] Beneficiary set: 100% ({BENEFICIARY_WEIGHT}) -> @{BENEFICIARY_ACCOUNT}")

                print("[STEP 6/7] Broadcasting post to Steem blockchain...")
                print(f"          Author    : @{selected_account} ({persona_name}, RC: {selected_rc:.2f}%)")
                print(f"          Community : {target_community}")
                print(f"          Permlink  : {post_permlink}")
                print(f"          Tags      : {final_tags}")

                broadcast_with_retries(stm, post_kwargs, attempts=POST_RETRY_ATTEMPTS)

                print("[STEP 7/7] Published successfully!")
                print(f"[SUCCESS] View post: https://steemit.com/{target_community}/@{selected_account}/{post_permlink}")
                published = True
                break

            except Exception as post_err:
                print(
                    f"[FAILOVER] @{selected_account} failed to post ({post_err}). "
                    f"Discarding account ({len(eligible_pool)} remaining in pool)..."
                )
                continue

        if not published:
            print("[CRITICAL] All eligible accounts failed or were on cooldown. Exiting.")
            sys.exit(1)

    except Exception as e:
        print(f"[CRITICAL] Execution failed: {e}")
        sys.exit(1)
