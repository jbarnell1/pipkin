"""Local two-person recommendation engine. No network calls or learned model."""

import gzip
import json
import random
import re
import unicodedata
from pathlib import Path

with gzip.open(Path(__file__).with_name("names.json.gz")) as file:
    source = json.load(file)
YEARS, NAMES = source["years"], source["names"]
del source

STYLES = {
    "Nature": "Luna Hazel Violet Willow Oliver Rose Ivy Fern River Rowan Jasper Olive Flora Wren Lily Iris Daisy Poppy Reed Laurel Pearl Luna Juniper Autumn Forest Ash Meadow Sage Clay Sky Summer Holly Robin Ocean Sunny Rain Winter Sierra Aspen Brooke Basil Clover Bear Briar Coral Dove Jade Wolf Orion Sunny Atlas Magnolia Aurora Stella Leo Linden Sylvia".split(),
    "Vintage": "Florence Jude Maeve Arthur Mabel Otto Pearl Hazel Otto Theodore Felix Eloise Clara Oscar Hugo Henry Matilda Louisa Edith Silas Alice Walter Eleanor Margot Harriet Hazel Ada Frances Albert Rose Edwin Nora Ada August Cecilia Clara Beatrice Evelyn Vera".split(),
    "Literary": "Darcy Austen Alice Finn Matilda Oliver Juliet Josephine Scout Atlas Harper Sawyer Pip Atticus Charlotte Silas Phoebe Jane Hugo Oscar Eloise Arthur Lyra Esme Heidi Lucy Heathcliff Daisy Molly Dorian Louisa George Holden Percy Robin".split(),
    "Biblical": "Naomi Noah Ruth Ezra Levi Eli Esther Elijah Aaron Eden Abigail Isaiah Micah Hannah Matthew Mary Daniel Sarah Isaac James Abel Grace Simon John Asa Luke Jonah Samuel Eve David Rebecca Caleb Joseph Moses Anna David Lydia Joshua Benjamin Asher Jude Miriam Gabriel Andrew Elizabeth Paul Peter Rachel Leah Thomas Jacob Nathan Zachary Martha Seth Isaac Elijah".split(),
}
# Illustrative word glosses, not claims about a family's chosen etymology.
WORDS = {
    "Luna": ("Moon", "Latin", "moon"),
    "Leo": ("Lion", "Latin", "sun"),
    "Stella": ("Star", "Latin", "star"),
    "Felix": ("Lucky, happy", "Latin", "clover"),
    "Aurora": ("Dawn", "Latin", "sunrise"),
    "Flora": ("Flowers", "Latin", "flower-2"),
    "Iris": ("Rainbow", "Greek", "rainbow"),
    "Rose": ("Rose flower", "English", "flower"),
    "Violet": ("Purple flower", "English", "flower-2"),
    "Hazel": ("Hazel tree", "English", "leaf"),
    "Jasper": ("Precious stone", "English", "gem"),
    "Rowan": ("Rowan tree", "English", "leaf"),
    "Ivy": ("Climbing vine", "English", "sprout"),
    "Wren": ("Little songbird", "English", "bird"),
    "River": ("Flowing water", "English", "waves"),
    "Willow": ("Willow tree", "English", "trees"),
    "Pearl": ("Ocean jewel", "English", "shell"),
    "Olive": ("Olive tree", "English", "leaf"),
    "Grace": ("Elegance, favor", "English", "sparkles"),
    "Robin": ("Songbird", "English", "bird"),
    "Summer": ("Warm season", "English", "sun"),
    "Sage": ("Wise one, herb", "English", "leaf"),
    "Jade": ("Green gemstone", "English", "gem"),
    "Ruby": ("Red gemstone", "English", "gem"),
}
STYLES = {k: set(v) for k, v in STYLES.items()}


def key(value):
    return "".join(
        c for c in unicodedata.normalize("NFKD", value.casefold()) if c.isalpha()
    )


def split_names(value):
    return [v.strip() for v in re.split("[,;\\n]", value) if v.strip()]


def traits(name):
    sex, neutral, rank, peak, _ = NAMES[name]
    styles = [tag for tag, group in STYLES.items() if name in group]
    if peak < 1960 and "Vintage" not in styles:
        styles.append("Vintage")
    if len(name) <= 4:
        styles.append("Short")
    if peak >= 2015:
        styles.append("Modern")
    if all(NAMES[name][4][2:]):
        styles.append("Timeless")
    if not rank or rank > 1000:
        styles.append("Rare")
    return ("Unisex" if neutral else "Girl" if sex == "F" else "Boy", styles)


