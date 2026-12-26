"""Everything that touches the network: the court's own listings, opinions and recordings, and the two voice models."""
import hashlib, json, re, time, urllib.parse, urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (compatible; research-script/1.0)"
SITE = "https://www.cafc.uscourts.gov"
MODELS = {
    "silero_vad.onnx": ("https://github.com/snakers4/silero-vad/raw/master/src/silero_vad/data/silero_vad.onnx", "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31"),
    "campp.onnx": ("https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/wespeaker_en_voxceleb_CAM++.onnx", "00eddc01af58afef93d870df1138e41711619b4b7c1c505b48106ee003daa833"),
}


def get(url, data=None, tries=5, method=None):
    h = {"User-Agent": UA}
    if data:
        h["X-Requested-With"] = "XMLHttpRequest"
    for t in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=180)
            return dict(r.headers) if method == "HEAD" else r.read()
        except Exception:
            if t == tries - 1:
                raise
            time.sleep(5 * (t + 1))


def table(page, tid, ncol, stop_year):
    """Rows of one of the court's public tables, newest first, back to stop_year."""
    nonce = re.search(r'wdtNonceFrontendServerSide_%d" value="([^"]+)' % tid, get(SITE + page).decode("utf8", "replace")).group(1)
    out = []
    while True:
        d = {"draw": 1, "start": len(out), "length": 1000, "order[0][column]": 0, "order[0][dir]": "desc", "search[value]": "", "search[regex]": "false", "wdtNonce": nonce}
        for i in range(ncol):
            d |= {f"columns[{i}][data]": i, f"columns[{i}][name]": "", f"columns[{i}][searchable]": "true", f"columns[{i}][orderable]": "true", f"columns[{i}][search][value]": "", f"columns[{i}][search][regex]": "false"}
        rows = json.loads(get(SITE + f"/wp-admin/admin-ajax.php?action=get_wdtable&table_id={tid}", urllib.parse.urlencode(d).encode()))["data"]
        out += rows
        if not rows or int(rows[-1][0][-4:]) < stop_year:
            return out
        time.sleep(2)


def arguments(stop_year):
    return table("/home/oral-argument/listen-to-oral-arguments/", 8, 3, stop_year)


def decisions(stop_year):
    return table("/home/case-information/opinions-orders/", 1, 7, stop_year)


def models(folder):
    """Download the voice models once and check their hashes. They are not redistributed here."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, (url, sha) in MODELS.items():
        f = folder / name
        if not f.exists():
            f.write_bytes(get(url))
        if hashlib.sha256(f.read_bytes()).hexdigest() != sha:
            raise ValueError(f"{name} is not the file this project was tested with")
    return folder
