import base64
import datetime
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
import uuid

from beem import Steem
from beem.account import Account

# =========================================================================
# STEP 0: RUNTIME DELAY BUFFER
# =========================================================================
MIN_DELAY_SECONDS = 0
MAX_DELAY_SECONDS = 0
random_delay_seconds = random.randint(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS)
print("[BOOT] Initializing Multi-Account Steem Publishing Engine (@thestorybook & @cookfood)...")
print(
    f"[DELAY] Sleeping {random_delay_seconds / 60:.1f} minutes "
    f"({random_delay_seconds}s) to stagger execution..."
)
time.sleep(random_delay_seconds)

# =========================================================================
# 1. SHARED PLATFORM & CLOUDFLARE AI CONFIGURATION
# =========================================================================
ACCOUNTS = [
    "thestorybook",
    "cookfood",
]

# Modes: "cloudflare" or "off"
STORY_GEN_MODE = os.getenv("STORYBOOK_STORY_GEN_MODE", "cloudflare").strip().lower()
RECIPE_GEN_MODE = os.getenv("COOKFOOD_RECIPE_GEN_MODE", "cloudflare").strip().lower()
IMAGE_GEN_MODE = os.getenv("BOT_IMAGE_GEN_MODE", os.getenv("STORYBOOK_IMAGE_GEN_MODE", "cloudflare")).strip().lower()

CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
CLOUDFLARE_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
CLOUDFLARE_TEXT_MODEL = os.getenv(
    "CLOUDFLARE_TEXT_MODEL", "@cf/meta/llama-3.1-8b-instruct"
).strip()
CLOUDFLARE_IMAGE_MODEL = os.getenv(
    "CLOUDFLARE_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell"
).strip()
# Slightly higher default steps (6, max 8) for crisp HD image fidelity
CLOUDFLARE_STEPS = int(os.getenv("CLOUDFLARE_STEPS", "6"))

IMGBB_API_KEY = os.getenv("IMGBB_API_KEY", "").strip()
IMGBB_UPLOAD_URL = os.getenv("IMGBB_UPLOAD_URL", "https://api.imgbb.com/1/upload").strip()

# RC & cooldown settings
MIN_RC_THRESHOLD = 90.0
POST_COOLDOWN_MINUTES = 10
POST_COOLDOWN_SECONDS = POST_COOLDOWN_MINUTES * 60

# Optional external beneficiary (leave "" and 0 so 100% stays with the author)
BENEFICIARY_ACCOUNT = ""
BENEFICIARY_WEIGHT = 0  # 10000 = 100.00% on Steem; 0 = no external beneficiary

HISTORY_SCAN_LIMIT = 80
DRY_RUN = True # Set to True to preview formatted output without broadcasting

# Shared local state file (tracks used titles/permlinks per account)
STATE_FILE_PATH = os.getenv("BOT_STATE_FILE", os.getenv("STORYBOOK_STATE_FILE", ".steem_multi_bot_state.json"))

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

# =========================================================================
# 2. INDEPENDENT BOT PROFILES / PERSONAS
# =========================================================================
BOT_PROFILES = {
    "thestorybook": {
        "persona": "storybook_narrator",
        "display_name": "The Story Book",
        "content_type": "story",
        "accent_color": "#16325B",
        "surface_color": "#F7F9FC",
        "border_color": "#D6DFEC",
        "permlink_style": "story_slug_hash",
        "target_communities": [
            "hive-185836",  # WORLD OF XPILAR
        ],
        "tag_pool": ["stories", "fiction", "steemexclusive", "thediarygame", "shortstory", "life"],
        "fallback_cover_images": [
            "https://cdn.steemitimages.com/DQmSH9vqmMFTxBBJYt5Zx16f8RZnci6AcaFcqbT9Med3fpW/1000006257.jpg",
        ],
        "logo_url": "",
    },
    "cookfood": {
        "persona": "cookfood_chef",
        "display_name": "CookFood",
        "content_type": "recipe",
        "accent_color": "#B84A27",
        "secondary_color": "#2E4D36",
        "surface_color": "#FAF6F1",
        "border_color": "#E6D5C3",
        "permlink_style": "recipe_slug_hash",
        "target_communities": [
            "hive-185836",  # WORLD OF XPILAR
        ],
        "tag_pool": ["recipes", "cooking", "food", "steemitironchef"],
        "fallback_cover_images": [
            "https://cdn.steemitimages.com/DQmVSUF7L69eQhwzvJq1xCH1UMtTqVRew8KjqWRYkbJUxMT/1000006299.jpg",
        ],
        "logo_url": "https://cdn.steemitimages.com/DQmcts3QU9D1LjpMy3xg2gtvBqdmMhvr4bZicsENbwnzRhs/1000006298.png",
    },
}

