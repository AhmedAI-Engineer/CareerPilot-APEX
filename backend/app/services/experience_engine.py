from __future__ import annotations
import re
from typing import Dict, List, Optional, Tuple
from ..models import ExperienceLevelFilter, JobSeniorityTier

# Comprehensive Country + Cities + ISO + Local/Arabic Aliases for 100% Strict LinkedIn-Style Filtering
COUNTRY_ALIASES: Dict[str, List[str]] = {
    "United States": [
        "united states", "usa", "u.s.a", "u.s.", "us remote", "new york", "san francisco",
        "seattle", "austin", "boston", "chicago", "los angeles", "atlanta", "miami", "denver",
        "california", "texas", "washington", "virginia", "massachusetts", "nyc", "bay area",
    ],
    "United Kingdom": [
        "united kingdom", "uk", "u.k.", "great britain", "england", "scotland", "wales",
        "london", "manchester", "birmingham", "edinburgh", "bristol", "cambridge", "oxford", "leeds",
    ],
    "Canada": ["canada", "toronto", "vancouver", "montreal", "ottawa", "calgary", "waterloo", "ontario"],
    "Germany": [
        "germany", "deutschland", "berlin", "munich", "münchen", "frankfurt",
        "hamburg", "cologne", "köln", "stuttgart", "düsseldorf", "erlangen", "heidelberg",
    ],
    "France": ["france", "paris", "lyon", "marseille", "toulouse", "nice", "bordeaux", "lille"],
    "Netherlands": ["netherlands", "holland", "amsterdam", "rotterdam", "utrecht", "eindhoven", "the hague"],
    "Ireland": ["ireland", "dublin", "cork", "galway", "limerick"],
    "Switzerland": ["switzerland", "schweiz", "suisse", "zurich", "zürich", "geneva", "basel", "bern"],
    "Spain": ["spain", "españa", "madrid", "barcelona", "valencia", "seville", "malaga"],
    "Italy": ["italy", "italia", "milan", "milano", "rome", "roma", "turin", "bologna"],
    "Sweden": ["sweden", "sverige", "stockholm", "gothenburg", "malmö"],
    "Norway": ["norway", "norge", "oslo", "bergen", "trondheim"],
    "Denmark": ["denmark", "danmark", "copenhagen", "aarhus"],
    "Austria": ["austria", "österreich", "vienna", "wien", "graz", "salzburg"],
    "Belgium": ["belgium", "belgique", "brussels", "antwerp", "ghent"],
    "Poland": ["poland", "polska", "warsaw", "krakow", "kraków", "wroclaw", "gdansk"],
    "Australia": ["australia", "sydney", "melbourne", "brisbane", "perth", "canberra", "adelaide"],
    "New Zealand": ["new zealand", "auckland", "wellington", "christchurch"],
    "Singapore": ["singapore"],
    "Japan": ["japan", "tokyo", "osaka", "yokohama", "fukuoka", "kyoto"],
    "Malaysia": ["malaysia", "kuala lumpur", "penang", "johor bahru"],
    "India": ["india", "bengaluru", "bangalore", "mumbai", "hyderabad", "pune", "delhi", "gurgaon", "noida", "chennai"],
    "Pakistan": ["pakistan", "lahore", "islamabad", "karachi", "rawalpindi", "sialkot", "faisalabad", "peshawar"],
    "UAE": [
        "uae", "u.a.e", "united arab emirates", "dubai", "abu dhabi", "abudhabi",
        "sharjah", "ajman", "ras al khaimah", "fujairah", "al ain", "difc", "adgm",
    ],
    "Saudi Arabia": ["saudi arabia", "saudi", "ksa", "riyadh", "jeddah", "dammam", "khobar", "neom", "tabuk", "dhahran"],
    "Qatar": ["qatar", "doha", "lusail", "al wakrah"],
    "Kuwait": ["kuwait", "kuwait city"],
    "Bahrain": ["bahrain", "manama"],
    "Oman": ["oman", "muscat", "salalah"],
    "Egypt": ["egypt", "cairo", "alexandria", "giza"],
    "Turkey": ["turkey", "türkiye", "istanbul", "ankara", "izmir"],
    "South Africa": ["south africa", "johannesburg", "cape town", "pretoria", "durban"],
    "Brazil": ["brazil", "brasil", "são paulo", "sao paulo", "rio de janeiro", "curitiba"],
    "Europe": ["europe", "emea", "eu remote", "european union", "germany", "netherlands", "france", "spain", "ireland", "sweden", "poland", "switzerland", "austria", "italy", "belgium", "denmark", "norway"],
}

