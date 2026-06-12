"""
Merges Query 1 mapping output with GT scores (matched by application name),
producing an enriched Applications: CSV for Query 2.

Usage:
    python queries/enrich_for_q2.py --s1 results/bank_mapping.csv --dataset bank
    python queries/enrich_for_q2.py --s1 results/ins_mapping.csv  --dataset ins

Output: queries/query2_<dataset>_enriched.txt
"""
import csv, io, re, argparse, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

GT = {
    "ins":  ROOT / "data" / "ground_truth_insurance_APQC.csv",
    "bank": ROOT / "data" / "ground_truth_BIAN_banking.csv",
}
INDUSTRY = {"ins": "Health Insurance", "bank": "Banking"}
REGION   = {"ins": "Australia",        "bank": "Australia"}

SCORE_COLS = ["domain","owner","Functional fit","Business criticality","Technical fit","lifecycle"]

def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()

def get_app_name(row):
    for k in row:
        if "application" in k.lower() and "name" in k.lower():
            return row[k].strip()
    return list(row.values())[0].strip()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--s1",      required=True)
    p.add_argument("--dataset", required=True, choices=["ins","bank"])
    args = p.parse_args()

    with open(GT[args.dataset], encoding="utf-8") as f:
        gt_by_name = {norm(r["application_name"]): r for r in csv.DictReader(f)}

    with open(args.s1, encoding="utf-8") as f:
        map_rows = list(csv.DictReader(f))

    COLS = ["Capability Name","Application Name"] + SCORE_COLS
    buf  = io.StringIO()
    w    = csv.DictWriter(buf, fieldnames=COLS, extrasaction="ignore")
    w.writeheader()

    matched = 0
    for row in map_rows:
        name    = get_app_name(row)
        gt      = gt_by_name.get(norm(name), {})
        enriched = {
            "Capability Name": row.get("Capability Name",""),
            "Application Name": name,
        }
        for col in SCORE_COLS:
            enriched[col] = gt.get(col, "")
        w.writerow(enriched)
        if gt: matched += 1

    apps_csv = buf.getvalue().strip()
    industry = INDUSTRY[args.dataset]
    region   = REGION[args.dataset]

    query2 = (
        f"Assess the provided application portfolio for {industry} in {region} "
        f"and flag the redundancies and capability gaps, also recommend the action.\n\n"
        f"Applications:\n{apps_csv}"
    )

    out = Path(__file__).parent / f"query2_{args.dataset}_enriched.txt"
    out.write_text(query2, encoding="utf-8")
    print(f"Written : {out}")
    print(f"Rows    : {len(map_rows)}  |  GT-matched scores: {matched}")

if __name__ == "__main__":
    main()
