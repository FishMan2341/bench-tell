"""Who appealed each forecast case, where it came from, and whether it belongs on the page.

Read from three public court sources: the recording itself (what the first lawyer and the presiding judge say),
the court's December 2026 calendar, and orders the court has published in the case. Writes research/forecast_parties.csv.
Needs the local timelines and voice prints only to count recognised judges."""
import csv, json, sys
import numpy as np
sys.path.insert(0, ".")
from benchtell import features as F

D, P = "district court", "Patent Office"
CAL = "calendar"
# appeal: (appellant, appellee, origin, where the origin was read, what was heard)
WHO = {
    "25-1570": ("Laboratory Corporation of America Holdings", "Ravgen, Inc.", D, CAL, "first lawyer argues against the verdict on LabCorp's behalf; second speaks for Ravgen"),
    "25-2000": ("Cellulose Material Solutions, LLC", "SC Marketing Group, Inc.", D, CAL, "first lawyer: 'I represent the appellant, Cellulose Material Solutions'"),
    "25-1490": ("Evolve BioSystems, Inc.", "Abbott Laboratories", D, "recording", "first lawyer speaks for Evolve and the University of California against summary judgment"),
    "25-1509": ("Guntert & Zimmerman Const. Div., Inc.", "GOMACO Corporation", D, "recording", "first lawyer: 'for the appellant'; second speaks for GOMACO"),
    "25-1982": ("Enovsys LLC", "Uber Technologies, Inc.", D, "recording", "first lawyer speaks for Enovsys, second for Uber"),
    "25-1525": ("VL Collective IP, LLC", "Netflix, Inc.", P, "recording", "first lawyer: 'for the appellant, VideoLabs'"),
    "25-1355": ("Fresenius Kabi USA, LLC", "Heron Therapeutics, Inc.", D, "recording", "second lawyer: 'Fresenius hasn't shown that those factual findings are clearly erroneous'"),
    "24-2281": ("Netlist, Inc.", "Micron Technology, Inc.", D, "order", "caption of the court's order"),
    "25-1713": ("Applied Predictive Technologies, Inc.", "MarketDial, Inc.", D, "recording", "first lawyer: 'on behalf of APT, the appellants here'"),
    "25-1654": ("J&M Manufacturing Co., Inc.", "Kinze Manufacturing, Inc.", D, "order", "first lawyer: 'for the appellant J&M'; caption of the court's order"),
    "25-1319": ("Orckit Corp.", "Cisco Systems, Inc.", P, "recording", "first lawyer: 'for appellant Orckit Corporation'"),
    "26-1581": ("Moderna, Inc.", "Arbutus Biopharma Corporation", D, "recording", "first lawyer speaks for Moderna; the last asks the court 'to affirm' for Arbutus"),
    "25-1875": ("Aurobindo Pharma Ltd.", "Acadia Pharmaceuticals Inc.", D, "recording", "presiding judge calls it as Aurobindo and MSN v. Acadia; two lawyers speak for the appellants"),
    "26-1828": ("9878866 Canada Inc.", "Intake Breathing Technology, LLC", D, CAL, "first lawyer attacks a preliminary injunction; second defends it for Intake"),
    "25-1638": ("Meta Platforms, Inc.", "AlmondNet, Inc.", P, "order", "caption of the court's order"),
    "24-2194": ("HEC", "Novartis Pharmaceuticals Corporation", D, CAL, "first lawyer speaks for HEC, a defendant alongside Accord; second for Novartis"),
    "25-1482": ("Luxer Corp.", "Package Concierge, Inc.", D, "order", "caption of the court's order in the joined appeal 25-1481, 11 April 2025"),
    "25-1037": ("Zhuhai CosMx Battery Co., Ltd.", "Ningde Amperex Technology Ltd.", D, "order", "caption of the court's order"),
    "25-1883": ("Iconic Mars Corporation", "Kaotica IP Corp.", D, "recording", "first lawyer: 'I, counsel for Iconic'; second speaks for Kaotica"),
    "25-1936": ("Micron Technology Texas, LLC", "Netlist, Inc.", D, "order", "caption of the court's order"),
    "24-1894": ("Natera, Inc.", "CareDx, Inc.", D, "recording", "first lawyer attacks the ruling that overrode Natera's verdict; second speaks for CareDx"),
    "25-1645": ("Aesthetics Biomedical, Inc.", "Sung Hwan E&B Co. Ltd.", P, "recording", "first lawyer speaks for Aesthetics Biomedical: 'an appeal from TTAB'"),
    "25-1435": ("Sony Interactive Entertainment LLC", "Quantum Imaging LLC", P, CAL, "first lawyer speaks for Sony, second for Quantum"),
    "26-2028": ("Advanced Accelerator Applications USA, Inc.", "Curium US LLC", D, CAL, "first lawyer speaks for Advanced Accelerator"),
    "26-1960": ("Advanced Accelerator Applications USA, Inc.", "Lantheus Medical Imaging, Inc.", D, CAL, "first lawyer speaks for Advanced Accelerator; second for 'the Lantheus appellees'"),
    "25-1659": ("Optoma Technology, Inc.", "Maxell, Ltd.", D, "recording", "first lawyer speaks for Optoma"),
    "25-1756": ("ModernaTX, Inc.", "BioNTech SE", P, CAL, "second lawyer: 'Moderna is here arguing'"),
    "25-2070": ("Shield Arms, LLC", "Palmetto State Armory, LLC", D, CAL, "first lawyer: 'for the appellant Shield Arms'"),
    "25-1377": ("Intel Corporation", "BeSang Inc.", P, "recording", "first lawyer says the board erred in finding no obviousness; second answers Intel's petition"),
    "25-1417": ("SDNW Inc.", "Brycer, L.P.", P, "recording", "first lawyer speaks for SDNW; second for 'appellees Brycer'"),
    "25-1730": ("Fuel Automation Station, LLC", "Permian Global Inc.", P, "recording", "first lawyer speaks for Fuel Automation Station; second defends 'our petition'"),
    "25-1599": ("Nuhn Industries Ltd.", "Bazooka-Farmstar, LLC", P, "recording", "first lawyer: 'We represent the appellant and patent owner, Nuhn'"),
    "24-2330": ("Eagle View Technologies, Inc.", "Nearmap US, Inc.", P, "order", "caption of the court's order"),
    "25-1840": ("Ingenus Pharmaceuticals, LLC", "Nexus Pharmaceuticals, Inc.", D, "recording", "second lawyer: 'on behalf of appellee Nexus Pharmaceuticals'"),
    "24-2203": ("Samsung Electronics Co., Ltd.", "Netlist, Inc.", D, "order", "caption of the court's order"),
    "23-2298": ("VLSI Technology LLC", "Patent Quality Assurance LLC", P, "recording", "first lawyer says the sanction on PQA was too light; the last speaks for PQA and asks to affirm"),
    "25-1585": ("Never-Search, Inc.", "Google LLC", D, "recording", "first lawyer asks to reverse; second speaks for Google and others"),
    "25-2123": ("SilcoTek Corp.", "Waters Corporation", D, CAL, "second lawyer speaks for Waters"),
    "25-1742": ("Repeat Precision, LLC", "DynaEnergetics Europe GmbH", D, "recording", "second lawyer speaks for DynaEnergetics, 'the appellees'"),
    "25-1646": ("Omni MedSci, Inc.", "Apple Inc.", P, CAL, "second lawyer speaks for Apple"),
    "25-2136": ("Nuhn Industries Ltd.", "Bazooka-Farmstar, LLC", P, "recording", "first lawyer attacks the board's decision on Nuhn's patent; second speaks for Bazooka-Farmstar"),
    "25-2018": ("NJOY, LLC", "JUUL Labs, Inc.", P, CAL, "first lawyer says the patent should be cancelled; second speaks for the appellee"),
    "25-1790": ("Ouster, Inc.", "Hesai Technology Co., Ltd.", P, CAL, "second lawyer speaks for Hesai"),
    "25-1923": ("Nuhn Industries Ltd.", "Bazooka-Farmstar, LLC", P, "recording", "first lawyer attacks the board's decision on Nuhn's patent; second defends it"),
    "25-2052": ("Sutter Home Winery, Inc.", "Roar Spirits, LLC", P, CAL, "first lawyer argues that two trademarks are alike"),
    "25-1816": ("Globalprivatequity.com, Inc.", "The Debt Exchange, Inc.", D, CAL, "second lawyer: 'for the appellee, the Debt Exchange'"),
}
OUT = {
    "24-2203": "already closed: dismissed by agreement on 17 August 2026",
    "24-2281": "already closed: dismissed by agreement on 16 October 2026",
    "25-1037": "already closed: dismissed by agreement on 9 June 2026; both sides had appealed",
    "25-1936": "already closed: dismissed by agreement on 10 November 2026",
    "24-2330": "already closed: sent back to the Patent Office at the office's request on 25 June 2026",
    "23-2298": "already closed: ruled on 3 December 2026 in the joined appeal 23-2158, affirmed in part and dismissed in part",
    "25-1377": "already closed: affirmed on 30 October 2026 in the joined appeal 25-1320",
    "25-1645": "a trademark appeal, not a patent one",
    "25-2052": "a trademark appeal, not a patent one",
    "25-1713": "about legal fees in a trade-secret case, not a patent",
}
APART = "sides probably split wrongly, so the number is unreliable; listed apart from the main table"
# Second at which the appellee's side starts, read from full transcripts of the six arguments where the change looked wrong
REAL_CHANGE = {"25-1355": 902, "25-1875": 827, "26-1581": 1948, "25-1840": 851, "25-1659": 639, "23-2298": 1191}

prints, change = dict(np.load("work/voiceprints.npz")), {c[0]: c[3] for c in json.load(open("research/party_cases.json", encoding="utf8"))}
rows = list(csv.DictReader(open("results/forecast_2026-12-27.csv", encoding="utf8")))
assert {r["appeal"] for r in rows} == set(WHO)
with open("research/forecast_parties.csv", "w", newline="", encoding="utf8") as h:
    w = csv.writer(h, lineterminator="\n")
    w.writerow("appeal,shown,why_not_shown,appellant,appellee,came_from,came_from_read_in,heard_or_read,judges_recognised,change_of_sides_pipeline_s,change_of_sides_words_s".split(","))
    for r in rows:
        n = r["appeal"]
        p = F.podium(dict(np.load(f"work/timelines/{n}_{r['argued']}.npz")), prints)
        w.writerow([n, "no" if n in OUT else "apart" if n in REAL_CHANGE else "yes", OUT.get(n, APART if n in REAL_CHANGE else ""), *WHO[n], len({x for x in p["names"] if x}), change[n], REAL_CHANGE.get(n, "")])
