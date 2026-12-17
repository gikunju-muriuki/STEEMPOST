import base64
import datetime
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.request
import uuid

from beem import Steem
from beem.account import Account

# =========================================================================
# STEP 0: RUNTIME DELAY BUFFER
# =========================================================================
MIN_DELAY_SECONDS = 60
MAX_DELAY_SECONDS = 300
random_delay_seconds = random.randint(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS)
print("[BOOT] Initializing The Story Book Steem Bot...")
print(
    f"[DELAY] Sleeping {random_delay_seconds / 60:.1f} minutes "
    f"({random_delay_seconds}s) to stagger execution..."
)
time.sleep(random_delay_seconds)

# =========================================================================
# 1. CONFIGURATION & SCALABLE STORYBOOK PERSONA SYSTEM
# =========================================================================
# Primary account is @thestorybook. Add more accounts here as needed.
ACCOUNTS = [
    "thestorybook",
]

# Fallback cover image for The Story Book (used if custom scene gen/upload is off or fails)
IMAGE_URL = [
    "https://cdn.steemitimages.com/DQmSH9vqmMFTxBBJYt5Zx16f8RZnci6AcaFcqbT9Med3fpW/1000006257.jpg",
]

# Custom Story & Scene Generation + ImgBB Hosting settings (via env vars / GitHub Secrets)
# Modes: "cloudflare" or "off"
STORY_GEN_MODE = os.getenv("STORYBOOK_STORY_GEN_MODE", "cloudflare").strip().lower()
IMAGE_GEN_MODE = os.getenv("STORYBOOK_IMAGE_GEN_MODE", "cloudflare").strip().lower()

CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
CLOUDFLARE_TEXT_MODEL = os.getenv(
    "CLOUDFLARE_TEXT_MODEL", "@cf/meta/llama-3.1-8b-instruct"
).strip()
CLOUDFLARE_IMAGE_MODEL = os.getenv(
    "CLOUDFLARE_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell"
).strip()
CLOUDFLARE_STEPS = int(os.getenv("CLOUDFLARE_STEPS", "4"))

IMGBB_API_KEY = os.getenv("IMGBB_API_KEY", "").strip()
IMGBB_UPLOAD_URL = os.getenv("IMGBB_UPLOAD_URL", "https://api.imgbb.com/1/upload").strip()

# Target community
TARGET_COMMUNITIES = [
    "hive-185836",
]

# Keep below 100.0 so normal RC fluctuations do not block publishing
MIN_RC_THRESHOLD = 90.0
POST_COOLDOWN_MINUTES = 10
POST_COOLDOWN_SECONDS = POST_COOLDOWN_MINUTES * 60

# Leave BENEFICIARY_ACCOUNT as "" and BENEFICIARY_WEIGHT as 0 so 100% of author
# rewards stay with @thestorybook.
BENEFICIARY_ACCOUNT = ""
BENEFICIARY_WEIGHT = 0  # 10000 = 100.00% on Steem; 0 = no external beneficiary

HISTORY_SCAN_LIMIT = 80
POST_RETRY_ATTEMPTS = 3
DRY_RUN = False # Set to True to preview formatted output without broadcasting

# Optional local state file (useful if running locally or with cached workspace files)
STATE_FILE_PATH = os.getenv("STORYBOOK_STATE_FILE", ".storybook_used_posts.json")

STEEM_NODES = [
    "https://api.moecki.online",
    "https://api.campingclub.me",
    "https://api2.justyy.com",
    "https://api3.justyy.com",
    "https://steem-proxy.gikunju.workers.dev",
]

APP_IDENTIFIERS = [
    "steemit/0.1",
    "steemit/0.2",
]

# Single primary persona for @thestorybook, structured so you can add more later.
PERSONAS = {
    "storybook_narrator": {
        "display_name": "The Story Book",
        "accent_color": "#16325B",
        "surface_color": "#F7F9FC",
        "border_color": "#D6DFEC",
        "markdown_style": "storybook_editorial",
        "permlink_style": "story_slug_hash",
        "tag_pool": ["stories", "fiction", "shortstory", "life"],
    },
}

# Map accounts to personas; any new account added to ACCOUNTS automatically
# resolves cleanly to an available persona if not explicitly listed here.
ACCOUNT_PERSONA_MAP = {
    "thestorybook": "storybook_narrator",
}

