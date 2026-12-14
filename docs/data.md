# Data and design notes

Pipkin uses the national files from [Social Security’s baby name dataset](https://www.ssa.gov/OACT/babynames/limits.html). The bundled index was built from the [mirrored raw files at revision cb77ee0](https://github.com/moisesvasquez/us-baby-names/tree/cb77ee0ea179f13a419f62dbc5862a4d5745b9ac/data/raw). To rebuild, run `python tools/build_catalog.py names.zip` at the repository root with a ZIP containing the annual yob files for 1880 through 2025. The script requires Python 3.10 or newer.

Each spelling has at least 50 published births across all years and groups. A short exclusion list removes obvious placeholders. Spelling variants count separately. SSA omits low counts, and the US data underrepresents many naming traditions. Search supports custom names with accented letters, hyphens, spaces and apostrophes.

The 2025 rank follows the ordering in that year's file within the more frequent group from 2016 through 2025. Older names fall back to all years. Pipkin marks a name unisex if each group accounts for at least 20% of published births in the same period. These are browsing filters, not rules about who can use a name. The bar chart shows counts for selected years across groups. A missing count displays as zero. Peak year uses the largest count for a single group.

A small editorial vocabulary supplies word associations for selected names. Names can have several histories. The pronunciation preview uses the browser’s local English speech voice when available and may differ from yours.

## Making a deck

Each person gets a fresh mix on opening the app or pressing Shuffle. Recommendations draw on shared style tags, initials, endings, namesakes and a rotating sample of uncommon names. Both partners’ exclusions, your previous votes and your current filters apply to the whole deck. Explicit search can still find an excluded name.

Pipkin shuffles eligible names your partner loved into the deck, usually with one to three ordinary suggestions before each one. It deals the remaining cards together if there aren’t enough ordinary suggestions. All cards look the same regardless of how they were chosen. Maybes and passes get no special placement.

For pairwise comparisons, binary insertion builds an ordered list. The result is a draft until you save. If the set of matches changes, both people need a ranking of the new set before the app reveals combined results.

## Credits

- Nunito and Fraunces variable fonts from Fontsource. See the [Nunito](../static/nunito-LICENSE.txt) and [Fraunces](../static/fraunces-LICENSE.txt) SIL Open Font License files.
- [Lucide](https://lucide.dev/) icons from lucide-static 1.91.0. See the [license notice](../static/lucide-LICENSE.txt).
- The meadow and Pip are original generated illustrations. See the [prompts](artwork.md).
