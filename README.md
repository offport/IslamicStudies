# IslamicStudies

**Live site:** https://offport.github.io/IslamicStudies/

Self-contained HTML pages for studying Islam. Open `index.html`: it shows each page under its own tab.

![The tabbed hub](screenshots/hub.png)

| Tab | File |
| --- | --- |
| Hadith | `hadith.html` + `hadith-data/` |
| The Story of Islam | `story-of-islam.html` |
| Schools of Islamic Thought | `schools-of-islamic-thought.html` |

To add a tab, add an entry to the `TOPICS` array in `index.html`.

## Screenshots

Search across both collections, with the English and Arabic side by side and matches highlighted:

![Hadith search results](screenshots/hadith-search.png)

The statistics dashboard — hadith by topic, narrators, length and more, every bar clickable through to the matching list:

![Hadith statistics dashboard](screenshots/hadith-stats.png)

The Story of Islam — a sourced, scrolling timeline:

![The Story of Islam](screenshots/story.png)

Schools of Islamic Thought:

![Schools of Islamic Thought](screenshots/schools.png)

## Hadith

Sahih al-Bukhari (7,580 hadith) and Sahih Muslim (7,360) in English and Arabic. Browse collection, then
book, then hadith (English and Arabic side by side), or search. "Filter and sort" holds the filters
(collection, book, narrator, length, chain-only reports) and the sort order. The button at the top right
switches the whole interface to Arabic, including the filters, book titles and narrator names. The view is
kept in the address, so it can be bookmarked and the Back button works.

"Statistics" (next to the breadcrumb) opens a dashboard: hadith by topic, authenticity, most frequent
narrators, length, largest books and the longest hadith. Every bar, name and number opens the list of
hadith behind it with the matching filter applied, shown as removable chips. Topics group the books of
both collections by subject (the `TOPICS` table in `hadith.html`).

"Favorite" on any hadith keeps it; "Favorites" (next to Statistics) lists what you kept, and search and the
filters work inside that list. Its address (`hadith.html#fav=1`) can be bookmarked. The list is stored in the
reader's browser (`localStorage`, key `is.hadith.fav`), not on a server: each browser and device has its own
list, and clearing the site's data removes it. A favorite is stored by collection and reference
(`bukhari:52`, `muslim:866a`), so the list survives a rebuild of the data.

The look is one plain white theme (ink on paper, thin rules), shared with `index.html`.

The data is in `hadith-data/` as plain scripts, so the page also works when opened straight from disk:

- `<collection>.en.js`: English text, hadith number, book, in-book number, narrator
- `<collection>.ar.js`: Arabic text, loaded after the page is usable

Rebuild it with `python tools/build_hadith.py`. The script downloads its sources into `tools/.cache/`
(not committed) on first run:

- Text and numbering: [fawazahmed0/hadith-api](https://github.com/fawazahmed0/hadith-api)
- Arabic book titles: [AhmedBaset/hadith-json](https://github.com/AhmedBaset/hadith-json)

Notes on the data:

- Numbers with no text in the source are left out: 9 in Bukhari, 203 in Muslim (most in Muslim's introduction).
- The narrator is read from the opening words of the English translation, so it is missing for about 3% of
  Bukhari and 13% of Muslim, and one person can appear under several spellings. The Arabic form of a name
  is built word by word from the English spelling (the `NAMES` table in `hadith.html`); names it does not
  recognise (about 9% of hadith that have a narrator) stay in Latin letters.
- The source has no per-hadith grade; every entry is marked Sahih because of the collection it is in.