# =========================================================================
# 3. @thestorybook INDEPENDENT CONTENT POOL (REALISTIC SHORT STORIES)
# =========================================================================
STORY_POSTS_POOL = [
    {
        "persona": "storybook_narrator",
        "heading": "The Spare Key Under the Doormat",
        "tags": ["stories"],
        "scene_prompt": "Cozy front porch at dusk, warm porch light, frayed welcome mat, a small brass key resting beside wooden steps, calm neighborhood evening, crisp ultra detailed realistic photography, sharp focus, 8k, no text, no watermark",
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
        "scene_prompt": "Sunlit corner booth in a quiet neighborhood cafe in the morning, two ceramic coffee cups on a wooden table, open notebooks, soft morning light through glass windows, crisp HD editorial photography, no text, no watermark",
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
        "scene_prompt": "City bus stopped at a street stop during late afternoon rush hour, warm golden sunlight, commuters on sidewalk, crisp realistic documentary photo, sharp focus, no text, no logos",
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
        "scene_prompt": "Open worn paperback book on a wooden table with a folded paper ticket tucked between pages, soft natural window light, quiet reading mood, crisp HD realistic photography, no text, no watermark",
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
        "scene_prompt": "Apartment balconies overlooking a quiet courtyard at night with soft warm candlelight and distant city glow, neighbors chatting peacefully, crisp HD evening scene, no text, no watermark",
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
        "scene_prompt": "Small neighborhood auto repair garage with open car hood, tools on a workbench, warm daylight coming through the garage door, honest everyday workshop atmosphere, crisp realistic photo, no text",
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
        "scene_prompt": "Cozy rural living room during a heavy rainstorm at dusk, two steaming mugs of spiced tea on a wooden table, raindrops on windowpane, warm indoor lighting, crisp HD realistic photo, no text",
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
        "scene_prompt": "Quiet desk at evening with a smartphone resting beside a ceramic mug and a notebook, soft lamp light, reflective calm mood, crisp HD realistic photography, no text",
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

# =========================================================================
# 4. @cookfood INDEPENDENT CONTENT POOL (DETAILED RECIPES & FALLBACKS)
# =========================================================================
RECIPE_POSTS_POOL = [
    {
        "persona": "cookfood_chef",
        "heading": "Creamy Garlic Butter Herb Chicken Skillet",
        "tags": ["recipes", "cooking", "chicken"],
        "prep_time": "15 mins",
        "cook_time": "25 mins",
        "servings": "4 servings",
        "difficulty": "Easy",
        "intro": (
            "This one pan garlic butter herb chicken hits that sweet spot between weeknight simplicity "
            "and dinner party comfort. Pan searing the chicken builds a deep golden crust, while the "
            "warm cream sauce picks up every bit of roasted garlic, thyme, and lemon brightness from "
            "the bottom of the skillet."
        ),
        "ingredients": [
            "4 boneless skinless chicken breasts (about 680 g / 1.5 lb), patted dry",
            "1 teaspoon kosher salt, divided",
            "1/2 teaspoon freshly cracked black pepper",
            "1 teaspoon sweet paprika",
            "2 tablespoons olive oil",
            "3 tablespoons unsalted butter",
            "5 cloves garlic, finely minced",
            "1/2 cup low sodium chicken broth",
            "3/4 cup heavy cream (room temperature)",
            "1/2 cup freshly grated Parmesan cheese",
            "1 tablespoon fresh lemon juice",
            "1 tablespoon fresh thyme leaves plus chopped flat leaf parsley for garnish",
        ],
        "instructions": [
            "Season the dry chicken breasts evenly on both sides with 3/4 teaspoon salt, black pepper, and sweet paprika. Letting them sit for five minutes at room temperature helps them sear evenly.",
            "Heat the olive oil in a large heavy skillet over medium high heat until shimmering. Lay the chicken in a single layer without crowding and sear undisturbed for 5 to 6 minutes per side until deeply golden brown and cooked through (165 F / 74 C). Transfer to a warm plate.",
            "Lower the heat to medium and melt the butter in the same skillet. Add the minced garlic and stir continuously for 45 to 60 seconds until fragrant and pale golden, taking care not to brown it.",
            "Pour in the chicken broth to deglaze the pan, scraping up the flavorful browned bits from the bottom with a wooden spoon. Simmer briskly for 2 to 3 minutes until reduced by about half.",
            "Reduce the heat to low, stir in the room temperature heavy cream, remaining 1/4 teaspoon salt, and fresh thyme leaves. Simmer gently for 2 minutes until the sauce begins to coat the back of a spoon.",
            "Turn off the heat and whisk in the grated Parmesan cheese until completely smooth. Finish with fresh lemon juice and taste to adjust seasoning.",
            "Return the seared chicken and any resting juices back into the skillet, spooning the velvety sauce generously over each piece. Scatter fresh chopped parsley across the top and serve warm with mashed potatoes, steamed rice, or crusty bread.",
        ],
        "chef_tips": (
            "If your chicken breasts are very thick, slice them horizontally into cutlets so they "
            "cook evenly without drying out. Always take the pan off high heat before adding the "
            "cream and Parmesan so the sauce stays silky and never separates."
        ),
        "serving_suggestion": (
            "Serve alongside roasted garlic green beans or buttery linguine to soak up the extra "
            "herb butter sauce."
        ),
        "scene_prompt": (
            "Ultra sharp HD food photography of creamy garlic butter herb chicken breasts in a cast iron skillet, "
            "rich golden sear, velvety cream sauce with fresh thyme and parsley leaves, lemon wedges beside the pan, "
            "rustic wooden chef table, natural directional window light, magazine editorial style, no text, no watermark"
        ),
    },
    {
        "persona": "cookfood_chef",
        "heading": "Smoky Coconut Lentil and Spinach Curry",
        "tags": ["recipes", "vegan", "curry"],
        "prep_time": "10 mins",
        "cook_time": "30 mins",
        "servings": "4 servings",
        "difficulty": "Easy",
        "intro": (
            "Rich, warming, and naturally plant based, this coconut lentil curry comes together with "
            "simple pantry spices and fresh spinach. Slow simmering lets the red lentils melt into "
            "a thick, comforting gravy that tastes even better the next day."
        ),
        "ingredients": [
            "1 tablespoon coconut oil or neutral cooking oil",
            "1 large yellow onion, finely diced",
            "4 cloves garlic, minced",
            "1 tablespoon freshly grated ginger",
            "2 teaspoons curry powder",
            "1 teaspoon ground cumin",
            "1/2 teaspoon ground turmeric",
            "1/2 teaspoon smoked paprika",
            "1 cup dried red lentils, rinsed thoroughly until water runs clear",
            "1 can (400 ml / 13.5 oz) full fat coconut milk",
            "2 cups vegetable broth",
            "1 can (400 g / 14 oz) crushed or diced tomatoes",
            "3 cups fresh baby spinach leaves",
            "1 teaspoon sea salt, plus more to taste",
            "Juice of 1/2 fresh lime and chopped cilantro for serving",
        ],
        "instructions": [
            "Warm the coconut oil in a heavy Dutch oven or deep pot over medium heat. Add the diced onion with a pinch of salt and cook for 6 to 8 minutes until soft, translucent, and lightly golden at the edges.",
            "Stir in the minced garlic and grated ginger, cooking for 1 minute until aromatic. Add the curry powder, cumin, turmeric, and smoked paprika, toasting the spices for 30 seconds while stirring constantly.",
            "Pour in the rinsed red lentils, crushed tomatoes, coconut milk, and vegetable broth. Stir well to lift any toasted spices from the bottom of the pot and bring the mixture to a gentle boil.",
            "Reduce the heat to low, cover loosely with a lid, and simmer for 20 to 25 minutes, stirring every 5 minutes so the lentils do not stick. The lentils should be completely tender and the curry thick and velvety.",
            "Stir in the fresh baby spinach a handful at a time until wilted into the warm sauce, about 2 minutes. Season with salt and finish with fresh lime juice right before serving.",
            "Ladle into warmed bowls and garnish with fresh cilantro. Serve steaming hot over fluffy basmati rice or warm flatbread.",
        ],
        "chef_tips": (
            "If the curry thickens too much as it stands, stir in a splash of warm broth or water "
            "right before serving to loosen it back to your preferred consistency."
        ),
        "serving_suggestion": (
            "Pair with garlic naan, cucumber yogurt dip, or steamed jasmine rice for a balanced dinner."
        ),
        "scene_prompt": (
            "Crisp high definition editorial food photography of smoky coconut red lentil and spinach curry "
            "in a handcrafted ceramic bowl, vibrant golden orange sauce swirled with coconut cream, "
            "fresh cilantro garnish, lime wedge, rustic linen napkin on dark wooden chef table, natural daylight, no text, no watermark"
        ),
    },
    {
        "persona": "cookfood_chef",
        "heading": "Pan Seared Honey Lemon Salmon With Crispy Asparagus",
        "tags": ["recipes", "seafood", "healthy"],
        "prep_time": "10 mins",
        "cook_time": "15 mins",
        "servings": "2 servings",
        "difficulty": "Easy",
        "intro": (
            "Crisp golden edges meet flaky, tender salmon in a glossy honey lemon glaze that comes "
            "together in under half an hour. Cooking the asparagus right in the same pan saves on "
            "cleanup and infuses every spear with bright citrus and roasted garlic."
        ),
        "ingredients": [
            "2 salmon fillets (about 170 g / 6 oz each), skin on and patted completely dry",
            "1/2 teaspoon salt and 1/4 teaspoon freshly cracked black pepper",
            "1 tablespoon olive oil",
            "1 bunch fresh asparagus, woody ends trimmed",
            "2 tablespoons unsalted butter",
            "3 cloves garlic, minced",
            "2 tablespoons pure honey",
            "2 tablespoons freshly squeezed lemon juice",
            "1 teaspoon lemon zest",
            "1 tablespoon finely chopped fresh dill",
        ],
        "instructions": [
            "Pat the salmon fillets thoroughly dry with paper towels so the skin crisps cleanly instead of steaming. Season all over with salt and black pepper.",
            "Heat the olive oil in a large nonstick or stainless steel skillet over medium high heat. Place the salmon skin side down, pressing gently with a spatula for 10 seconds to prevent curling. Sear undisturbed for 4 to 5 minutes until the skin is deeply crisp and golden.",
            "Flip the salmon carefully and cook for 2 minutes on the flesh side until just opaque and tender inside. Transfer to a plate and tent loosely with foil.",
            "Add the trimmed asparagus to the same skillet with a tiny pinch of salt and saute for 3 to 4 minutes until crisp tender with light charred spots. Push them to one side of the pan.",
            "Lower the heat to medium, melt the butter in the empty space, and cook the minced garlic for 30 seconds. Whisk in the honey, lemon juice, and lemon zest, simmering for 1 minute until glossy and slightly thickened.",
            "Nestle the salmon fillets back into the skillet just long enough to spoon the warm honey lemon glaze over the top. Scatter fresh dill across the dish and serve immediately.",
        ],
        "chef_tips": (
            "Take the salmon out of the fridge 15 minutes before cooking so it sears evenly without "
            "overcooking the outside while the center warms up."
        ),
        "serving_suggestion": (
            "Serve alongside lemon herb quinoa, wild rice pilaf, or roasted baby potatoes."
        ),
        "scene_prompt": (
            "Ultra crisp HD food photography of pan seared honey lemon salmon fillet with glossy citrus glaze, "
            "golden crispy skin, vibrant green roasted asparagus spears, fresh dill sprigs, charred lemon slice "
            "on a matte stoneware plate, warm natural kitchen lighting, chef table background, no text, no watermark"
        ),
    },
    {
        "persona": "cookfood_chef",
        "heading": "Classic Beef Stir Fry With Crisp Bell Peppers",
        "tags": ["recipes", "beef", "quickmeal"],
        "prep_time": "15 mins",
        "cook_time": "12 mins",
        "servings": "4 servings",
        "difficulty": "Medium",
        "intro": (
            "Better than takeout and ready in less than thirty minutes, this savory beef stir fry "
            "pairs tender thinly sliced flank steak with sweet bell peppers, ginger, and a glossy "
            "soy sesame glaze that clings to every bite."
        ),
        "ingredients": [
            "450 g (1 lb) flank steak or sirloin, thinly sliced against the grain",
            "1 tablespoon cornstarch",
            "2 tablespoons neutral oil (avocado or vegetable), divided",
            "1 red bell pepper, sliced into strips",
            "1 yellow bell pepper, sliced into strips",
            "1 medium red onion, cut into wedges",
            "3 cloves garlic, minced",
            "1 tablespoon fresh ginger, finely grated",
            "1/4 cup low sodium soy sauce",
            "2 tablespoons oyster sauce",
            "1 tablespoon brown sugar or honey",
            "1 teaspoon toasted sesame oil",
            "1/3 cup beef broth or water",
            "2 green onions, thinly sliced, plus toasted sesame seeds for garnish",
        ],
        "instructions": [
            "Toss the thinly sliced beef with the cornstarch in a bowl until lightly and evenly coated. This creates a velvety crust and helps thicken the glossy sauce later.",
            "In a small bowl, whisk together the soy sauce, oyster sauce, brown sugar, toasted sesame oil, and beef broth. Set aside near the stove so everything moves smoothly.",
            "Heat 1 tablespoon of neutral oil in a large wok or skillet over high heat until just smoking. Add the beef in a single layer and sear undisturbed for 1 minute, then stir fry for 1 to 2 minutes until browned at the edges. Transfer immediately to a plate.",
            "Add the remaining 1 tablespoon of oil to the pan. Toss in the bell peppers and red onion and stir fry over high heat for 2 to 3 minutes until crisp tender with vibrant color.",
            "Stir in the minced garlic and grated ginger for 30 seconds until fragrant. Return the seared beef and any juices to the wok and pour the prepared sauce around the edges.",
            "Toss everything briskly for 1 to 2 minutes until the sauce bubbles, turns glossy, and coats every slice of beef and pepper. Top with sliced green onions and sesame seeds, then serve hot.",
        ],
        "chef_tips": (
            "Freeze the steak for 15 minutes before slicing—it firms up just enough to let you cut "
            "paper thin strips effortlessly against the grain for ultra tender results."
        ),
        "serving_suggestion": (
            "Spoon over steaming jasmine rice or toss with fresh cooked udon noodles."
        ),
        "scene_prompt": (
            "Ultra sharp HD culinary photography of glossy beef and bell pepper stir fry in a hot dark wok, "
            "tender browned beef strips, vibrant red and yellow bell peppers, green onions, toasted sesame seeds, "
            "light rising steam, warm rustic kitchen lighting, no text, no watermark"
        ),
    },
    {
        "persona": "cookfood_chef",
        "heading": "Rustic Roasted Tomato and Fresh Basil Soup",
        "tags": ["recipes", "soup", "comfortfood"],
        "prep_time": "10 mins",
        "cook_time": "45 mins",
        "servings": "4 servings",
        "difficulty": "Easy",
        "intro": (
            "Roasting ripe tomatoes, sweet onions, and whole garlic cloves in olive oil concentrates "
            "their natural sugars into a rich, sunlit soup that tastes leagues ahead of anything "
            "from a can. Finish with fresh basil and a swirl of cream for pure comfort."
        ),
        "ingredients": [
            "1.1 kg (2.5 lb) ripe Roma or vine tomatoes, halved lengthwise",
            "1 large yellow onion, cut into thick wedges",
            "1 whole head of garlic, top sliced off to expose cloves",
            "3 tablespoons extra virgin olive oil",
            "1 teaspoon sea salt and 1/2 teaspoon black pepper",
            "1 teaspoon dried oregano",
            "2 cups low sodium vegetable or chicken broth",
            "1/2 cup tightly packed fresh basil leaves",
            "1/4 cup heavy cream or coconut milk (optional)",
            "1 tablespoon balsamic vinegar",
        ],
        "instructions": [
            "Preheat the oven to 400 F (200 C) and line a large rimmed baking sheet with parchment paper.",
            "Arrange the halved tomatoes cut side up and scatter the onion wedges around them. Place the exposed garlic bulb on a small square of foil, drizzle with 1 teaspoon olive oil, and wrap loosely.",
            "Drizzle the remaining olive oil evenly over the tomatoes and onions, then season generously with salt, black pepper, and dried oregano.",
            "Roast for 40 to 45 minutes until the tomatoes are caramelized around the edges, collapsed, and deeply fragrant.",
            "Transfer the roasted tomatoes, onions, and all pan juices into a large pot. Squeeze the soft roasted garlic cloves straight out of their skins into the pot.",
            "Pour in the broth and add the fresh basil leaves. Use an immersion blender (or work in batches in a countertop blender) to puree until velvety smooth.",
            "Simmer gently over low heat for 5 minutes. Stir in the balsamic vinegar and heavy cream if using, adjust seasoning to taste, and serve hot with warm toasted bread.",
        ],
        "chef_tips": (
            "A small splash of balsamic vinegar right at the end wakes up the roasted tomato "
            "sweetness and gives the soup balanced restaurant level depth."
        ),
        "serving_suggestion": (
            "Serve alongside a golden crisp grilled cheese sandwich or garlic olive oil sourdough toast."
        ),
        "scene_prompt": (
            "Crisp high definition food photography of velvety roasted tomato basil soup in a rustic ceramic bowl, "
            "delicate swirl of cream on top, fresh green basil leaves, cracked black pepper, slice of toasted sourdough "
            "bread beside the bowl, wooden chef table, soft natural morning light, no text, no watermark"
        ),
    },
    {
        "persona": "cookfood_chef",
        "heading": "Crispy Herb Roasted Breakfast Potatoes",
        "tags": ["recipes", "breakfast", "sides"],
        "prep_time": "10 mins",
        "cook_time": "35 mins",
        "servings": "4 servings",
        "difficulty": "Easy",
        "intro": (
            "Crunchy golden exteriors and fluffy centers make these herb roasted potatoes the star "
            "of any weekend brunch. A quick toss with garlic, rosemary, smoked paprika, and hot "
            "oven air gives them irresistible texture without deep frying."
        ),
        "ingredients": [
            "900 g (2 lb) baby Yukon Gold potatoes, washed and cut into even 1 inch cubes",
            "3 tablespoons extra virgin olive oil",
            "1 teaspoon kosher salt",
            "1/2 teaspoon black pepper",
            "1 teaspoon garlic powder",
            "1 teaspoon smoked paprika",
            "1 tablespoon finely chopped fresh rosemary",
            "2 tablespoons chopped fresh parsley for garnish",
        ],
        "instructions": [
            "Preheat the oven to 425 F (220 C). Place an empty rimmed metal baking sheet inside the oven while it heats so the potatoes start sizzling on contact.",
            "Pat the cut potatoes very dry using a clean kitchen towel. Excess moisture creates steam and keeps them from crisping.",
            "In a large bowl, toss the potatoes with olive oil, kosher salt, black pepper, garlic powder, smoked paprika, and chopped rosemary until every cube is evenly glistening.",
            "Carefully pull out the hot baking sheet, spread the potatoes in a single spaced layer without overlapping, and return to the oven.",
            "Roast for 20 minutes undisturbed so a firm crust forms underneath, then flip once with a thin metal spatula and roast another 12 to 15 minutes until deeply golden brown and crisp on all sides.",
            "Shower with fresh chopped parsley and flaky salt right off the tray and serve immediately while crunchy.",
        ],
        "chef_tips": (
            "Avoid crowding the pan—if the potatoes touch too closely, use two trays so hot air "
            "circulates freely around every edge."
        ),
        "serving_suggestion": (
            "Enjoy with soft scrambled eggs, sliced avocado, or alongside grilled steak for dinner."
        ),
        "scene_prompt": (
            "Ultra sharp HD food photography of crispy golden herb roasted baby potatoes on a rustic wooden serving board, "
            "flecked with fresh rosemary, chopped parsley, and flaky sea salt, warm sunlight across chef table, "
            "editorial food magazine style, no text, no watermark"
        ),
    },
]

# =========================================================================
# 5. INDEPENDENT AI TEXT GENERATORS (STORIES & RECIPES)
# =========================================================================
def clean_plain_text(text, strip_hyphens=True):
    """Normalizes AI output and removes stray markdown symbols."""
    cleaned = str(text or "")
    if strip_hyphens:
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
    """Generates a fresh realistic short story for @thestorybook via Cloudflare Workers AI."""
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
        "scene_prompt must describe a crisp, realistic HD editorial photograph for the story with NO text or watermarks."
    )
    user_prompt = (
        f"Write a new short story inspired by the everyday situation in '{seed_theme}'. "
        f"Make the plot and details fresh and realistic."
    )

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_token}",
        "User-Agent": "SteemMultiBot/2.0",
    }

    for attempt in range(2):
        payload = json.dumps({
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": 420,
            "temperature": 0.85,
        }).encode("utf-8")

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
                    raise ValueError("Cloudflare response did not contain a JSON object")
                parsed = json.loads(text[start:end + 1])

            if not isinstance(parsed, dict):
                raise ValueError("Cloudflare story response was not a JSON object")

            heading = clean_plain_text(parsed.get("heading", ""), strip_hyphens=True)
            story = clean_plain_text(parsed.get("story", ""), strip_hyphens=True)
            scene_prompt = str(parsed.get("scene_prompt", "")).strip()

            if len(heading) >= 4 and len(story) >= 60:
                print(f"[STORY_GEN] Generated fresh story via Cloudflare AI: '{heading}'")
                return {
                    "persona": "storybook_narrator",
                    "heading": heading,
                    "tags": [tag_choice],
                    "story": story,
                    "scene_prompt": scene_prompt or (
                        f"Realistic everyday scene inspired by '{heading}', natural lighting, "
                        "crisp HD photography, sharp focus, no text, no watermark"
                    ),
                }

            raise ValueError("Cloudflare story output was too short")
        except (json.JSONDecodeError, ValueError) as err:
            if attempt == 0:
                print(f"[STORY_GEN] Invalid Cloudflare story output ({err}); retrying once.")
                continue
            print(f"[STORY_GEN] Cloudflare story generation failed ({err}); using fallback story.")
            return fallback_post
        except Exception as err:
            print(f"[STORY_GEN] Cloudflare story generation failed ({err}); using fallback story.")
            return fallback_post

    return fallback_post