COUNTRY_TO_ISO2: Dict[str, str] = {
    "United States": "us", "United Kingdom": "gb", "Canada": "ca", "Germany": "de",
    "France": "fr", "Netherlands": "nl", "Ireland": "ie", "Switzerland": "ch",
    "Spain": "es", "Italy": "it", "Sweden": "se", "Norway": "no", "Denmark": "dk",
    "Austria": "at", "Belgium": "be", "Poland": "pl", "Australia": "au",
    "New Zealand": "nz", "Singapore": "sg", "Japan": "jp", "Malaysia": "my",
    "India": "in", "Pakistan": "pk", "UAE": "ae", "Saudi Arabia": "sa",
    "Qatar": "qa", "Kuwait": "kw", "Bahrain": "bh", "Oman": "om",
    "Egypt": "eg", "Turkey": "tr", "South Africa": "za", "Brazil": "br",
}

WORLDWIDE_MARKERS = ("worldwide", "anywhere", "global", "remote - global", "remote / global", "work from anywhere")


def infer_country_strict(location: str) -> str:
    low = f" {(location or '').lower()} "
    for country, aliases in COUNTRY_ALIASES.items():
        if country == "Europe":
            continue
        for al in aliases:
            if len(al) <= 3:
                if re.search(r"(?<![a-z])" + re.escape(al) + r"(?![a-z])", low):
                    return country
            elif al in low:
                return country
    if any(w in low for w in ("europe", "emea", "eu ")):
        return "Europe"
    if any(w in low for w in WORLDWIDE_MARKERS) or low.strip() == "remote":
        return "Remote / Global"
    return (location or "").strip() or "Remote / Global"


def job_matches_countries(
    job_country: str,
    job_location: str,
    job_work_mode: str,
    selected_countries: List[str],
    include_worldwide_remote: bool = False,
) -> bool:
    """
    STRICT LinkedIn-style country filter.
    If user selected ONLY ['UAE'], Bengaluru/India or Germany jobs return False!
    """
    wanted = [c.strip() for c in selected_countries if c.strip()]
    if not wanted or any(c.lower() in ("remote / global", "any", "all countries") for c in wanted):
        return True

    haystack = f" {job_country} {job_location} ".lower()

    for country in wanted:
        if country.lower() == job_country.lower():
            return True
        aliases = COUNTRY_ALIASES.get(country, [country.lower()])
        for al in aliases:
            if len(al) <= 3:
                if re.search(r"(?<![a-z])" + re.escape(al) + r"(?![a-z])", haystack):
                    return True
            elif al in haystack:
                return True

    # Only include worldwide remote roles if the user explicitly enabled that toggle
    if include_worldwide_remote and job_work_mode == "remote":
        if any(w in haystack for w in WORLDWIDE_MARKERS) or job_location.strip().lower() == "remote":
            return True

    return False


# --- Experience Years & Seniority Parser ---
LEAD_TITLE_RE = re.compile(r"\b(principal|staff|distinguished|architect|director|vp|vice\s+president|head\s+of|chief|cto|cfo|cmo|lead|tech\s+lead|team\s+lead|manager\s+iii|fellow)\b", re.IGNORECASE)
SENIOR_TITLE_RE = re.compile(r"\b(senior|sr\.?|iii|level\s*3|level\s*4|expert|specialist\s+iii)\b", re.IGNORECASE)
INTERN_TITLE_RE = re.compile(r"\b(intern|internship|trainee|apprentice|student|co-op|fresh\s+graduate|new\s+grad)\b", re.IGNORECASE)
ENTRY_TITLE_RE = re.compile(r"\b(junior|jr\.?|entry[\s-]*level|associate|graduate|level\s*1|engineer\s*i\b|analyst\s*i\b|assistant)\b", re.IGNORECASE)
MID_TITLE_RE = re.compile(r"\b(mid[\s-]*level|intermediate|ii\b|level\s*2)\b", re.IGNORECASE)

YEARS_RANGE_RE = re.compile(r"(\d{1,2})\s*(?:[-–—to]+)\s*(\d{1,2})\+?\s*years?(?:\s+of)?(?:\s+[a-zA-Z/+-]+){0,3}\s+experience", re.IGNORECASE)
YEARS_MIN_RE = re.compile(r"(?:at\s+least|minimum(?:\s+of)?|min\.?|\b)(\d{1,2})\s*\+?\s*years?(?:\s+of)?(?:\s+[a-zA-Z/+-]+){0,3}\s+experience", re.IGNORECASE)


