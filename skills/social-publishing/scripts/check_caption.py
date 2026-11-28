#!/usr/bin/env python3
"""Check one platform caption before it goes on a review card.

Usage:
  python3 check_caption.py --platform instagram [--history DIR_OR_FILE] [--history ...]
                           [--banned "word,word"] [--american] [--max-hashtags N] caption.txt

Fails (exit 1) on: an em or en dash, a banned word, a caption over the platform limit,
too many hashtags, a hook (first line) longer than the platform shows before "more",
a clickable-looking link on Instagram, and any run of 8 or more words copied from a
history file (past captions, this skill's own reference files). Copied runs are how
worked examples leak into every post, so pass the skill's references/ folder and the
last few weeks of captions as --history.
Warns on British spellings when --american is set.
"""
import argparse, os, re, sys

LIMITS = {
    # platform: (hard character limit, characters shown before "more", max hashtags)
    "linkedin": (3000, 140, 3),
    "instagram": (2200, 125, 5),
    "facebook": (63206, 80, 2),
    "x": (280, 280, 2),
    "threads": (500, 500, 1),
}
DEFAULT_BANNED = ["revolutionize", "revolutionary", "game-changing", "game changer", "best-in-class",
                  "synergy", "disrupt", "unlock", "empower", "cutting-edge", "next-level", "unprecedented"]
BRITISH = {"colour": "color", "organise": "organize", "optimise": "optimize", "behaviour": "behavior",
           "favour": "favor", "centre": "center", "analyse": "analyze", "prioritise": "prioritize",
           "programme": "program", "licence": "license", "catalogue": "catalog", "labour": "labor"}
URL = re.compile(r"(https?://|www\.)\S+|\b[\w-]+\.(com|co|io|ai|net|org)(/\S*)?\b", re.I)
LEVERAGE_VERB = re.compile(r"\bleverag(e|es|ed|ing)\s+(the|our|your|their|ai|it|this|these|data|a|an)\b", re.I)


def words(text):
    return re.findall(r"[a-z0-9$%']+", text.lower())


def ngrams(ws, n=8):
    return {" ".join(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def history_text(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in files:
                    if f.endswith((".md", ".txt", ".json")):
                        out.append(open(os.path.join(root, f), encoding="utf-8", errors="ignore").read())
        elif os.path.exists(p):
            out.append(open(p, encoding="utf-8", errors="ignore").read())
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("caption")
    ap.add_argument("--platform", required=True, choices=sorted(LIMITS))
    ap.add_argument("--history", action="append", default=[], help="file or folder of past text; repeat for more")
    ap.add_argument("--banned", default="")
    ap.add_argument("--american", action="store_true")
    ap.add_argument("--max-hashtags", type=int)
    a = ap.parse_args()

    text = open(a.caption, encoding="utf-8").read().strip()
    limit, shown, max_tags = LIMITS[a.platform]
    if a.max_hashtags is not None:
        max_tags = a.max_hashtags
    fails, warns = [], []

    if re.search("[\u2013\u2014]", text):
        fails.append("em or en dash found; use a period, comma, colon or parentheses")
    banned = DEFAULT_BANNED + [b.strip().lower() for b in a.banned.split(",") if b.strip()]
    low = text.lower()
    for b in banned:
        if re.search(rf"\b{re.escape(b)}\b", low):
            fails.append(f"banned word: {b}")
    if LEVERAGE_VERB.search(text):
        fails.append("'leverage' used as a verb")
    if len(text) > limit:
        fails.append(f"{len(text)} characters, over the {a.platform} limit of {limit}")
    hook = text.splitlines()[0] if text else ""
    if len(hook) > shown:
        fails.append(f"hook is {len(hook)} characters; {a.platform} shows about {shown} before 'more'")
    tags = re.findall(r"(?<!\w)#\w+", text)
    if len(tags) > max_tags:
        fails.append(f"{len(tags)} hashtags, max {max_tags} for {a.platform}")
    if a.platform == "instagram" and URL.search(text):
        fails.append("link in an Instagram caption is not clickable; say 'Link in bio' and check the bio link")
    if a.platform == "x" and len(text) > 280:
        fails.append("over 280 characters")
    if a.american:
        for br, us in BRITISH.items():
            if re.search(rf"\b{br}", low):
                warns.append(f"British spelling '{br}', use '{us}'")

    if a.history:
        hist = ngrams(words(history_text(a.history)))
        copied = sorted(ngrams(words(text)) & hist)
        if copied:
            fails.append(f"{len(copied)} run(s) of 8+ words copied from history, first: '{copied[0]}'")

    print(f"{a.platform}: {len(text)} chars, {len(words(text))} words, {len(tags)} hashtags, hook {len(hook)} chars")
    for w in warns:
        print("WARN", w)
    for f in fails:
        print("FAIL", f)
    print("OK" if not fails else f"{len(fails)} problem(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
