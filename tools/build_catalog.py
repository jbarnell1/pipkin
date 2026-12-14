"""Build the offline index from a zip containing SSA national yobYYYY.txt files."""

import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

years = [1900, 1930, 1960, 1990, 2000, 2010, 2015, 2020, 2025]
counts = defaultdict(Counter)
recent = defaultdict(Counter)
history = defaultdict(dict)
ranks = {}
peaks = {}
skip = set(
    "Unknown Baby Babygirl Babyboy Infant Female Male Girl Boy Unnamed Noname Test Notnamed Unknow".split()
)

with ZipFile(sys.argv[1]) as archive:
    files = {Path(n).name: n for n in archive.namelist()}
    for year in range(1880, 2026):
        positions = Counter()
        for row in archive.read(files[f"yob{year}.txt"]).decode().splitlines():
            name, sex, number = row.split(",")
            number = int(number)
            positions[sex] += 1
            if name in skip or not name.isalpha():
                continue
            counts[name][sex] += number
            if year >= 2016:
                recent[name][sex] += number
            if year in years:
                history[name][year] = history[name].get(year, 0) + number
            if year == 2025:
                ranks[name, sex] = positions[sex]
            if number > peaks.get(name, (0, 0))[0]:
                peaks[name] = number, year

result = {}
for name, total in counts.items():
    if total.total() < 50:
        continue
    usage = recent.get(name) or total
    sex = usage.most_common(1)[0][0]
    neutral = min(usage["M"], usage["F"]) >= usage.total() * 0.2
    result[name] = [
        sex,
        neutral,
        ranks.get((name, sex)),
        peaks[name][1],
        [history[name].get(y, 0) for y in years],
    ]
with gzip.GzipFile("names.json.gz", "wb", mtime=0) as output:
    output.write(
        json.dumps({"years": years, "names": result}, separators=(",", ":")).encode()
    )
print(len(result), "names")