# =========================================================================
# 2. IN-SCRIPT SHORT STORIES POOL (60 REALISTIC STORIES FOR @thestorybook)
# =========================================================================
POSTS_POOL = [
    {
        "persona": "storybook_narrator",
        "heading": "The Spare Key Under the Doormat",
        "tags": ["stories"],
        "scene_prompt": "Cozy front porch at dusk, warm porch light, frayed welcome mat, a small brass key resting beside wooden steps, calm neighborhood evening, realistic photography, no text, no watermark",
        "story": (
            "I locked myself out on a Tuesday evening with groceries melting in a paper bag. "
            "My brother had moved out six months earlier, yet when I lifted the frayed mat by "
            "the porch steps, the old brass key was still sitting there. It unlocked the door on "
            "the first turn. Standing in the quiet hallway with cold milk in my arms, I realized "
            "how strange it is when a routine habit outlasts the season it belonged to."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Two Coffees at the Corner Booth",
        "tags": ["life"],
        "scene_prompt": "Sunlit corner booth in a quiet neighborhood cafe in the morning, two ceramic coffee cups on a wooden table, open notebooks, soft morning light through glass windows, realistic photography, no text",
        "story": (
            "Every morning around eight, an older man in a navy windbreaker takes the booth near "
            "the window at our local cafe. For weeks he ordered one black coffee and read the "
            "paper in silence. Last Friday a younger woman sat across from him with a stack of "
            "notebooks. Neither of them looked like they were rushing anywhere, and for ten "
            "minutes the whole noisy room felt slower just watching them talk."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Bus That Waited One Extra Minute",
        "tags": ["stories"],
        "scene_prompt": "City bus stopped at a bustling street stop during late afternoon rush hour, warm golden sunlight, commuters on sidewalk, realistic documentary photo, no text, no logos",
        "story": (
            "I was halfway down the block when the rear doors of the city bus started folding shut. "
            "I knew the driver had a schedule to keep and nobody expects miracles during rush hour. "
            "Still, the doors stayed open just long enough for me to jog the last few yards and "
            "tap my card. Sometimes the smallest piece of ordinary kindness changes the mood of "
            "your entire week."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Notes Inside a Secondhand Novel",
        "tags": ["fiction"],
        "scene_prompt": "Open worn paperback book on a wooden table with a folded paper ticket tucked between pages, soft natural window light, quiet reading mood, realistic photography, no text",
        "story": (
            "I picked up a worn paperback from a sidewalk book swap and found a folded bus ticket "
            "tucked between page ninety and ninety one. Written along the margin in faint pencil "
            "was a single line that read, tell her before the train leaves. I wondered who the "
            "reader was, whether they made the platform in time, and what they had meant to say."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Power Outage on Seventh Street",
        "tags": ["life"],
        "scene_prompt": "Apartment balconies overlooking a quiet courtyard at night with soft warm candlelight and distant city glow, neighbors chatting peacefully, realistic evening scene, no text",
        "story": (
            "When the power went out at seven in the evening, every screen in the apartment went "
            "dark at once. At first it felt inconvenient because dinner was half cooked. Twenty "
            "minutes later people stepped onto their balconies and talked across the courtyard like "
            "neighbors from another era. By the time the lights flickered back on, nobody wanted "
            "to go back inside right away."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Mechanic Who Never Overcharged",
        "tags": ["stories"],
        "scene_prompt": "Small neighborhood auto repair garage with open car hood, tools on a workbench, warm daylight coming through the garage door, honest everyday workshop atmosphere, realistic photo, no text",
        "story": (
            "My car had been making a rattling sound whenever I braked, and I already braced "
            "myself for a heavy repair bill. The mechanic took a ten minute test drive, popped the "
            "hood, and came back holding a loose heat shield clip. He tightened it in three "
            "minutes, wiped his hands on a rag, and refused to take more than a modest tip. Good "
            "craftsmanship still shows up in quiet places."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Rain on the Tin Roof",
        "tags": ["stories"],
        "scene_prompt": "Cozy rural living room during a heavy rainstorm at dusk, two steaming mugs of spiced tea on a wooden table, raindrops on windowpane, warm indoor lighting, realistic photo, no text",
        "story": (
            "We were visiting my cousin upcountry when a sudden downpour hit right around dusk. "
            "The sound against the roof was loud enough that we had to lean in to hear each other "
            "over mugs of spiced tea. Nobody checked their phone for nearly two hours. There is "
            "something grounding about weather that forces everyone into the same room."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Unsent Message in My Drafts",
        "tags": ["life"],
        "scene_prompt": "Quiet desk at evening with a smartphone resting beside a ceramic mug and a notebook, soft lamp light, reflective calm mood, realistic photography, no text",
        "story": (
            "While cleaning out old folders on my phone, I found a message drafted three years ago "
            "after a misunderstanding with a close friend. At the time every word felt urgent and "
            "necessary to defend. Reading it now, I saw how much of it came from pride rather "
            "than hurt. I deleted the draft without sending it and called her instead."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "First Day Back at the Gym",
        "tags": ["life"],
        "story": (
            "Walking back into a gym after months away takes more nerve than people admit. Every "
            "machine looked familiar yet slightly intimidating, and my legs complained within "
            "fifteen minutes. I kept the session short and told myself showing up mattered more "
            "than setting records. Tomorrow will still hurt a little, and I am glad I went."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Tailor Around the Corner",
        "tags": ["stories"],
        "story": (
            "A suit jacket I had worn twice in five years felt tight across the shoulders before a "
            "family wedding. The tailor pinned the seams in less than two minutes and told me "
            "honestly what could and could not be let out. When I picked it up on Thursday, it "
            "hung cleanly and felt like it belonged to me again. Small alterations can rescue "
            "things you almost gave up on."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "A Wrong Turn That Worked Out",
        "tags": ["stories"],
        "story": (
            "Roadwork forced me off my usual route home through a part of town I rarely drive. I "
            "stumbled onto a quiet fruit stall selling sweet mangoes and roasted maize right beside "
            "a small park. I ended up sitting on a bench for twenty minutes watching kids kick a "
            "worn ball around. Getting slightly lost now and then breaks up the monotony."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Watchmaker at the Market",
        "tags": ["fiction"],
        "story": (
            "Tucked between two busy stalls sat a tiny table covered in magnifying lenses, tiny "
            "screwdrivers, and old wristwatch cases. The man behind it worked with steady hands "
            "that looked completely unbothered by the market noise around him. He told me most "
            "watches do not break all at once, they just run dry from neglect. People are a lot "
            "like that too."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Midnight Tea Before an Early Flight",
        "tags": ["life"],
        "story": (
            "Packing at midnight always makes ordinary objects look unfamiliar. My bag was zipped "
            "by the door, my documents were in one folder, and still my mind kept inventing things "
            "I might have forgotten. I poured a small cup of tea, sat by the window, and let the "
            "quiet settle in. Once you accept that you cannot control every detail, sleep comes "
            "easier."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Neighbor Who Waters Everyone's Plants",
        "tags": ["stories"],
        "story": (
            "Whenever someone on our floor travels for the weekend, they leave their key with "
            "Mrs. Wanjiku next door. She never asks for favors in return, yet her balcony always "
            "has fresh herbs clipped and ready if you are cooking dinner. Community rarely starts "
            "with big speeches. Usually it starts with someone who notices what needs care."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "An Old Photo in a Shoebox",
        "tags": ["life"],
        "story": (
            "Sorting through a cardboard box on a rainy Saturday turned up a faded print from a "
            "school trip ten years back. Half of us were wearing haircuts we swore we would never "
            "regret at the time. Looking at the faces in the back row brought back laughter I "
            "had not thought about in years. Time moves fast until a single picture slows it down."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Last Seat on the Train",
        "tags": ["fiction"],
        "story": (
            "Every carriage looked packed until I reached the very last row near the rear door. A "
            "man holding a guitar case shifted his bag over so I could sit down. We did not speak "
            "a single word for the whole forty minute ride, yet it felt polite and easy. Shared "
            "silence between strangers can be surprisingly comfortable."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Cooking Without a Recipe",
        "tags": ["life"],
        "story": (
            "I opened the fridge expecting nothing and found onions, tomatoes, eggs, leftover "
            "rice, and a bit of coriander. Instead of ordering food out, I decided to improvise "
            "a skillet meal from whatever was there. It was not restaurant quality, and it did not "
            "need to be. Cooking from scratch when you are tired feels like a small victory."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Librarian's Recommendation",
        "tags": ["stories"],
        "story": (
            "I went in looking for a dense history book and walked out with a thin collection of "
            "short stories instead. The librarian asked what kind of mood I was in before handing "
            "it over. By nightfall I had read three of the pieces in one sitting. Sometimes the "
            "right book finds you when you stop overthinking what you should read. You can even "
            "browse classic public domain collections at https://www.gutenberg.org/ when you want "
            "something new to explore."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "A Call That Came Five Minutes Late",
        "tags": ["fiction"],
        "story": (
            "Samuel waited at the bench by the station until the clock ticked past eight oh five. "
            "He stood up, slung his backpack over one shoulder, and started walking toward the "
            "main road. His phone rang just as he reached the crosswalk, with her voice breathless "
            "on the other end from traffic. Five minutes can feel like an hour when you are "
            "wondering if someone changed their mind."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Morning Light on Wet Pavement",
        "tags": ["life"],
        "story": (
            "A light overnight shower left the asphalt dark and reflective just as the sun came "
            "up. Streetlamps and early traffic lights stretched into soft ribbons across the road. "
            "I walked a little slower than usual just to take it in before the workday began. "
            "Early mornings have a honesty that afternoons rarely match."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Empty Chair at the Dinner Table",
        "tags": ["stories"],
        "story": (
            "Holidays have a way of making absence noticeable even in a lively room. Someone "
            "brought up an old story about how my uncle used to argue over board games, and "
            "suddenly the table felt warmer. Remembering people with fondness is how they stay "
            "part of the room. Grief softens when laughter is allowed back in."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Finding Cash in an Old Jacket",
        "tags": ["life"],
        "story": (
            "Cold weather finally forced me to pull out a winter jacket from the back of the "
            "closet. In the inside pocket I found folded bills I had stashed there last year and "
            "completely forgotten about. It felt like finding money you earned in the past and "
            "saved for your future self. I used it to treat a friend to lunch."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Street Painter Who Worked Fast",
        "tags": ["stories"],
        "story": (
            "Near the pedestrian walkway an artist was sketching portraits with bold charcoal "
            "strokes in under ten minutes. A small crowd gathered quietly to watch a face take "
            "shape from simple lines and shadow. When the person saw their likeness on the paper, "
            "they smiled in a way you cannot fake. Seeing someone do what they love is contagious."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "When the Alarm Doesn't Go Off",
        "tags": ["life"],
        "story": (
            "Waking up to bright daylight with a missed alarm is one of the fastest adrenaline "
            "rushes known to humankind. I got dressed in record time, skipped breakfast, and "
            "still made it to the meeting with two minutes to spare. By ten o'clock the panic had "
            "faded into a funny story. Most emergencies look smaller in hindsight."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Baker's Last Loaf",
        "tags": ["fiction"],
        "story": (
            "At six in the evening the shelves in the small bakery were almost empty except for "
            "one warm loaf left near the register. A tired delivery rider walked in asking if "
            "anything was left for dinner. The baker slid the loaf across the counter with a "
            "smile and told him to call it even. A good meal at the end of a long shift is hard "
            "to beat."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "A Quiet Conversation After a Long Week",
        "tags": ["life"],
        "story": (
            "By Friday night neither of us had much energy for loud places or complicated plans. We "
            "sat on the porch with cold drinks and talked about nothing urgent at all. Somehow "
            "those unhurried talks do more to clear your head than a whole weekend away. Good "
            "company does not need constant entertainment."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Umbrella Left Behind",
        "tags": ["stories"],
        "story": (
            "Someone had left a sturdy black umbrella leaning against the office doorway after "
            "the afternoon rain. Nobody claimed it by closing time, so I brought it inside and "
            "left a note on the desk. Two days later a relieved colleague came looking for it "
            "right before another storm hit. Small acts of care keep everyday spaces decent."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Learning to Say No Without Guilt",
        "tags": ["life"],
        "story": (
            "For a long time I said yes to extra tasks just to avoid letting anyone down. The "
            "cost was always quiet resentment and late nights doing things I had no bandwidth for. "
            "Last week I turned down an invitation politely and spent the evening resting. Saying "
            "no cleanly makes your yeses mean more."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Old Radio in the Workshop",
        "tags": ["fiction"],
        "story": (
            "In a cluttered garage where tools hung neatly along pegboards, a dusty radio played "
            "soft news and old guitar tracks. Every time the static cracked, the owner tapped the "
            "side with a wrench until the signal cleared. He worked without rushing, measuring "
            "twice and cutting once. Patience is a skill you practice with your hands."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Sunset From the Footbridge",
        "tags": ["life"],
        "story": (
            "I paused halfway across the footbridge on my way home because the sky had turned a "
            "deep amber behind the rooftops. Commuters walked past with headphones on, all moving "
            "toward their own evenings. For thirty seconds I just stood there and breathed in the "
            "cool air. Beauty does not always ask for a special occasion."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Notebook Full of Half Ideas",
        "tags": ["stories"],
        "story": (
            "Flipping through an old spiral notebook, I found dozens of story openings that never "
            "made it past page one. At first it felt frustrating to see so many unfinished "
            "starts. Then I realized every single one had taught me something about what catches "
            "my attention. Even unfinished pages leave a trail forward."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Sharing an Extra Lunch",
        "tags": ["life"],
        "story": (
            "I accidentally packed two containers of rice and stew before leaving the house this "
            "morning. At noon a coworker mentioned he had skipped breakfast and was stuck at his "
            "desk finishing a report. Handing over the extra container took ten seconds and made "
            "both of our afternoons better. Generosity is often just paying attention."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Sound of Footsteps on Gravel",
        "tags": ["fiction"],
        "story": (
            "Late at night on a quiet lane, gravel crunching under footsteps sounds louder than "
            "it ever does at noon. A man walking his dog rounded the bend, nodded once, and "
            "kept moving toward the park gate. What feels tense in the dark usually turns out to "
            "be someone else just heading home."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "A Fresh Start on a Monday",
        "tags": ["life"],
        "story": (
            "Mondays get a bad reputation mostly because we try to fix an entire month before "
            "lunch. Today I picked three realistic things to finish and let the rest wait its "
            "turn. By four in the afternoon I felt steady instead of scattered. Progress feels "
            "lighter when you keep the list honest."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Shopkeeper Who Remembers Names",
        "tags": ["stories"],
        "story": (
            "Even when the line at the neighborhood shop stretches out the door, the owner greets "
            "regulars by name without missing a beat. He asks about family members and remembers "
            "how you take your bread sliced. People keep coming back not just for the goods, but "
            "for being recognized. Respect is good business and good manners."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "A Sudden Breeze Before the Storm",
        "tags": ["life"],
        "story": (
            "The air turned cool and sharp five minutes before dark clouds rolled over the trees. "
            "Windows rattled softly and dry leaves skittered across the courtyard. I hurried to "
            "bring laundry inside just as the first heavy drops fell. Weather always gives a "
            "warning if you pay attention to the air."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Letter With No Return Address",
        "tags": ["fiction"],
        "story": (
            "An envelope slipped under the front door had my name written in neat block letters "
            "and no stamp or return address. Inside was a short thank you note for helping someone "
            "move a sofa two summers ago. I never learned who sent it, which somehow made it "
            "mean even more. Kindness echoes longer than we think."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Cleaning Out the Desk Drawer",
        "tags": ["life"],
        "story": (
            "That bottom drawer had become a museum of dead pens, tangled chargers, and expired "
            "receipts. Spending twenty minutes sorting through it cleared more mental space than "
            "I expected. You do not realize how much clutter drains you until it is gone. A "
            "clean surface makes thinking easier."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Musician on the Footpath",
        "tags": ["stories"],
        "story": (
            "A young man with a worn acoustic guitar was playing slow instrumental melodies near "
            "the market entrance. Most people hurried past, yet a few stopped to listen for a "
            "chorus before moving on. He did not look discouraged when people walked by. Making "
            "something honest is worth it even for a small audience."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "When Wi Fi Drops During a Call",
        "tags": ["life"],
        "story": (
            "Right in the middle of an important conversation, the screen froze and the audio "
            "cut out. I switched to mobile data and waited for the connection to catch up. "
            "Moments like that remind you how much we rely on invisible networks every day. A "
            "little patience saves a lot of frustration."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Bench Under the Jacaranda Tree",
        "tags": ["fiction"],
        "story": (
            "Purple petals covered the wooden bench like soft confetti after a windy afternoon. "
            "An elderly couple sat sharing roasted groundnuts from a paper cone while traffic "
            "hummed two blocks away. They looked like people who had solved their big arguments "
            "years ago. Quiet companionship has its own steady rhythm."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Trying a New Route on Foot",
        "tags": ["life"],
        "story": (
            "Instead of taking the main avenue, I cut through a quiet residential street lined "
            "with hedges and low walls. Dogs barked behind gates, kids played near a veranda, and "
            "the air felt calmer. Walking a new path reminds you how much life happens just off "
            "the main road."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Receipt From Last Year's Trip",
        "tags": ["stories"],
        "story": (
            "I found a crumpled coffee receipt from a weekend trip tucked inside an old travel "
            "pouch. The total was small, yet looking at the date brought back the whole morning "
            "we spent waiting out the fog. Ordinary moments become souvenirs once time passes. "
            "Pay attention while you are inside them."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "A Second Chance at a Tough Day",
        "tags": ["life"],
        "story": (
            "By noon everything on my schedule felt behind and slightly messy. Instead of writing "
            "the whole day off, I reset at lunch, drank some water, and tackled one task at a "
            "time. Evening came around and the day ended far better than it started. A bad morning "
            "does not have to ruin the whole day."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Boy Fixing a Bicycle Chain",
        "tags": ["fiction"],
        "story": (
            "Upside down on the pavement, a battered bicycle had its chain slipped off the gear. "
            "A boy with grease on his knuckles worked carefully until it clicked back into place "
            "and spun smoothly. He wiped his hands on his shorts, hopped on, and rode off down "
            "the lane. Figuring things out yourself builds a quiet kind of confidence."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Warm Bread on a Cold Evening",
        "tags": ["life"],
        "story": (
            "Coming home with warm bread wrapped in brown paper while the evening wind blows cold "
            "is one of life's simple comforts. We broke pieces off right in the kitchen before "
            "even setting plates out. Nobody needed a fancy meal when the bread was still warm. "
            "Simple food tastes better when you share it right away."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Missed Bus That Led to a Friend",
        "tags": ["stories"],
        "story": (
            "Missing my usual bus meant waiting twenty minutes at the stop with two other people "
            "in the same boat. We started talking about the delay and ended up sharing a ride "
            "toward town. That chance conversation turned into a genuine friendship over the next "
            "few months. Delays sometimes open doors you never planned to knock on."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Turning Off Notifications for an Hour",
        "tags": ["life"],
        "story": (
            "I silenced my phone for one hour after dinner just to see how restless I felt. For "
            "the first ten minutes my hand reached for it out of habit. After that the quiet "
            "felt surprisingly welcome and clear. Stepping away for an hour does not make you "
            "unreachable, it makes you present."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Old Map on the Wall",
        "tags": ["fiction"],
        "story": (
            "Hanging above a small wooden desk was a creased map with faded ink marks around "
            "places long since visited. Each mark stood for a story that started with a ticket "
            "and a bit of nerve. Even if you stay put for a while, keeping curiosity alive "
            "changes how you see your own street. You can read more about the craft of short "
            "fiction at https://en.wikipedia.org/wiki/Short_story whenever you want a break."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "A Quiet Sunday Afternoon",
        "tags": ["life"],
        "story": (
            "Sunday afternoon had no deadlines, no alarms, and no rush to be anywhere else. I "
            "read a few chapters, listened to the wind in the trees, and let the hours pass "
            "without counting them. Rest feels different when you stop treating it like something "
            "you have to earn by burning out first."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Stranger Who Held the Door",
        "tags": ["stories"],
        "story": (
            "My arms were full of parcels and mail when the heavy glass door swung toward me. "
            "Someone walking ten paces behind sped up just to hold it open so I would not struggle. "
            "It took them three seconds and saved me a whole awkward fumble. Everyday life runs "
            "smoother when people look a couple of steps ahead."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Writing Before the House Wakes Up",
        "tags": ["life"],
        "story": (
            "There is a brief window early in the morning when the house is still and nobody "
            "needs anything from you yet. Putting a few honest lines down on the page during "
            "those quiet minutes feels like stealing time back from the day. Even a short paragraph "
            "counts when you show up consistently."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Raincoat Nobody Claimed",
        "tags": ["fiction"],
        "story": (
            "A bright yellow raincoat hung over the back of a chair in the back corner of the "
            "room for three days. Whoever owned it had clearly gotten caught in a sudden shower "
            "and left in a hurry. On the fourth day a soaked student came back looking for it "
            "with a sheepish grin. Things have a way of finding their owners eventually."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Laughing Over a Small Mistake",
        "tags": ["life"],
        "story": (
            "I put salt in the tea instead of sugar this morning and only realized after taking "
            "a sip. Instead of getting annoyed, I laughed and made a fresh cup right away. We "
            "take small blunders way too seriously when we are tired. Sometimes a mistake is just "
            "a reason to laugh."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Ferry Ride at Dusk",
        "tags": ["stories"],
        "story": (
            "Crossing the water as daylight fades changes the whole pace of the trip. Engine "
            "noise hums beneath your feet while the shoreline lights begin to blink on one by "
            "one. Nobody on the deck seems in a hurry because the water sets its own speed. "
            "Some journeys are better enjoyed in the crossing."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Keeping a Promise to Yourself",
        "tags": ["life"],
        "story": (
            "It is easy to keep promises to other people and break the ones you make to "
            "yourself when nobody is watching. Last night I kept a simple promise I had set for "
            "the week and went to bed on time. Self trust grows quietly through small commitments "
            "kept in private."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Bookshop Window Display",
        "tags": ["fiction"],
        "story": (
            "A small bookshop near the corner arranged its window around ordinary days instead of "
            "big bestsellers. Handwritten cards beside each book described the mood it matched "
            "best. A passerby stopped, read two cards, and walked inside with a smile. Good "
            "storytelling starts by meeting people where they are."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Cool Air After a Hot Afternoon",
        "tags": ["life"],
        "story": (
            "The afternoon sun had been heavy and warm until a steady evening breeze rolled in "
            "around five. I opened the window and let the cooler air move through the room. "
            "Relief feels sharper right after heat, just like calm feels better after noise. "
            "Every season carries its own balance."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "The Last Train Home",
        "tags": ["stories"],
        "story": (
            "By the time the late train pulled in, the platform was mostly empty and quiet. A "
            "few tired faces sat spaced apart along the carriage looking out at dark windows. "
            "Everyone had their own story of how the day went, carried quietly back home. "
            "Every night ends somewhere familiar."
        ),
    },
    {
        "persona": "storybook_narrator",
        "heading": "Starting Small and Staying Consistent",
        "tags": ["life"],
        "story": (
            "Big plans sound exciting on paper, yet it is the quiet daily habits that actually "
            "shape a year. Writing one short story at a time beats waiting for a burst of grand "
            "inspiration that may never come. Show up, tell the truth in your own voice, and let "
            "the body of work grow."
        ),
    },
]


def clean_story_text(text):
    """Normalizes generated prose while removing hyphens/dashes and markdown artifacts."""
    cleaned = str(text or "")
    cleaned = re.sub(r"[\u2010-\u2015\u2212\-–—]+", " ", cleaned)
    cleaned = re.sub(r"[*_`#]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def generate_cloudflare_story(
    fallback_post,
    account_id="",
    api_token="",
    model="@cf/meta/llama-3.1-8b-instruct",
):
    """Generates a fresh realistic short story via Cloudflare Workers AI, or falls back."""
    if STORY_GEN_MODE == "off" or not account_id or not api_token:
        return fallback_post

    seed_theme = fallback_post.get("heading", "an everyday moment")
    tag_choice = (fallback_post.get("tags") or ["stories"])[0]
    endpoint = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"

    system_prompt = (
        "You write realistic, grounded short stories for a Steem storytelling blog called The Story Book. "
        "Write in natural everyday human English with contractions and authentic emotion. "
        "Strict rules: NO hyphens or dashes anywhere, NO emojis, NO markdown asterisks or bullet lists, "
        "and keep the story around 120 to 200 words. "
        "Return ONLY valid JSON with three keys: heading, story, scene_prompt. "
        "scene_prompt must describe a realistic visual scene for the story with no text or watermarks."
    )
    user_prompt = (
        f"Write a new short story inspired by the everyday situation in '{seed_theme}'. "
        f"Make the plot and details fresh and realistic."
    )

    payload = json.dumps({
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 420,
        "temperature": 0.85,
    }).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_token}",
        "User-Agent": "TheStoryBookBot/1.0",
    }

    req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
            if raw.get("success") is False:
                print(f"[STORY_GEN] Cloudflare text error: {raw.get('errors')}")
                return fallback_post

            result = raw.get("result") or {}
            content = result.get("response") or ""
            if isinstance(content, dict):
                parsed = content
            else:
                text = str(content).strip()
                start = text.find("{")
                end = text.rfind("}")
                if start == -1 or end == -1:
                    print("[STORY_GEN] Could not find JSON in AI response; using pool story.")
                    return fallback_post
                parsed = json.loads(text[start : end + 1])

            heading = clean_story_text(parsed.get("heading", ""))
            story = clean_story_text(parsed.get("story", ""))
            scene_prompt = str(parsed.get("scene_prompt", "")).strip()

            if len(heading) >= 4 and len(story) >= 60:
                print(f"[STORY_GEN] Generated fresh story via Cloudflare AI: '{heading}'")
                return {
                    "persona": fallback_post.get("persona", "storybook_narrator"),
                    "heading": heading,
                    "tags": [tag_choice],
                    "story": story,
                    "scene_prompt": scene_prompt or (
                        f"Realistic everyday scene inspired by '{heading}', natural lighting, "
                        f"calm mood, widescreen photography, no text, no watermark"
                    ),
                }
            print("[STORY_GEN] AI story output was too short; using pool story.")
    except Exception as err:
        print(f"[STORY_GEN] Cloudflare story generation failed ({err}); using pool story.")

    return fallback_post


def build_scene_prompt(post_item):
    """Builds a visual prompt for stories that do not specify a custom scene_prompt."""
    if post_item.get("scene_prompt"):
        return post_item["scene_prompt"].strip()
    title = post_item.get("heading", "").strip()
    excerpt = post_item.get("story", "").strip()[:220]
    return (
        f"Realistic everyday scene inspired by '{title}'. {excerpt}. "
        f"Natural lighting, calm mood, widescreen composition, no text, no watermark."
    )


def fetch_cloudflare_image_bytes(
    prompt,
    account_id="",
    api_token="",
    model="@cf/black-forest-labs/flux-1-schnell",
    steps=4,
):
    """Calls Cloudflare Workers AI REST API and decodes the returned image bytes."""
    if not account_id or not api_token:
        print("[SCENE_GEN] Missing CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN.")
        return None

    clean_prompt = prompt.strip()[:2048]
    if not clean_prompt:
        return None

    endpoint = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    payload_dict = {"prompt": clean_prompt}
    if steps and steps > 0:
        payload_dict["steps"] = min(int(steps), 8)

    payload = json.dumps(payload_dict).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_token}",
        "User-Agent": "TheStoryBookBot/1.0",
    }

    req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            content_type = (resp.headers.get("Content-Type") or "").lower()
            raw = resp.read()

            if "image/" in content_type and raw:
                return raw

            data = json.loads(raw.decode("utf-8"))
            if isinstance(data, dict):
                if data.get("success") is False:
                    print(f"[SCENE_GEN] Cloudflare API returned error: {data.get('errors')}")
                    return None
                result = data.get("result")
                if isinstance(result, dict) and result.get("image"):
                    return base64.b64decode(result["image"])
                if isinstance(data.get("image"), str):
                    return base64.b64decode(data["image"])
    except Exception as err:
        print(f"[SCENE_GEN] Cloudflare Workers AI request failed ({err}).")
    return None


def upload_bytes_to_imgbb(image_bytes, api_key, upload_url=IMGBB_UPLOAD_URL):
    """Uploads raw image bytes to ImgBB API v1 and returns the hosted image URL."""
    if not image_bytes or not api_key or not upload_url:
        return None

    boundary = "----StoryBookImgBBBoundary7MA4YWxkTrZu0gW"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="key"\r\n\r\n{api_key}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image"; filename="scene.jpg"\r\n'
        f"Content-Type: image/jpeg\r\n\r\n"
    ).encode("utf-8") + image_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    headers = {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": "TheStoryBookBot/1.0",
    }

    req = urllib.request.Request(upload_url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            if payload.get("success") and isinstance(payload.get("data"), dict):
                return (
                    payload["data"].get("display_url")
                    or payload["data"].get("url")
                    or ""
                ).strip() or None
            print(f"[SCENE_UPLOAD] ImgBB returned unsuccessful payload: {payload}")
    except Exception as err:
        print(f"[SCENE_UPLOAD] ImgBB upload failed ({err}).")
    return None


def resolve_post_image_url(post_item, fallback_image_url):
    """Generates a custom scene via Cloudflare Workers AI and hosts it on ImgBB."""
    if IMAGE_GEN_MODE == "off":
        return fallback_image_url

    prompt = build_scene_prompt(post_item)
    print(f"[SCENE_GEN] Generating scene via Cloudflare Workers AI for: '{post_item.get('heading', '')}'")
    image_bytes = fetch_cloudflare_image_bytes(
        prompt=prompt,
        account_id=CLOUDFLARE_ACCOUNT_ID,
        api_token=CLOUDFLARE_API_TOKEN,
        model=CLOUDFLARE_IMAGE_MODEL,
        steps=CLOUDFLARE_STEPS,
    )

    if not image_bytes:
        print("[SCENE_GEN] Using fallback cover image.")
        return fallback_image_url

    hosted_url = upload_bytes_to_imgbb(image_bytes, IMGBB_API_KEY, IMGBB_UPLOAD_URL)
    if hosted_url:
        print(f"[SCENE_UPLOAD] Hosted custom scene on ImgBB: {hosted_url}")
        return hosted_url

    print("[SCENE_UPLOAD] Falling back to cover image.")
    return fallback_image_url


def sanitize_tag(raw_tag):
    cleaned = re.sub(r"[^a-z0-9-]", "", str(raw_tag).strip().lower())
    return cleaned[:24]


def slugify(text, max_len=26):
    raw_slug = "".join(ch if ch.isalnum() or ch.isspace() else "" for ch in text.lower())
    return "-".join(raw_slug.split())[:max_len].strip("-")


def normalize_title(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def load_local_used_posts(state_path):
    """Loads locally tracked used post titles/permlinks if available."""
    titles = set()
    permlinks = set()
    if not state_path or not os.path.exists(state_path):
        return titles, permlinks
    try:
        with open(state_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        for t in data.get("titles", []):
            if t:
                titles.add(normalize_title(t))
        for p in data.get("permlinks", []):
            if p:
                permlinks.add(str(p).strip().lower())
    except Exception as err:
        print(f"[STATE] Could not read local state file '{state_path}': {err}")
    return titles, permlinks


def save_local_used_post(state_path, title, permlink):
    """Persists used post title and permlink locally as a secondary anti-repeat guard."""
    if not state_path:
        return
    try:
        existing = {"titles": [], "permlinks": []}
        if os.path.exists(state_path):
            with open(state_path, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)
                if isinstance(loaded, dict):
                    existing["titles"] = list(loaded.get("titles", []))
                    existing["permlinks"] = list(loaded.get("permlinks", []))

        norm_title = normalize_title(title)
        norm_perm = str(permlink).strip().lower()
        if norm_title and norm_title not in existing["titles"]:
            existing["titles"].append(norm_title)
        if norm_perm and norm_perm not in existing["permlinks"]:
            existing["permlinks"].append(norm_perm)

        existing["titles"] = existing["titles"][-500:]
        existing["permlinks"] = existing["permlinks"][-500:]

        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump(existing, fh, indent=2)
    except Exception as err:
        print(f"[STATE] Could not save local state file '{state_path}': {err}")


def get_persona_for_account(account_name):
    """Returns the assigned persona, or deterministically maps any newly added account."""
    if account_name in ACCOUNT_PERSONA_MAP and ACCOUNT_PERSONA_MAP[account_name] in PERSONAS:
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


def get_used_posts_history(accounts, blockchain_instance, limit_per_account=80, state_path=""):
    """Fetches recent titles and permlinks from blockchain history plus optional local state."""
    used_titles, used_permlinks = load_local_used_posts(state_path)
    if blockchain_instance is None:
        return used_titles, used_permlinks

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
    if style == "story_slug_hash":
        prefix = sanitize_tag(tags[0])[:8] if tags else "story"
        slug = slugify(title, max_len=20) or "tale"
        return f"{prefix}-{slug}-{short_hash}"
    slug = slugify(title, max_len=26) or "post"
    return f"{slug}-{short_hash}"


def format_cover_block(image_url, persona_cfg):
    """Renders the post image cleanly framed and centered to match The Story Book theme."""
    accent = persona_cfg.get("accent_color", "#16325B")
    surface = persona_cfg.get("surface_color", "#F7F9FC")
    border = persona_cfg.get("border_color", "#D6DFEC")
    alt_text = persona_cfg.get("display_name", "The Story Book")

    return (
        f'<div align="center" style="background-color:{surface};border:1px solid {border};'
        f'border-radius:8px;padding:12px;margin:0 auto 20px auto;max-width:720px;">'
        f'<img src="{image_url}" alt="{alt_text}" '
        f'style="display:block;width:100%;max-width:680px;height:auto;border-radius:6px;'
        f'border-bottom:3px solid {accent};" />'
        f"</div>"
    )


def format_post_body(post_item, image_url, persona_cfg):
    """Formats the post body with a themed image block and clean editorial spacing."""
    cover_block = format_cover_block(image_url, persona_cfg)
    story_text = post_item["story"].strip()
    return f"{cover_block}\n\n{story_text}"


def build_unique_tags(target_community, post_tags, persona_tag_pool):
    """Builds the community + topic tags for each post (up to 5 total on Steem)."""
    final_tags = []
    community_tag = sanitize_tag(target_community)
    if community_tag:
        final_tags.append(community_tag)

    for raw_t in list(post_tags) + list(persona_tag_pool):
        clean_t = sanitize_tag(raw_t)
        if clean_t and clean_t not in final_tags and len(final_tags) < 5:
            final_tags.append(clean_t)

    return final_tags


def has_valid_external_beneficiary(selected_account, beneficiary_account, beneficiary_weight):
    """Returns True only when a distinct non-empty beneficiary account and positive weight are set."""
    clean_acc = (beneficiary_account or "").strip().lower()
    if not clean_acc:
        return False
    if clean_acc == (selected_account or "").strip().lower():
        return False
    if not isinstance(beneficiary_weight, int) or beneficiary_weight <= 0 or beneficiary_weight > 10000:
        return False
    return True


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
        print(f"[STEP 1/7] Loaded {len(POSTS_POOL)} stories across {len(PERSONAS)} persona(s).")
        print(f"[STEP 2/7] Connecting to Steem RPC nodes ({len(STEEM_NODES)} available)...")

        stm_reader = Steem(node=STEEM_NODES, timeout=15, num_retries=3)
        print(f"[STEEM] Connected to active RPC node: {stm_reader.rpc.url}")

        print(f"[STEP 3/7] Checking RC across {len(ACCOUNTS)} account(s) to build eligible pool...")
        eligible_pool = []

        for acc_name in ACCOUNTS:
            posting_key, expected_secret_name = get_posting_key_for_account(acc_name)
            if not posting_key:
                print(f"[ACCOUNT] Skipping @{acc_name}: missing environment secret '{expected_secret_name}'.")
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

        print(f"[STEP 4/7] Scanning up to {HISTORY_SCAN_LIMIT} recent posts per account to prevent repeats...")
        used_titles, used_permlinks = get_used_posts_history(
            ACCOUNTS,
            stm_reader,
            limit_per_account=HISTORY_SCAN_LIMIT,
            state_path=STATE_FILE_PATH,
        )

        unused_posts = [p for p in POSTS_POOL if not is_post_used(p, used_titles, used_permlinks)]
        if not unused_posts:
            print("[HISTORY] All stories in pool have been used recently; resetting pool.")
            unused_posts = list(POSTS_POOL)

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

                persona_matches = [p for p in unused_posts if p.get("persona") == persona_name]
                pool_to_pick = persona_matches if persona_matches else unused_posts

                selected_post = random.choice(pool_to_pick)
                selected_post = generate_cloudflare_story(
                    fallback_post=selected_post,
                    account_id=CLOUDFLARE_ACCOUNT_ID,
                    api_token=CLOUDFLARE_API_TOKEN,
                    model=CLOUDFLARE_TEXT_MODEL,
                )
                post_title = selected_post["heading"]
                print(
                    f"[POST] Selected: '{post_title}' "
                    f"(Persona pool: {len(pool_to_pick)}, Total unused: {len(unused_posts)})"
                )

                fallback_graphics = list(dict.fromkeys(IMAGE_URL))
                fallback_image = random.choice(fallback_graphics)
                post_image = resolve_post_image_url(selected_post, fallback_image)
                post_body = format_post_body(selected_post, post_image, persona_cfg)

                unique_communities = list(dict.fromkeys(TARGET_COMMUNITIES))
                target_community = random.choice(unique_communities)

                final_tags = build_unique_tags(
                    target_community,
                    selected_post["tags"],
                    persona_cfg["tag_pool"],
                )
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

                if has_valid_external_beneficiary(selected_account, BENEFICIARY_ACCOUNT, BENEFICIARY_WEIGHT):
                    post_kwargs["beneficiaries"] = [
                        {"account": BENEFICIARY_ACCOUNT.strip(), "weight": BENEFICIARY_WEIGHT}
                    ]
                    print(
                        f"[REWARDS] Beneficiary set: {BENEFICIARY_WEIGHT / 100:.2f}% "
                        f"-> @{BENEFICIARY_ACCOUNT.strip()}"
                    )
                else:
                    print(
                        f"[REWARDS] No external beneficiary set; 100% of author rewards "
                        f"go to @{selected_account}."
                    )

                print("[STEP 6/7] Broadcasting post to Steem blockchain...")
                print(f"          Author    : @{selected_account} ({persona_name}, RC: {selected_rc:.2f}%)")
                print(f"          Community : {target_community}")
                print(f"          Permlink  : {post_permlink}")
                print(f"          Tags      : {final_tags}")
                print(f"          Image URL : {post_image}")

                if DRY_RUN:
                    print("[DRY_RUN] Skipping broadcast. Preview of formatted body:")
                    print(post_body)
                else:
                    broadcast_with_retries(stm, post_kwargs, attempts=POST_RETRY_ATTEMPTS)
                    save_local_used_post(STATE_FILE_PATH, post_title, post_permlink)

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
