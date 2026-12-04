"""Build hadith-data/*.js for hadith.html.

Sources (downloaded into tools/.cache on first run):
  fawazahmed0/hadith-api  - English and Arabic text, hadith numbers, book and in-book references
  AhmedBaset/hadith-json  - Arabic titles of the books (chapters)

Run:  python tools/build_hadith.py
Output: hadith-data/<collection>.en.js (text, numbers, books, narrators) and <collection>.ar.js (Arabic text).
They are plain scripts, not JSON fetched at run time, so hadith.html also works when opened from disk.
"""
import collections, json, os, re, sys, unicodedata, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "tools", ".cache")
OUT = os.path.join(ROOT, "hadith-data")
API = "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/{}-{}.json"
TITLES = "https://raw.githubusercontent.com/AhmedBaset/hadith-json/main/db/by_book/the_9_books/{}.json"
COLLECTIONS = [("bukhari", "Sahih al-Bukhari", "صحيح البخاري"), ("muslim", "Sahih Muslim", "صحيح مسلم")]


def load(name, url):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        print("downloading", url)
        req = urllib.request.Request(url, headers={"User-Agent": "curl"})
        with urllib.request.urlopen(req) as r, open(path, "wb") as f:
            f.write(r.read())
    with open(path, encoding="utf-8") as f:
        return json.load(f)


HONOR = re.compile(r"\s*\((?:may )?Allah(?:'s)? be (?:well )?pleased with [^)]*\)", re.I)
NAME = r"([A-Z'`‘’][^:()\"]{1,70}?)"
AUTH = re.compile(
    r"^(?:It|This hadith|A hadith like this|The same hadith|The above hadith)\b[^.:]{0,80}?\bon the authority of\s+" + NAME +
    r"(?=\s*(?:that\b|who\b|:|,|;|with\b|through\b|by\b|and he\b|but\b|in\b|except\b|\.|$))")
LEAD = re.compile(r"^" + NAME + r"\s*(?:,[^:.]{0,90}?)?\s*(?:reported|said|narrated|related|told|stated|transmitted)\b")
NOT_NAME = re.compile(r"^(?:It|This|A|An|The|There|When|While|In|On|We|I|He|She|They|Verily|Another|Same|These|Such|And|No|Allah's|Messenger|Apostle)(?=\s|$)", re.I)


def clean_name(n):
    n = HONOR.sub("", n).replace("`", "'").replace("‘", "'").replace("’", "'")
    n = re.sub(r"\s+", " ", n).strip(" ,.;:-")
    return n


def narrator(coll, text):
    t = HONOR.sub("", text.strip())
    if coll == "bukhari":
        m = re.match(r"Narrated\s+([^:]{2,70}?)\s*:", t)
        return clean_name(m.group(1)) if m else ""
    t = re.sub(r"\bb\.(?=\s)", "b~", t)          # keep "b." (son of) from ending a name at its full stop
    m = AUTH.match(t) or LEAD.match(t)
    if not m:
        return ""
    n = clean_name(m.group(1).replace("b~", "b."))
    if not n or NOT_NAME.match(n) or len(n.split()) > 7:
        return ""
    return n


ALIAS = [(r"\bhurairah\b|\bhurayrah?\b", "huraira"), (r"\baishah\b|\bayesha\b|\baisha\b", "aisha"),
         (r"\babdullah\b|\babd allah\b", "abdullah"), (r"\bal khattab\b", "al khattab"), (r"\bmas ud\b", "masud"),
         (r"\bsa id\b", "said"), (r"\bal khudri\b", "al khudri")]


def name_key(n):
    k = unicodedata.normalize("NFD", n.lower())
    k = "".join(c for c in k if not unicodedata.combining(c))
    k = k.replace("'", "").replace("-", " ")
    k = re.sub(r"\s+(?:b\.|bin|ibn)\s+", " bin ", " " + k + " ")
    k = re.sub(r"[^a-z ]", " ", k)
    k = re.sub(r"\s+", " ", k).strip()
    for pat, rep in ALIAS:
        k = re.sub(pat, rep, k)
    return k