def generate_cloudflare_recipe(
    fallback_recipe,
    account_id="",
    api_token="",
    model="@cf/meta/llama-3.1-8b-instruct",
):
    """Generates a detailed, natural, well-structured recipe for @cookfood via Cloudflare Workers AI."""
    if RECIPE_GEN_MODE == "off" or not account_id or not api_token:
        return fallback_recipe

    seed_dish = fallback_recipe.get("heading", "a comforting homemade meal")
    tag_choice = (fallback_recipe.get("tags") or ["recipes"])[0]
    endpoint = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"

    system_prompt = (
        "You are an experienced home chef writing detailed, natural, appetizing recipes for a culinary blog called CookFood. "
        "Write warmly and practically like a real cook sharing a tested favorite—not a short story, and no robotic filler. "
        "Strict rules: NO emojis, NO markdown asterisks or hashes inside values. "
        "Return ONLY valid JSON with these exact keys: "
        "heading (string), intro (string, 2 to 3 appetizing sentences), prep_time (string), cook_time (string), "
        "servings (string), difficulty (Easy/Medium/Hard), "
        "ingredients (array of 8 to 14 specific strings with exact measurements), "
        "instructions (array of 5 to 8 detailed step-by-step strings with heat levels and timing cues), "
        "chef_tips (string, 1 to 2 practical kitchen tips), "
        "serving_suggestion (string, 1 sentence), "
        "scene_prompt (string describing a crisp, ultra detailed HD food photograph of the finished dish on a chef table with NO text, NO labels, NO watermarks)."
    )
    user_prompt = (
        f"Create a fresh, delicious, original recipe inspired by the style or comfort level of '{seed_dish}'. "
        f"Make sure it is a different dish or clear variation with complete measurements and thorough cooking steps."
    )

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_token}",
        "User-Agent": "SteemMultiBot/2.0",
    }

    for attempt in range(2):
        payload = json.dumps({
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": 900,
            "temperature": 0.8,
        }).encode("utf-8")

        req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            if raw.get("success") is False:
                print(f"[RECIPE_GEN] Cloudflare text error: {raw.get('errors')}")
                return fallback_recipe

            result = raw.get("result") or {}
            content = result.get("response") or ""
            if isinstance(content, dict):
                parsed = content
            else:
                text = str(content).strip()
                start = text.find("{")
                end = text.rfind("}")
                if start == -1 or end == -1:
                    raise ValueError("Cloudflare response did not contain a JSON object")
                parsed = json.loads(text[start:end + 1])

            if not isinstance(parsed, dict):
                raise ValueError("Cloudflare recipe response was not a JSON object")

            raw_ingredients = parsed.get("ingredients") or []
            raw_instructions = parsed.get("instructions") or []
            if not isinstance(raw_ingredients, list) or not isinstance(raw_instructions, list):
                raise ValueError("Cloudflare recipe ingredients and instructions must be arrays")

            heading = clean_plain_text(parsed.get("heading", ""), strip_hyphens=False)
            intro = clean_plain_text(parsed.get("intro", ""), strip_hyphens=False)
            ingredients = [
                clean_plain_text(i, strip_hyphens=False)
                for i in raw_ingredients
                if str(i).strip()
            ]
            instructions = [
                clean_plain_text(s, strip_hyphens=False)
                for s in raw_instructions
                if str(s).strip()
            ]
            chef_tips = clean_plain_text(parsed.get("chef_tips", ""), strip_hyphens=False)
            serving_suggestion = clean_plain_text(parsed.get("serving_suggestion", ""), strip_hyphens=False)
            prep_time = clean_plain_text(parsed.get("prep_time", "15 mins"), strip_hyphens=False)
            cook_time = clean_plain_text(parsed.get("cook_time", "25 mins"), strip_hyphens=False)
            servings = clean_plain_text(parsed.get("servings", "4 servings"), strip_hyphens=False)
            difficulty = clean_plain_text(parsed.get("difficulty", "Easy"), strip_hyphens=False)
            scene_prompt = str(parsed.get("scene_prompt", "")).strip()

            if len(heading) >= 4 and len(ingredients) >= 5 and len(instructions) >= 4:
                print(f"[RECIPE_GEN] Generated fresh recipe via Cloudflare AI: '{heading}'")
                return {
                    "persona": "cookfood_chef",
                    "heading": heading,
                    "tags": [tag_choice, "cooking", "thediarygame", "steemexclusive"],
                    "intro": intro,
                    "prep_time": prep_time,
                    "cook_time": cook_time,
                    "servings": servings,
                    "difficulty": difficulty,
                    "ingredients": ingredients,
                    "instructions": instructions,
                    "chef_tips": chef_tips,
                    "serving_suggestion": serving_suggestion,
                    "scene_prompt": scene_prompt or (
                        f"Crisp ultra detailed HD food photography of {heading} plated on stoneware, "
                        "rustic chef table, natural daylight, appetizing styling, no text, no watermark"
                    ),
                }

            raise ValueError("Cloudflare recipe output was incomplete")
        except (json.JSONDecodeError, ValueError) as err:
            if attempt == 0:
                print(f"[RECIPE_GEN] Invalid Cloudflare recipe output ({err}); retrying once.")
                continue
            print(f"[RECIPE_GEN] Cloudflare recipe generation failed ({err}); using fallback recipe.")
            return fallback_recipe
        except Exception as err:
            print(f"[RECIPE_GEN] Cloudflare recipe generation failed ({err}); using fallback recipe.")
            return fallback_recipe

    return fallback_recipe