TAGS = {n: traits(n) for n in NAMES}
ORDER = sorted(NAMES, key=lambda n: NAMES[n][2] or 100000)
COMMON = set(ORDER[:5000]) | set(WORDS) | set().union(*STYLES.values())


def card(name):
    if name not in NAMES:
        return {
            "name": name,
            "gender": "Custom",
            "tags": [],
            "word": None,
            "rank": None,
        }
    sex, _, rank, peak, history = NAMES[name]
    gender, tags = TAGS[name]
    return {
        "name": name,
        "gender": gender,
        "tags": tags,
        "word": WORDS.get(name),
        "rank": rank,
        "group": "girls" if sex == "F" else "boys",
        "peak": peak,
        "history": history,
    }


def matches_filters(name, filters):
    gender, _ = TAGS.get(name, ("Custom", []))
    rank = NAMES[name][2] if name in NAMES else None
    size = "Short" if len(name) <= 4 else "Medium" if len(name) <= 6 else "Long"
    popularity = (
        "Top 100"
        if rank and rank <= 100
        else "Familiar"
        if rank and rank <= 1000
        else "Rare"
    )
    return (
        filters.get("gender", "") in ("", gender)
        and filters.get("size", "") in ("", size)
        and filters.get("pop", "") in ("", popularity)
        and (not filters.get("initial") or key(name)[:1] in key(filters["initial"]))
    )


def interleave(ordinary, loved, seed, position):
    """Deal from two streams without restarting the spacing on every vote."""
    rng = random.Random(f"{seed}:gaps")
    slot = rng.randint(1, 3)
    while slot < position:
        slot += rng.randint(2, 4)
    deck = []
    for index in range(position, position + 24):
        if not (ordinary or loved):
            break
        if loved and (index == slot or not ordinary):
            deck.append(loved.pop())
        else:
            deck.append(ordinary.pop())
        if index == slot:
            slot += rng.randint(2, 4)
    return deck


def recommend(profiles, votes, other, filters, seed, position=0):
    rng = random.Random(seed)
    excluded = {key(n) for n in votes}
    for p in profiles:
        for field in ("avoid", "family"):
            excluded.update(key(x) for x in split_names(p.get(field, "")))
    samples = [x for p in profiles for x in split_names(p.get("likes", ""))]
    favorites = [n for n, vote in votes.items() if vote == "love"][:12]
    honor = [n for p in profiles for n in split_names(p.get("honor", ""))]
    echoes = {key(n)[:2] for n in honor}
    excluded.update(key(n) for n in honor)
    styles = [t for p in profiles for t in p.get("styles", [])]
    initials = set()
    endings = set()
    for n in samples + favorites + honor:
        initials.add(n[:1].lower())
        endings.add(n[-2:].lower())
    # A stable random priority keeps the remaining favorites in order as
    # each one is consumed. Separate streams keep their timing independent.
    loved = [
        n
        for n, vote in other.items()
        if vote == "love" and key(n) not in excluded and matches_filters(n, filters)
    ]
    loved.sort(key=lambda n: random.Random(f"{seed}:love:{n}").random())
    excluded.update(key(n) for n in loved)
    pool = COMMON | set(samples) | set(rng.sample(ORDER, 900))
    choices = []

    def score(name, points):
        _, tags = TAGS.get(name, ("Custom", []))
        if name in samples:
            points += 28
        points += 4 * sum(tag in tags for tag in styles)
        points += 3 * (name[0].lower() in initials) + 5 * (name[-2:].lower() in endings)
        if echoes and key(name)[:2] in echoes:
            points += 6
        rank = NAMES[name][2] if name in NAMES else None
        if rank and rank <= 500:
            points += 3
        if name in WORDS:
            points += 1
        return points

    def add_candidates(names):
        for name in sorted(names):
            # Draw once per candidate, including those already reviewed, so
            # removing the first card doesn't reshuffle the rest of the pool.
            points = rng.random() * 14
            if key(name) not in excluded and matches_filters(name, filters):
                choices.append((score(name, points), name))

    add_candidates(pool)
    if len(choices) < 24:
        add_candidates(NAMES.keys() - pool)
    ordinary = [name for _, name in sorted(choices)[-24:]]
    return [card(n) for n in interleave(ordinary, loved, seed, position)]