CHAIN_ONLY = re.compile(r"^(?:This hadith (?:has been|is|was)|A hadith like (?:this|it)|The same hadith|The above hadith|"
                        r"This (?:tradition|narration) (?:has been|is))", re.I)


def muslim_ref(arabicnumber):
    """'866.02' -> '866b' (the lettering sunnah.com uses); '865' -> '865'."""
    s = str(arabicnumber)
    if "." not in s:
        return s
    a, b = s.split(".")
    b = int((b + "0")[:2])
    return a + (chr(96 + b) if 1 <= b <= 26 else "")


def build(coll, en_title, ar_title):
    en = load(f"eng-{coll}.json", API.format("eng", coll))
    ar = load(f"ara-{coll}.json", API.format("ara", coll))
    tit = load(f"titles-{coll}.json", TITLES.format(coll))
    ar_books = {c["id"]: c["arabic"].strip() for c in tit["chapters"]}
    sections = {int(k): v.strip() for k, v in en["metadata"]["sections"].items()}
    ranges = {int(k): v for k, v in en["metadata"]["section_details"].items()}
    ar_by_num = {h["hadithnumber"]: h["text"].strip() for h in ar["hadiths"]}

    def book_of(h, prev):
        b = h["reference"]["book"]
        if b:
            return b
        n = h["hadithnumber"]
        for k, v in ranges.items():
            if k and v["hadithnumber_first"] <= n <= v["hadithnumber_last"]:
                return k
        return prev

    rows, ar_rows, prev, dropped = [], [], 0, 0
    inbook = collections.Counter()
    for h in en["hadiths"]:
        n = h["hadithnumber"]
        text = re.sub(r"\s+", " ", h["text"]).strip()
        atext = re.sub(r"\s+", " ", ar_by_num.get(n, "")).strip()
        book = book_of(h, prev)
        prev = book
        inbook[book] += 1
        if not text and not atext:
            dropped += 1
            continue
        if coll == "bukhari":
            ref = str(int(n)) if n == int(n) else str(n)      # 402.2 = second report under 402
        else:
            ref = muslim_ref(h["arabicnumber"]) if h.get("arabicnumber") else ""
        nar = narrator(coll, text)
        rows.append([n, ref, book, h["reference"]["hadith"] or inbook[book], nar,
                     1 if CHAIN_ONLY.match(text) else 0, text])
        ar_rows.append(atext)

    # one display spelling per narrator: the commonest form of each normalised name
    forms = collections.defaultdict(collections.Counter)
    for r in rows:
        if r[4]:
            forms[name_key(r[4])][r[4]] += 1
    best = {k: c.most_common(1)[0][0] for k, c in forms.items()}
    for r in rows:
        if r[4]:
            r[4] = best[name_key(r[4])]

    books = [[k, sections.get(k, ""), ar_books.get(k, "")] for k in sorted({r[2] for r in rows})]
    meta = {"id": coll, "title": en_title, "titleAr": ar_title, "books": books, "rows": rows}
    os.makedirs(OUT, exist_ok=True)
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT, f"{coll}.en.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"(window.HADITH=window.HADITH||{{}}).{coll}={dump(meta)};\n")
    with open(os.path.join(OUT, f"{coll}.ar.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"(window.HADITH_AR=window.HADITH_AR||{{}}).{coll}={dump(ar_rows)};\n")
    named = sum(1 for r in rows if r[4])
    print(f"{coll}: {len(rows)} hadith kept, {dropped} empty in the source dropped, {len(books)} books, "
          f"narrator found for {named} ({100*named//len(rows)}%), {len(best)} narrator names, "
          f"{sum(r[5] for r in rows)} chain-only reports")
    return rows, books


if __name__ == "__main__":
    for c in COLLECTIONS:
        build(*c)