# =========================================================================
# 6. CRISP HD CLOUDFLARE IMAGE GENERATION & IMGBB HOSTING
# =========================================================================
def build_hd_scene_prompt(post_item, content_type):
    """Builds a crisp, HD, strictly text-free prompt tailored to stories or recipes."""
    base_prompt = (post_item.get("scene_prompt") or "").strip()
    if not base_prompt:
        title = post_item.get("heading", "").strip()
        if content_type == "recipe":
            base_prompt = (
                f"Editorial food photography of {title} freshly plated on a ceramic dish resting on a "
                f"rustic wooden chef table, natural daylight, garnish and fresh ingredients nearby"
            )
        else:
            excerpt = post_item.get("story", "").strip()[:200]
            base_prompt = f"Realistic everyday scene inspired by '{title}'. {excerpt}."

    hd_guardrails = (
        "crisp ultra HD high resolution photography, sharp focus, rich natural colors, "
        "professional lighting, shallow depth of field, clean composition, "
        "strictly no text, no words, no letters, no labels, no logos, no watermarks"
    )
    return f"{base_prompt}. {hd_guardrails}"


def fetch_cloudflare_image_bytes(
    prompt,
    account_id="",
    api_token="",
    model="@cf/black-forest-labs/flux-1-schnell",
    steps=6,
):
    """Calls Cloudflare Workers AI REST API and decodes returned image bytes."""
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
        "User-Agent": "SteemMultiBot/2.0",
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
    """Uploads image bytes to ImgBB API v1 using base64 and returns the hosted image URL."""
    if not image_bytes or not api_key or not upload_url:
        if not api_key:
            print("[SCENE_UPLOAD] Missing IMGBB_API_KEY secret.")
        return None

    # Cloudflare flux-1-schnell often returns PNG bytes even if headers vary;
    # sending base64 string in multipart form avoids binary/content-type mismatches.
    b64_image = base64.b64encode(image_bytes).decode("ascii")
    boundary = "----SteemBotImgBBBoundary7MA4YWxkTrZu0gW"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="key"\r\n\r\n{api_key}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image"\r\n\r\n{b64_image}\r\n'
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    headers = {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": "SteemMultiBot/2.0",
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
    except urllib.error.HTTPError as http_err:
        err_body = ""
        try:
            err_body = http_err.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        print(f"[SCENE_UPLOAD] ImgBB upload failed ({http_err}): {err_body}")
    except Exception as err:
        print(f"[SCENE_UPLOAD] ImgBB upload failed ({err}).")
    return None


FREEIMAGE_API_KEY = os.getenv("FREEIMAGE_API_KEY", "").strip()
FREEIMAGE_UPLOAD_URL = os.getenv("FREEIMAGE_UPLOAD_URL", "https://freeimage.host/api/1/upload").strip()


def upload_bytes_to_freeimage(image_bytes, api_key, upload_url=FREEIMAGE_UPLOAD_URL):
    """Backup image host via Freeimage.host API v1 when ImgBB is down or rejects upload."""
    if not image_bytes or not api_key or not upload_url:
        return None

    b64_image = base64.b64encode(image_bytes).decode("ascii")
    boundary = "----SteemBotFreeImageBoundary9XK2LpQwErTy"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="key"\r\n\r\n{api_key}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="action"\r\n\r\nupload\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="source"\r\n\r\n{b64_image}\r\n'
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="format"\r\n\r\njson\r\n'
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    headers = {
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "User-Agent": "SteemMultiBot/2.0",
    }

    req = urllib.request.Request(upload_url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            img_obj = payload.get("image") if isinstance(payload, dict) else None
            if isinstance(img_obj, dict):
                url = (img_obj.get("url") or img_obj.get("display_url") or "").strip()
                if url:
                    return url
            print(f"[SCENE_UPLOAD] Freeimage returned unsuccessful payload: {payload}")
    except Exception as err:
        print(f"[SCENE_UPLOAD] Freeimage upload failed ({err}).")
    return None


def resolve_post_image_url(post_item, fallback_image_url, content_type):
    """Generates a crisp HD scene via Cloudflare Workers AI and hosts it on ImgBB (with backup host)."""
    if IMAGE_GEN_MODE == "off":
        return fallback_image_url

    prompt = build_hd_scene_prompt(post_item, content_type)
    print(
        f"[SCENE_GEN] Generating HD {content_type} image via Cloudflare Workers AI "
        f"for: '{post_item.get('heading', '')}'"
    )
    image_bytes = fetch_cloudflare_image_bytes(
        prompt=prompt,
        account_id=CLOUDFLARE_ACCOUNT_ID,
        api_token=CLOUDFLARE_API_TOKEN,
        model=CLOUDFLARE_IMAGE_MODEL,
        steps=CLOUDFLARE_STEPS,
    )

    if not image_bytes:
        print("[SCENE_GEN] Using account fallback cover image.")
        return fallback_image_url

    hosted_url = upload_bytes_to_imgbb(image_bytes, IMGBB_API_KEY, IMGBB_UPLOAD_URL)
    if hosted_url:
        print(f"[SCENE_UPLOAD] Hosted crisp HD image on ImgBB: {hosted_url}")
        return hosted_url

    if FREEIMAGE_API_KEY:
        print("[SCENE_UPLOAD] Trying backup host (Freeimage.host)...")
        backup_url = upload_bytes_to_freeimage(image_bytes, FREEIMAGE_API_KEY, FREEIMAGE_UPLOAD_URL)
        if backup_url:
            print(f"[SCENE_UPLOAD] Hosted crisp HD image on Freeimage.host: {backup_url}")
            return backup_url

    print("[SCENE_UPLOAD] Falling back to account cover image.")
    return fallback_image_url


# =========================================================================
# 7. DISTINCT PROFESSIONAL HTML/MARKDOWN FORMATTERS
# =========================================================================
def format_story_post_body(post_item, image_url, profile_cfg):
    """Editorial literary layout for @thestorybook with metadata, pacing, and attribution."""
    accent = profile_cfg.get("accent_color", "#16325B")
    surface = profile_cfg.get("surface_color", "#F7F9FC")
    border = profile_cfg.get("border_color", "#D6DFEC")
    display_name = profile_cfg.get("display_name", "The Story Book")

    raw_story = post_item["story"].strip()
    tags = post_item.get("tags") or ["stories"]
    genre_label = sanitize_tag(tags[0]).upper() or "STORY"

    # Estimate reading time (~200 words per minute, minimum 1 min)
    word_count = len(raw_story.split())
    read_mins = max(1, round(word_count / 200))

    # Split story into readable 2-sentence paragraphs while keeping all sentences together
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", raw_story) if s.strip()]
    paragraphs = [
        " ".join(sentences[i : i + 2])
        for i in range(0, len(sentences), 2)
    ]
    formatted_paragraphs = "\n\n".join(paragraphs)

    parts = [
        f'<div align="center" style="background-color:{surface};border:1px solid {border};border-radius:10px;padding:12px;margin:0 auto 16px auto;max-width:740px;">',
        f'<img src="{image_url}" alt="{display_name}" style="display:block;width:100%;max-width:700px;height:auto;border-radius:8px;border-bottom:4px solid {accent};" />',
        f"</div>",
        "",
        f'<div align="center" style="margin:0 auto 18px auto;">',
        f'<sub><b>{genre_label}</b>  •  {read_mins} MIN READ</sub>',
        f"</div>",
        "",
        "---",
        "",
        formatted_paragraphs,
        "",
        "---",
        "",
        f'<div align="center" style="padding:14px 10px 4px 10px;margin-top:16px;border-top:2px solid {border};">',
        f"<br /><sub>Layout provided by Steemit Enhancer hommage by ayogom</sub>",
        f"</div>",
    ]

    return "\n".join(parts).strip()


def format_recipe_post_body(recipe, image_url, profile_cfg):
    """Stylish culinary editorial HTML/Markdown layout for @cookfood with mandatory bottom logo."""
    accent = profile_cfg.get("accent_color", "#B84A27")
    secondary = profile_cfg.get("secondary_color", "#2E4D36")
    surface = profile_cfg.get("surface_color", "#FAF6F1")
    border = profile_cfg.get("border_color", "#E6D5C3")
    logo_url = profile_cfg.get("logo_url", "")
    title = recipe.get("heading", "Homemade Recipe")

    prep_time = recipe.get("prep_time", "15 mins")
    cook_time = recipe.get("cook_time", "25 mins")
    servings = recipe.get("servings", "4 servings")
    difficulty = recipe.get("difficulty", "Easy")
    intro = recipe.get("intro", "").strip()
    ingredients = recipe.get("ingredients", [])
    instructions = recipe.get("instructions", [])
    chef_tips = recipe.get("chef_tips", "").strip()
    serving_suggestion = recipe.get("serving_suggestion", "").strip()

    ingredients_md = "\n".join(f"- {item}" for item in ingredients)
    steps_md = "\n".join(
        f"**Step {idx}.** {step}\n" for idx, step in enumerate(instructions, start=1)
    )

    parts = [
        f'<div align="center" style="background-color:{surface};border:1px solid {border};border-radius:10px;padding:12px;margin:0 auto 18px auto;max-width:740px;">',
        f'<img src="{image_url}" alt="{title}" style="display:block;width:100%;max-width:700px;height:auto;border-radius:8px;border-bottom:4px solid {accent};" />',
        f"</div>",
        "",
        f"<table><tr><th>Prep Time</th><th>Cook Time</th><th>Servings</th><th>Difficulty</th></tr>"
        f"<tr><td>{prep_time}</td><td>{cook_time}</td><td>{servings}</td><td>{difficulty}</td></tr></table>",
        "",
        intro,
        "",
        "---",
        "",
        f"### Ingredients",
        "",
        ingredients_md,
        "",
        "---",
        "",
        f"### Step-by-Step Instructions",
        "",
        steps_md.strip(),
        "",
    ]

    if chef_tips:
        parts.extend([
            "---",
            "",
            f"> **Chef's Tip:** {chef_tips}",
            "",
        ])

    if serving_suggestion:
        parts.extend([
            f"**Serving Suggestion:** {serving_suggestion}",
            "",
        ])

    # Mandatory CookFood brand logo footer at the end of every recipe post
    if logo_url:
        parts.extend([
            "---",
            "",
            f'<div align="center" style="padding:14px 10px 4px 10px;margin-top:16px;border-top:2px solid {border};">',
            f'<img src="{logo_url}" alt="CookFood Chef Logo" width="96" style="width:96px;max-width:96px;height:auto;border-radius:50%;border:2px solid {secondary};padding:4px;background-color:{surface};" />',
            f"<br /><sub><b>CookFood</b>; Fresh, tested homemade recipes made simple.</sub>",
            f"<br /><sub>Layout provided by Steemit Enhancer hommage by ayogom</sub>",
            f"</div>",
        ])

    return "\n".join(parts).strip()


# =========================================================================
# 8. HELPERS, STATE TRACKING & STEEM BROADCAST
# =========================================================================
def sanitize_tag(raw_tag):
    cleaned = re.sub(r"[^a-z0-9-]", "", str(raw_tag).strip().lower())
    return cleaned[:24]


def slugify(text, max_len=26):
    raw_slug = "".join(ch if ch.isalnum() or ch.isspace() else "" for ch in text.lower())
    return "-".join(raw_slug.split())[:max_len].strip("-")


def normalize_title(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def load_local_used_posts(state_path):
    """Loads locally tracked used titles/permlinks grouped by account."""
    state = {}
    if not state_path or not os.path.exists(state_path):
        return state
    try:
        with open(state_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and "accounts" in data:
            return data["accounts"]
        # Backwards compatibility with older flat state files
        if isinstance(data, dict) and ("titles" in data or "permlinks" in data):
            state["thestorybook"] = {
                "titles": list(data.get("titles", [])),
                "permlinks": list(data.get("permlinks", [])),
            }
    except Exception as err:
        print(f"[STATE] Could not read local state file '{state_path}': {err}")
    return state


def save_local_used_post(state_path, account_name, title, permlink):
    """Persists used post title and permlink per account."""
    if not state_path:
        return
    try:
        accounts_state = load_local_used_posts(state_path)
        acc_entry = accounts_state.get(account_name, {"titles": [], "permlinks": []})

        norm_title = normalize_title(title)
        norm_perm = str(permlink).strip().lower()
        if norm_title and norm_title not in acc_entry["titles"]:
            acc_entry["titles"].append(norm_title)
        if norm_perm and norm_perm not in acc_entry["permlinks"]:
            acc_entry["permlinks"].append(norm_perm)

        acc_entry["titles"] = acc_entry["titles"][-500:]
        acc_entry["permlinks"] = acc_entry["permlinks"][-500:]
        accounts_state[account_name] = acc_entry

        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump({"accounts": accounts_state}, fh, indent=2)
    except Exception as err:
        print(f"[STATE] Could not save local state file '{state_path}': {err}")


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


def get_used_posts_history_for_account(account_name, blockchain_instance, limit=80, state_path=""):
    """Fetches recent titles/permlinks independently for a specific account."""
    accounts_state = load_local_used_posts(state_path)
    acc_local = accounts_state.get(account_name, {})
    used_titles = {normalize_title(t) for t in acc_local.get("titles", []) if t}
    used_permlinks = {str(p).strip().lower() for p in acc_local.get("permlinks", []) if p}

    if blockchain_instance is None:
        return used_titles, used_permlinks

    try:
        acc = Account(account_name, blockchain_instance=blockchain_instance)
        for post in acc.get_blog(limit=limit):
            if post.get("author") == account_name:
                if post.get("title"):
                    used_titles.add(normalize_title(post["title"]))
                if post.get("permlink"):
                    used_permlinks.add(post["permlink"].strip().lower())
    except Exception as err:
        print(f"[HISTORY] Could not read recent posts for @{account_name}: {err}")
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
    short_hash = uuid.uuid4().hex[:4]
    if style == "recipe_slug_hash":
        slug = slugify(title, max_len=22) or "recipe"
        return f"recipe-{slug}-{short_hash}"
    if style == "story_slug_hash":
        prefix = sanitize_tag(tags[0])[:8] if tags else "story"
        slug = slugify(title, max_len=20) or "tale"
        return f"{prefix}-{slug}-{short_hash}"
    slug = slugify(title, max_len=26) or "post"
    return f"{slug}-{short_hash}"


def build_unique_tags(target_community, post_tags, persona_tag_pool):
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
    clean_acc = (beneficiary_account or "").strip().lower()
    if not clean_acc:
        return False
    if clean_acc == (selected_account or "").strip().lower():
        return False
    if not isinstance(beneficiary_weight, int) or beneficiary_weight <= 0 or beneficiary_weight > 10000:
        return False
    return True


def is_non_retryable_account_error(err):
    msg = str(err).lower()
    non_retryable_markers = (
        "please wait to transact",
        "needs ",
        "steem_min_root_comment_interval",
        "already has beneficiaries",
        "missing required posting authority",
    )
    return any(marker in msg for marker in non_retryable_markers)


class BroadcastOutcomeUnknown(RuntimeError):
    """Broadcast failed without proving whether the chain accepted the post."""


def broadcast_post_safely(steem_client, post_kwargs):
    try:
        return steem_client.post(**post_kwargs)
    except Exception as err:
        if is_non_retryable_account_error(err):
            raise
        raise BroadcastOutcomeUnknown(
            f"Could not confirm whether @{post_kwargs['author']}/{post_kwargs['permlink']} "
            f"was broadcast; stopping to avoid a duplicate post ({err})"
        ) from err


# =========================================================================
# 9. MAIN EXECUTION
# =========================================================================
if __name__ == "__main__":
    try:
        print(
            f"[STEP 1/7] Loaded {len(STORY_POSTS_POOL)} fallback stories (@thestorybook) "
            f"and {len(RECIPE_POSTS_POOL)} fallback recipes (@cookfood)."
        )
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

        # Shuffle eligible accounts so the winner is selected randomly among valid RC bots
        random.shuffle(eligible_pool)
        print(f"[POOL] {len(eligible_pool)} eligible account(s) shuffled: {[a['name'] for a in eligible_pool]}")

        published = False
        while eligible_pool:
            candidate = eligible_pool.pop(0)
            selected_account = candidate["name"]
            selected_posting_key = candidate["key"]
            selected_rc = candidate["rc"]
            profile_cfg = BOT_PROFILES[selected_account]
            content_type = profile_cfg["content_type"]
            now_utc = datetime.datetime.now(datetime.timezone.utc)

            seconds_since = get_seconds_since_last_post(candidate["info"], now_utc)
            if seconds_since is not None and seconds_since < POST_COOLDOWN_SECONDS:
                print(
                    f"[COOLDOWN] @{selected_account} posted {seconds_since / 60:.1f}m ago "
                    f"(< {POST_COOLDOWN_MINUTES}m). Skipping to next eligible account..."
                )
                continue

            print(
                f"[STEP 4/7] Winner selected: @{selected_account} "
                f"(type: {content_type}, RC: {selected_rc:.2f}%). Checking independent history..."
            )
            used_titles, used_permlinks = get_used_posts_history_for_account(
                selected_account,
                stm_reader,
                limit=HISTORY_SCAN_LIMIT,
                state_path=STATE_FILE_PATH,
            )

            print(f"[STEP 5/7] Authenticating @{selected_account} and generating independent content...")
            try:
                stm = Steem(node=STEEM_NODES, keys=[selected_posting_key], timeout=15, num_retries=3)

                if content_type == "recipe":
                    source_pool = RECIPE_POSTS_POOL
                    unused_items = [r for r in source_pool if not is_post_used(r, used_titles, used_permlinks)]
                    if not unused_items:
                        print("[HISTORY] All fallback recipes used recently; resetting seed pool.")
                        unused_items = list(source_pool)
                    seed_item = random.choice(unused_items)
                    selected_item = generate_cloudflare_recipe(
                        fallback_recipe=seed_item,
                        account_id=CLOUDFLARE_ACCOUNT_ID,
                        api_token=CLOUDFLARE_API_TOKEN,
                        model=CLOUDFLARE_TEXT_MODEL,
                    )
                else:
                    source_pool = STORY_POSTS_POOL
                    unused_items = [s for s in source_pool if not is_post_used(s, used_titles, used_permlinks)]
                    if not unused_items:
                        print("[HISTORY] All fallback stories used recently; resetting seed pool.")
                        unused_items = list(source_pool)
                    seed_item = random.choice(unused_items)
                    selected_item = generate_cloudflare_story(
                        fallback_post=seed_item,
                        account_id=CLOUDFLARE_ACCOUNT_ID,
                        api_token=CLOUDFLARE_API_TOKEN,
                        model=CLOUDFLARE_TEXT_MODEL,
                    )

                post_title = selected_item["heading"]
                fallback_cover = random.choice(list(dict.fromkeys(profile_cfg["fallback_cover_images"])))
                post_image = resolve_post_image_url(selected_item, fallback_cover, content_type)

                if content_type == "recipe":
                    post_body = format_recipe_post_body(selected_item, post_image, profile_cfg)
                else:
                    post_body = format_story_post_body(selected_item, post_image, profile_cfg)

                unique_communities = list(dict.fromkeys(profile_cfg["target_communities"]))
                target_community = random.choice(unique_communities)

                final_tags = build_unique_tags(
                    target_community,
                    selected_item.get("tags", []),
                    profile_cfg["tag_pool"],
                )
                post_permlink = build_permlink(
                    post_title,
                    selected_item.get("tags", []),
                    profile_cfg["permlink_style"],
                )
                while post_permlink in used_permlinks:
                    post_permlink = build_permlink(
                        post_title,
                        selected_item.get("tags", []),
                        profile_cfg["permlink_style"],
                    )

                metadata_images = [post_image]
                if profile_cfg.get("logo_url"):
                    metadata_images.append(profile_cfg["logo_url"])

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
                        "image": metadata_images,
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
                print(f"          Author    : @{selected_account} ({content_type}, RC: {selected_rc:.2f}%)")
                print(f"          Title     : {post_title}")
                print(f"          Community : {target_community}")
                print(f"          Permlink  : {post_permlink}")
                print(f"          Tags      : {final_tags}")
                print(f"          Image URL : {post_image}")

                if DRY_RUN:
                    print("[DRY_RUN] Preview only; no post will be sent to Steem:")
                    print(post_body)
                    print("[DRY_RUN] The bot is working.")
                    published = True
                    break
                else:
                    broadcast_post_safely(stm, post_kwargs)
                    save_local_used_post(STATE_FILE_PATH, selected_account, post_title, post_permlink)

                print("[STEP 7/7] Published successfully!")
                print(f"[SUCCESS] View post: https://steemit.com/{target_community}/@{selected_account}/{post_permlink}")
                published = True
                break

            except Exception as post_err:
                if isinstance(post_err, BroadcastOutcomeUnknown):
                    print(f"[BROADCAST] {post_err}; not failing over to another account.")
                    raise
                print(
                    f"[FAILOVER] @{selected_account} failed to post ({post_err}). "
                    f"Trying next account ({len(eligible_pool)} remaining)..."
                )
                continue

        if not published:
            print("[CRITICAL] All eligible accounts failed or were on cooldown. Exiting.")
            sys.exit(0 if DRY_RUN else 1)

    except Exception as e:
        print(f"[CRITICAL] Execution failed: {e}")
        sys.exit(0 if DRY_RUN else 1)
