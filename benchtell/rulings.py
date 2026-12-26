"""Read a ruling: what happened, which judges, and whether the case fits the test."""
import io, re

PATENT = ("DCT", "PTO", "ITC")


def read_pdf(b):
    from pypdf import PdfReader
    t = [p.extract_text() or "" for p in PdfReader(io.BytesIO(b)).pages]
    return "\n".join(t[:4])[:6000], "\n".join(t)


def disposition(full):
    for m in list(re.finditer(r"\n\s*(?:AFFIRMED|REVERSED|VACATED|DISMISSED|REMANDED)[^\n]*", full))[:6]:
        c = full[max(0, m.start() - 160):m.end() + 200]
        q = re.search(r"\n\s*((?:AFFIRMED|REVERSED|VACATED|DISMISSED|REMANDED)[^a-z]*)", c)
        if q:
            return re.sub(r"\s+", " ", q.group(1).split("COSTS")[0].split("Case")[0]).strip(" C.")[:120]


def outcome(s):
    """affirm, reverse, partial, dismiss or None. The appellant 'wins something' on reverse or partial."""
    if s is None:
        return None
    f = [k for k in ("AFFIRMED", "REVERSED", "VACATED", "REMANDED", "DISMISSED") if k in s]
    if f == ["AFFIRMED"] and "PART" not in s:
        return "affirm"
    if set(f) & {"REVERSED", "VACATED", "REMANDED"}:
        return "partial" if "AFFIRMED" in f else "reverse"
    if f == ["DISMISSED"]:
        return "dismiss"
    if "AFFIRMED" in f:
        return "affirm"


def panel(head):
    m = re.search(r"Before\s+(.{5,140}?),?\s+(?:Circuit|Chief|District)", head, re.S) or re.search(r"PER\s+CURIAM\s*\((.{5,140}?),?\s+(?:Circuit|Chief|District)", head, re.S)
    if not m:
        return []
    m2 = re.search(re.escape(m.group(1)[:12]) + r".{0,220}?Judges", head, re.S)
    s = re.sub(r"\s+", " ", re.sub(r"-\s*\n\s*", "", m2.group(0) if m2 else m.group(1)))
    return re.findall(r"\b[A-Z][A-Z’'O]{2,}\b", s)[:3]


def loose_panel(head, known):
    """Known circuit judges named in the panel line, whatever the spacing, line breaks or visiting judges."""
    m = re.search(r"(?:Before|CURIAM\s*\()(.{5,260})", head, re.S)
    s = re.sub(r"[^A-Z]", "", re.split(r"\d|AFFIRMED|\.\s*\n", m.group(1))[0].upper()) if m else ""
    return sorted(k for k in known if re.sub(r"[^A-Z]", "", k) in s)[:3]


def en_banc(head):
    """More than three judges named between 'Before' and the 'Judges.' that closes the list."""
    m = re.search(r"Before\s+(.{5,500}?)Judges\s*\.", head, re.S)
    if not m:
        return False
    s = re.sub(r"\s+", " ", re.sub(r"-\s*\n\s*", "", m.group(1)))
    return len(re.findall(r"\b[A-Z][A-Z’'O]{2,}\b", s)) > 3


def cross_appeal(head):
    return bool(re.search(r"cross\s*-?\s*\n?\s*-?\s*appell", head, re.I))