def parse_job_experience(title: str, description: str) -> Tuple[Optional[int], Optional[int], JobSeniorityTier]:
    """Extract (min_years, max_years, seniority_tier) from title and description."""
    t = title or ""
    d = description or ""
    min_y: Optional[int] = None
    max_y: Optional[int] = None

    m_range = YEARS_RANGE_RE.search(d)
    if m_range:
        y1, y2 = int(m_range.group(1)), int(m_range.group(2))
        if 0 <= y1 <= 20 and y1 <= y2 <= 25:
            min_y, max_y = y1, y2
    else:
        mins = [int(m.group(1)) for m in YEARS_MIN_RE.finditer(d) if 0 <= int(m.group(1)) <= 20]
        if mins:
            min_y = min(mins)

    # Determine seniority tier from title first, then years
    if LEAD_TITLE_RE.search(t):
        tier: JobSeniorityTier = "lead"
        if min_y is None:
            min_y = 7
    elif SENIOR_TITLE_RE.search(t):
        tier = "senior"
        if min_y is None:
            min_y = 5
    elif INTERN_TITLE_RE.search(t):
        tier = "intern"
        if min_y is None:
            min_y, max_y = 0, 1
    elif ENTRY_TITLE_RE.search(t):
        tier = "entry"
        if min_y is None:
            min_y, max_y = 0, 2
    elif MID_TITLE_RE.search(t):
        tier = "mid"
        if min_y is None:
            min_y, max_y = 2, 5
    elif min_y is not None:
        if min_y == 0:
            tier = "entry"
        elif min_y <= 2:
            tier = "entry"
        elif min_y <= 4:
            tier = "mid"
        elif min_y <= 7:
            tier = "senior"
        else:
            tier = "lead"
    else:
        tier = "unspecified"

    return min_y, max_y, tier


def evaluate_experience_fit(
    candidate_years: int,
    job_min_years: Optional[int],
    job_tier: JobSeniorityTier,
    filter_mode: ExperienceLevelFilter = "auto",
    strict: bool = True,
    max_years_above: int = 2,
) -> Tuple[bool, float, str]:
    """
    Returns (passes_filter, score_0_to_1, human_label).
    Guarantees a 1-year candidate NEVER gets shown 8-year Principal/Senior roles when strict=True!
    """
    if filter_mode == "any":
        return True, 0.85, f"Level: {job_tier.title()}" if job_tier != "unspecified" else "Open Experience Level"

    # Explicit LinkedIn-style level override
    if filter_mode != "auto":
        allowed_map = {
            "intern": {"intern", "entry"},
            "entry": {"intern", "entry", "unspecified"},
            "mid": {"entry", "mid", "unspecified"},
            "senior": {"mid", "senior", "unspecified"},
            "lead": {"senior", "lead", "unspecified"},
        }
        allowed = allowed_map.get(filter_mode, {"entry", "mid", "senior", "lead", "unspecified"})
        if strict and job_tier not in allowed:
            return False, 0.1, f"Filtered out ({job_tier.title()} mismatch)"
        # Also check numeric years for entry/intern
        if strict and filter_mode in ("intern", "entry") and job_min_years is not None and job_min_years > 3:
            return False, 0.1, f"Requires {job_min_years}+ yrs"
        return True, 0.95 if job_tier == filter_mode else 0.78, f"Matches {filter_mode.title()} Filter"

    # AUTO MODE: Match directly to candidate's actual CV years!
    cy = max(0, candidate_years)
    cap_years = cy + max_years_above

    # Hard block executive/principal/senior titles for early-career (<= 2 yrs) candidates
    if strict and cy <= 2:
        if job_tier in ("lead", "senior"):
            return False, 0.1, f"Too senior ({job_tier.title()})"
        if job_min_years is not None and job_min_years > cap_years:
            return False, 0.15, f"Requires {job_min_years}+ yrs (your CV: {cy} yr)"

    if strict and cy <= 4:
        if job_tier == "lead":
            return False, 0.15, "Lead/Principal role"
        if job_min_years is not None and job_min_years > cap_years:
            return False, 0.2, f"Requires {job_min_years}+ yrs"

    # Compute nuanced score for passing roles
    if job_min_years is None:
        if job_tier == "entry" and cy <= 3:
            return True, 1.0, f"Exact Level Fit (Entry / {cy} yr CV)"
        if job_tier == "mid" and 2 <= cy <= 6:
            return True, 1.0, f"Exact Level Fit (Mid / {cy} yrs CV)"
        if job_tier == "senior" and cy >= 5:
            return True, 1.0, f"Exact Level Fit (Senior / {cy} yrs CV)"
        return True, 0.85, "Flexible Experience Level"

    diff = job_min_years - cy
    if diff <= 0:
        # Candidate meets or slightly exceeds requirement
        if cy - job_min_years <= 3:
            return True, 1.0, f"Ideal Experience Match ({job_min_years}+ yrs req)"
        return True, 0.82, f"You Exceed Requirement ({job_min_years}+ yrs req)"
    if diff == 1:
        return True, 0.90, f"Strong Fit ({job_min_years}+ yrs req — 1 yr stretch)"
    if diff <= max_years_above:
        return True, 0.78, f"Reachable Stretch ({job_min_years}+ yrs req)"
    if not strict:
        return True, 0.35, f"High Stretch ({job_min_years}+ yrs req vs {cy} yr CV)"
    return False, 0.15, f"Requires {job_min_years}+ yrs"
