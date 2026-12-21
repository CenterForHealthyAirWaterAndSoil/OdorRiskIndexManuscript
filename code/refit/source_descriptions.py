"""What residents say they smell, by zip: evidence for which odor sources the panel should use (checklist C1/D14).

Reads the raw Smell MyCity exports (smell description + additional comments), sorts each report's text into odor
types and named sources with keyword rules, and writes per-city and per-zip tables to training_panel_v2/review/:
  source_descriptions_<city>_types.csv    odor-type share by zip (reports with any text)
  source_descriptions_<city>_named.csv    named-source mentions by zip
  source_descriptions_summary.md          the headline tables

Keyword rules are deliberately simple and listed below so they can be argued with; a report can match several.
Reports are those that enter the panel (2018-01-01 to 2026-06-05, value >= 2 so 'just fine' is left out).
"""
import os, re
import pandas as pd

from training import config

OUT = os.path.join(config.OUT_DIR, "review")

ODOR_TYPES = {
    "sulfur / rotten egg": r"rotten[- ]?egg|\beggs?\b|sulf|sulph|h2s|hydrogen sulf",
    "sewage / sewer": r"sewage|sewer|septic|\bmsd\b|p\*\*p|f\*c\*s|feces|poop|sh\*t|manure|toilet|waste ?water",
    "industrial / coke / burning": r"industr|coke|\bcoal\b|\btar\b|mill\b|steel|metallic|burning (rubber|plastic|coal|metal)|acrid|smelt",
    "chemical / solvent / plastic": r"chemical|solvent|plastic|rubber|paint|petroleum|benzene|ammonia|chlorine|bleach|glue",
    "animal / slaughter / rendering": r"\bpigs?\b|\bhogs?\b|pork|slaughter|rendering|dead animal|\bmeat\b|blood|carcass|hide|tannery|animal",
    "garbage / landfill": r"garbage|trash|landfill|\bdump\b|rotting|decay|compost",
    "wood smoke / fire": r"wood ?smoke|fireplace|campfire|bonfire|brush fire|burning (wood|leaves)",
    "vehicle / diesel / exhaust": r"diesel|exhaust|\bbus\b|truck|car fumes",
    "food / bakery / mash": r"bread|baker|yeast|\bmash\b|bourbon|distill|whiske?y|brew|malt|cereal|coffee|sweet",
    "natural gas": r"natural gas|gas leak|mercaptan",
}

NAMED = {
    "pgh": {
        "Clairton Coke Works": r"clairton|coke works|coke plant|coking",
        "Edgar Thomson (Braddock)": r"edgar|thomson|\bet\b plant|braddock",
        "Irvin Works": r"irvin",
        "U.S. Steel (unspecified)": r"u\.? ?s\.? steel|\buss\b|mon valley works",
        "Shenango / Neville Island": r"shenango|neville",
        "ALCOSAN (sewage plant)": r"alcosan",
        "McConway & Torley (foundry)": r"mcconway|torley",
        "Allegheny Ludlum / ATI (Brackenridge)": r"ludlum|\bati\b|brackenridge",
        "Cheswick power plant": r"cheswick",
        "Koppers / tar plant": r"koppers",
        "Calgon Carbon": r"calgon",
        "landfill": r"landfill",
    },
    "lou": {
        "JBS / Swift (Butchertown)": r"\bjbs\b|\bjb\b|swift|butchertown|pork process|slaughter",
        "Tasman (hide processing, Geiger St)": r"tasman|geiger",
        "MSD / Morris Forman (sewer, wastewater)": r"\bmsd\b|morris forman|treatment plant|waste ?water",
        "Rubbertown": r"rubbertown|rubber town",
        "Chemours / DuPont": r"chemours|dupont|du pont",
        "American Synthetic Rubber": r"american synthetic|\basr\b",
        "Zeon": r"\bzeon\b",
        "Lubrizol": r"lubrizol",
        "LG&E (Mill Creek / Cane Run)": r"lg ?& ?e|mill creek|cane run",
        "distillery / bourbon": r"distill|bourbon|heaven hill|brown[- ]forman|whiske?y",
        "bakery": r"bakery|bread",
        "landfill": r"landfill|outer loop",
        "Ford plant": r"\bford\b",
        "Clariant": r"clariant|sud[- ]?chemie",
    },
}


def load(city):
    c = config.CITIES[city]
    r = pd.read_csv(c["reports"], dtype=str)
    r["value"] = pd.to_numeric(r["smell value"], errors="coerce")
    t = pd.to_datetime(pd.to_numeric(r["epoch time"]), unit="s", utc=True).dt.tz_convert(c["tz"])
    r["date"] = t.dt.strftime("%Y-%m-%d")
    r = r[(r.date >= config.START_DATE) & (r.date <= config.END_DATE) & (r.value >= 2)]
    r["text"] = (r["smell description"].fillna("") + " | " + r["additional comments"].fillna("")).str.lower()
    r["has_text"] = r.text.str.replace("|", "", regex=False).str.strip() != ""
    return r


def tag(r, rules):
    return pd.DataFrame({k: r.text.str.contains(p, regex=True) for k, p in rules.items()}, index=r.index)


def main():
    lines = ["# What residents say they smell (reports of value 2-5, 2018-01-01 to 2026-06-05)", ""]
    for city in ("pgh", "lou"):
        r = load(city)
        rt = r[r.has_text]
        types, named = tag(rt, ODOR_TYPES), tag(rt, NAMED[city])
        z = rt.zipcode
        by_type = types.groupby(z).mean().mul(100).round(1)
        by_type.insert(0, "n_with_text", rt.groupby("zipcode").size())
        by_type.sort_values("n_with_text", ascending=False).to_csv(os.path.join(OUT, f"source_descriptions_{city}_types.csv"))
        by_named = named.groupby(z).sum()
        by_named.insert(0, "n_with_text", rt.groupby("zipcode").size())
        by_named.sort_values("n_with_text", ascending=False).to_csv(os.path.join(OUT, f"source_descriptions_{city}_named.csv"))

        name = config.CITIES[city]["name"]
        lines += [f"## {name}", "", f"{len(r):,} reports; {len(rt):,} ({len(rt) / len(r):.0%}) have text.", "",
                  "| odor type | reports | share of reports with text |", "|---|---|---|"]
        for k in types.columns:
            lines.append(f"| {k} | {int(types[k].sum()):,} | {types[k].mean():.1%} |")
        lines += ["", "| named source | mentions | zips with 10+ mentions (count) |", "|---|---|---|"]
        for k in named.columns:
            top = by_named[k][by_named[k] >= 10].sort_values(ascending=False)
            lines.append(f"| {k} | {int(named[k].sum()):,} | " + ", ".join(f"{zz} ({n})" for zz, n in top.head(8).items()) + " |")
        lines.append("")
    with open(os.path.join(OUT, "source_descriptions_summary.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
