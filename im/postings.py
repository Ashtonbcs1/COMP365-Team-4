"""Clean up real job ads before matching: mask the company name and drop boilerplate.

Real ads are mostly not about the job: company story, benefits, pay ranges, equal-opportunity and legal notices.
That text dilutes text similarity, and a company name can be read as a skill (Figma the company vs Figma the tool).
"""
import re

# Lines that are boilerplate wherever they appear.
BOILER_LINE = re.compile(
    r"equal (employment )?opportunit|affirmative action|without regard to|race, colou?r|sexual orientation|"
    r"protected veteran|disabilit|accommodation|e-verify|background check|criminal histor|fair chance|"
    r"pay transparency|transparency in coverage|base (pay|salary)|salary range|pay range|compensation range|"
    r"per hour\b|/hour\b|/hr\b|401\(?k\)?|health insurance|medical, dental|paid time off|parental leave|"
    r"lifestyle wallet|recruit(ment|ing) agenc|agency resumes|privacy (notice|policy)|applicant privacy|"
    r"itar\b|export control|u\.s\. person|citizenship|permanent residen|lawful permanent|work authori[sz]ation|"
    r"visa sponsorship|in-office|hybrid schedule|office experience",
    re.I)

# Section headings whose whole section is boilerplate (until the next heading).
BOILER_HEAD = re.compile(
    r"^(about (us|the (company|team))|benefits|perks|compensation|pay|salary|our (benefits|values|culture|mission)|"
    r"why (join|work)|what we offer|life at|equal|eeo|diversity|accessibility|accommodations?|privacy|"
    r"additional (information|compensation)|legal|export)|"
    r"\b(benefits|perks|compensation|salary|(base|hourly) pay|hourly (rate|range)|pay range|equal opportunity)\b",
    re.I)
SMALL_WORDS = {"a", "an", "and", "at", "for", "in", "of", "on", "or", "the", "to", "with", "&", "—", "-", "/"}


def _title_case(s):
    words = [w for w in s.split() if w.lower() not in SMALL_WORDS and re.search(r"[A-Za-z]", w)]
    return bool(words) and all(re.sub(r"^[^A-Za-z]+", "", w)[:1].isupper() for w in words)


def _is_heading(line):
    """A short line that looks like a heading: ends with ':', is ALL CAPS or Title Case, or is a known heading
    phrase ("What you'll do"). Plain short sentences are list items whose bullets were lost when pasting."""
    raw = line.strip()
    s = raw.rstrip(":").strip()
    if not 0 < len(s.split()) <= 8 or s.startswith("-") or s.endswith((".", "!", "?")):
        return False
    known = len(s.split()) <= 5 and (BOILER_HEAD.search(s) or REQ_HEAD.search(s))
    return raw.endswith(":") or s.isupper() or _title_case(s) or bool(known)


def mask_company(text, company):
    """Replace the company name with "the company" (whole name, any case; first word too if capitalized)."""
    company = (company or "").strip()
    if not company:
        return text
    text = re.sub(r"(?<!\w)" + re.escape(company) + r"(?!\w)", "the company", text, flags=re.I)
    first = company.split()[0]
    if first != company and len(first) >= 4:  # "Lucid Motors" -> also "Lucid"
        text = re.sub(r"(?<!\w)" + re.escape(first) + r"(?!\w)", "the company", text)
    return text


def trim_boilerplate(text, company=None):
    """Drop boilerplate lines and sections. Falls back to the original if trimming would leave under 30 words."""
    about = re.compile(r"^(about|life at|working at|why)\s+" + re.escape(company.strip()), re.I) if company else None
    kept, skipping = [], False
    for line in text.splitlines():
        if _is_heading(line):
            h = line.strip().rstrip(":")
            skipping = bool(BOILER_HEAD.match(h) or (about and about.match(h)))
            if skipping:
                continue
        if skipping or BOILER_LINE.search(line):
            continue
        kept.append(line)
    out = "\n".join(kept).strip()
    return out if len(out.split()) >= 30 else text


# Headings of sections that describe the job itself (tasks, requirements, nice-to-haves).
REQ_HEAD = re.compile(
    r"(what you('|’)?ll do|what you will do|responsibilit|qualifications|requirements?\b|skills|experience|"
    r"what you bring|looking for|bonus|nice to have|preferred|who you are|^you are|the basics|tech stack|"
    r"about the (role|job)|^(the )?role\b|job description|examples of projects|^focus|education|field\(?s\)? of study|"
    r"team description|what you('|’)?ll work on|day to day)", re.I)
# Inline labels used in short ads (and the synthetic postings): "Required: unit testing, HTML5, ..."
REQ_INLINE = re.compile(r"^\s*(required|requirements|nice to have|preferred|must have|bonus)\b[^:]{0,20}:", re.I)
# Second-person lines describe the job even outside a requirements section ("As an intern, you'll build ...").
ROLE_LINE = re.compile(r"\byou('|’)ll\b|\byou will\b|\bas an? [^.]{0,60}\bintern", re.I)


def requirement_text(text):
    """Keep only the sections about the job (tasks and requirements), dropping company intros, product blurbs,
    and boilerplate. Returns the whole text if no such section is found."""
    kept, inside, found = [], False, False
    for line in text.splitlines():
        if REQ_INLINE.match(line):
            kept.append(line)
            found = True
            continue
        if _is_heading(line):
            inside = bool(REQ_HEAD.search(line.strip().rstrip(":")))
            found |= inside
            if inside:  # keep it: a short list item like "Experience with SQL" can look like a heading
                kept.append(line)
            continue
        if inside or ROLE_LINE.search(line):
            kept.append(line)
    out = "\n".join(kept).strip()
    return out if found and len(out.split()) >= 15 else text


def clean_posting(text, company=None):
    """What the app does to every added posting: drop boilerplate, then hide the company name."""
    return mask_company(trim_boilerplate(text, company), company)
