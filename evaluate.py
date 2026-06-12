"""
APMBench — Evaluation Script
==============================
Evaluates pre-generated agent outputs against expert ground truth.

Metrics:
  System 1 — Capability Mapping
    Task Completion   : % of apps mapped to >=1 capability in valid CSV output
    Semantic Match    : % of mapped apps whose capability matches GT L1
                        via SBERT cosine similarity (threshold 0.6)
    Mean Similarity   : average SBERT cosine score across all mapped apps

  System 2 — Portfolio Assessment
    Task Completion   : % of apps with both redundancy flag AND actionable recommendation
    Rec Accuracy      : % of TIME labels matching GT exactly
    Macro F1          : macro-averaged F1 across Tolerate/Invest/Migrate/Eliminate

Supports multiple runs -> mean +/- stdev.

Usage:
  # Single run
  python evaluate.py --dataset bank --s1 results/bank_mapping.csv --s2 results/bank_assessment.csv

  # 3 runs -> mean +/- stdev
  python evaluate.py --dataset bank \
    --s1 results/bank_mapping_r1.csv results/bank_mapping_r2.csv results/bank_mapping_r3.csv \
    --s2 results/bank_assessment_r1.csv results/bank_assessment_r2.csv results/bank_assessment_r3.csv

Requirements:
  pip install sentence-transformers

Outputs (--out folder):
  eval_s1_runs.csv     per-app S1 scores (all runs)
  eval_s2_runs.csv     per-app S2 scores (all runs)
  eval_summary.csv     mean +/- stdev table  ->  paper TABLE
  eval_confusion.csv   per-class P/R/F1      ->  paper FIGURE
"""

import argparse, csv, re, sys, os, statistics
from pathlib import Path
from collections import defaultdict

ROOT     = Path(__file__).parent
DATA_DIR = ROOT / "data"
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

# ── SBERT (falls back to TF-IDF if not installed) ─────────────────────────────
try:
    from sentence_transformers import SentenceTransformer, util as st_util
    _sbert = SentenceTransformer("all-MiniLM-L6-v2")
    SBERT_AVAILABLE = True
    print("SBERT model loaded (all-MiniLM-L6-v2)")
except ImportError:
    SBERT_AVAILABLE = False
    print("WARNING: sentence-transformers not installed. Run: pip install sentence-transformers")
    print("         Falling back to TF-IDF cosine similarity.\n")
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity as sklearn_cos

SBERT_THRESHOLD = 0.6

# ── Datasets ──────────────────────────────────────────────────────────────────
DATASETS = {
    "ins":  {"name": "Insurance — Synthetic (59 apps)",
             "file": DATA_DIR / "ground_truth_insurance_APQC.csv"},
    "bank": {"name": "Banking (BIAN V9.1)",
             "file": DATA_DIR / "ground_truth_BIAN_banking.csv"},
}

REC_CLASSES = ["Tolerate", "Invest", "Migrate", "Eliminate"]

LABEL_MAP = {
    "tolerate":"Tolerate", "invest":"Invest",
    "migrate":"Migrate",   "eliminate":"Eliminate",
    "retain":"Tolerate",   "renovate":"Invest",
    "consolidate":"Migrate","retire":"Eliminate",
    "replace":"Migrate",
}

# ── Helpers ───────────────────────────────────────────────────────────────────
def semantic_sim(pred, ref):
    if not pred or not ref: return 0.0
    if SBERT_AVAILABLE:
        emb = _sbert.encode([pred, ref], convert_to_tensor=True)
        return float(st_util.cos_sim(emb[0], emb[1]))
    vect = TfidfVectorizer().fit_transform([pred, ref])
    return float(sklearn_cos(vect[0], vect[1])[0][0])

def norm_name(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()

def load_gt(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))

def load_csv(path):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if any(v.strip() for v in r.values())]

def normalise_rec(s):
    s = s.lower().strip()
    for k, v in LABEL_MAP.items():
        if k in s: return v
    return s.capitalize()

def get_col(row, *keywords):
    for k in row:
        if all(w in k.lower() for w in keywords):
            v = row[k]
            return v.strip() if v is not None else ""
    return ""

def get_app_name(row):
    v = get_col(row, "application", "name")
    return v if v else list(row.values())[0].strip()

def pct(n, d): return n / d if d else 0.0

def fmt_ms(values):
    if len(values) == 1: return f"{values[0]:.1%}"
    return f"{statistics.mean(values):.1%} ± {statistics.pstdev(values):.1%}"

def fmt_mf(values):
    if len(values) == 1: return f"{values[0]:.3f}"
    return f"{statistics.mean(values):.3f} ± {statistics.pstdev(values):.3f}"

def save_csv(rows, path):
    if not rows: return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), extrasaction="ignore")
        w.writeheader(); w.writerows(rows)
    print(f"  -> {path}")

# ── System 1 ──────────────────────────────────────────────────────────────────
def score_s1(gt_rows, map_rows, run_label=""):
    gt_by_name = {norm_name(r["application_name"]): r for r in gt_rows}
    pred = {}
    for row in map_rows:
        name = norm_name(get_app_name(row))
        cap  = get_col(row, "capability", "name") or get_col(row, "capability")
        if name and cap and name not in pred:
            pred[name] = cap

    attempted   = set(pred.keys()) & set(gt_by_name.keys())
    total       = len(gt_rows)
    mapped      = len(attempted)
    task_comp   = pct(mapped, total)
    sem_correct = 0
    sim_scores  = []
    per_app     = []

    for gt_name, gt in gt_by_name.items():
        app_display = gt["application_name"]
        gt_l1       = gt.get("Capability L1", "").strip()
        # Compare against best-matching GT level (L1/L2/L3) — handles abstract L1 labels in formal taxonomies
        gt_levels   = [gt.get(f"Capability L{i}", "").strip() for i in (1, 2, 3)]
        gt_levels   = [v for v in gt_levels if v]

        if gt_name not in pred:
            per_app.append({"run": run_label, "application_name": app_display,
                            "predicted_capability": "", "gt_l1": gt_l1,
                            "mapped": False, "sbert_score": None, "match": None})
            continue

        predicted = pred[gt_name]
        sim       = max(semantic_sim(predicted, ref) for ref in gt_levels) if gt_levels else 0.0
        match     = sim >= SBERT_THRESHOLD
        if match: sem_correct += 1
        sim_scores.append(sim)
        per_app.append({"run": run_label, "application_name": app_display,
                        "predicted_capability": predicted, "gt_l1": gt_l1,
                        "mapped": True, "sbert_score": round(sim, 4), "match": match})

    sem_match = pct(sem_correct, mapped)
    mean_sim  = statistics.mean(sim_scores) if sim_scores else 0.0
    print(f"    [{run_label}] TC={task_comp:.1%}  SemanticMatch={sem_match:.1%}  MeanSim={mean_sim:.3f}")
    return {"task_completion": task_comp, "semantic_match": sem_match,
            "mean_similarity": mean_sim}, per_app

# ── System 2 ──────────────────────────────────────────────────────────────────
def score_s2(gt_rows, assess_rows, run_label=""):
    gt_by_name = {norm_name(r["application_name"]): r for r in gt_rows}
    pred_rec, pred_red = {}, {}
    for row in assess_rows:
        name = norm_name(get_app_name(row))
        rec  = get_col(row, "recommend")
        red  = get_col(row, "redundancy")
        if name:
            if rec: pred_rec[name] = normalise_rec(rec)
            if red: pred_red[name] = red.strip()

    # TC: app must have BOTH redundancy flag AND recommendation
    attempted = {n for n in set(pred_rec) | set(pred_red)
                 if n in pred_rec and pred_rec[n]
                 and n in pred_red and pred_red[n]} & set(gt_by_name.keys())
    task_comp = pct(len(attempted), len(gt_rows))

    counts  = {c: {"tp":0,"fp":0,"fn":0} for c in REC_CLASSES}
    correct = 0
    per_app = []

    for gt_name, gt in gt_by_name.items():
        app_display = gt["application_name"]
        gt_rec      = normalise_rec(gt.get("Rationalisation Status", ""))
        has_both    = (gt_name in pred_rec and pred_rec[gt_name]
                       and gt_name in pred_red and pred_red[gt_name])

        if not has_both:
            per_app.append({"run": run_label, "application_name": app_display,
                            "predicted_rec": pred_rec.get(gt_name,""),
                            "redundancy_flag": pred_red.get(gt_name,""),
                            "gt_rec": gt_rec, "assessed": False, "correct": None})
            continue

        p = pred_rec[gt_name]
        is_correct = (p == gt_rec)
        if is_correct:
            correct += 1
            if p in counts: counts[p]["tp"] += 1
        else:
            if p in counts: counts[p]["fp"] += 1
            if gt_rec in counts: counts[gt_rec]["fn"] += 1

        per_app.append({"run": run_label, "application_name": app_display,
                        "predicted_rec": p, "redundancy_flag": pred_red[gt_name],
                        "gt_rec": gt_rec, "assessed": True, "correct": is_correct})

    assessed = len(attempted)
    rec_acc  = pct(correct, assessed)
    f1s = []
    for c in REC_CLASSES:
        tp,fp,fn = counts[c]["tp"],counts[c]["fp"],counts[c]["fn"]
        pr=pct(tp,tp+fp); rc=pct(tp,tp+fn)
        f1s.append(2*pr*rc/(pr+rc) if (pr+rc) else 0.0)
    macro_f1 = sum(f1s)/len(f1s)

    print(f"    [{run_label}] TC={task_comp:.1%}  Acc={rec_acc:.1%}  MacroF1={macro_f1:.3f}")
    return {"task_completion": task_comp, "rec_accuracy": rec_acc,
            "macro_f1": macro_f1, "counts": counts}, per_app

def build_confusion(counts_list):
    agg = {c: {"tp":0,"fp":0,"fn":0} for c in REC_CLASSES}
    for counts in counts_list:
        for c in REC_CLASSES:
            for k in ("tp","fp","fn"): agg[c][k] += counts[c][k]
    rows = []
    for c in REC_CLASSES:
        tp,fp,fn = agg[c]["tp"],agg[c]["fp"],agg[c]["fn"]
        pr=pct(tp,tp+fp); rc=pct(tp,tp+fn)
        f1=2*pr*rc/(pr+rc) if (pr+rc) else 0.0
        rows.append({"Class":c,"TP":tp,"FP":fp,"FN":fn,
                     "Precision":round(pr,3),"Recall":round(rc,3),"F1":round(f1,3)})
    return rows

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    p = argparse.ArgumentParser(description="APMBench evaluation")
    p.add_argument("--dataset", choices=["ins","bank"], required=True)
    p.add_argument("--s1", nargs="+", default=None,
                   help="Mapping CSV file(s), one per run")
    p.add_argument("--s2", nargs="+", default=None,
                   help="Assessment CSV file(s), one per run")
    p.add_argument("--out", default="results")
    args = p.parse_args()

    if not args.s1 and not args.s2:
        p.error("Provide at least --s1 or --s2")

    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    ds      = DATASETS[args.dataset]
    gt_rows = load_gt(ds["file"])
    print(f"\nDataset : {ds['name']}  ({len(gt_rows)} apps)\n")

    summary     = {"Dataset": ds["name"]}
    counts_list = []

    if args.s1:
        print(f"── System 1  ({len(args.s1)} run(s)) ────────────────")
        all_m, all_pa = [], []
        for i, f in enumerate(args.s1):
            rows = load_csv(f)
            m, pa = score_s1(gt_rows, rows, f"run{i+1}")
            all_m.append(m); all_pa.extend(pa)
        summary["S1_TaskCompletion"] = fmt_ms([m["task_completion"]  for m in all_m])
        summary["S1_SemanticMatch"]  = fmt_ms([m["semantic_match"]   for m in all_m])
        summary["S1_MeanSimilarity"] = fmt_mf([m["mean_similarity"]  for m in all_m])
        save_csv(all_pa, out_dir / "eval_s1_runs.csv")

    if args.s2:
        print(f"\n── System 2  ({len(args.s2)} run(s)) ────────────────")
        all_m, all_pa = [], []
        for i, f in enumerate(args.s2):
            rows = load_csv(f)
            m, pa = score_s2(gt_rows, rows, f"run{i+1}")
            all_m.append(m); all_pa.extend(pa)
            counts_list.append(m["counts"])
        summary["S2_TaskCompletion"] = fmt_ms([m["task_completion"] for m in all_m])
        summary["S2_RecAccuracy"]    = fmt_ms([m["rec_accuracy"]    for m in all_m])
        summary["S2_MacroF1"]        = fmt_mf([m["macro_f1"]        for m in all_m])
        save_csv(all_pa, out_dir / "eval_s2_runs.csv")
        save_csv(build_confusion(counts_list), out_dir / "eval_confusion.csv")

    save_csv([summary], out_dir / "eval_summary.csv")

    print(f"\n── Summary ──────────────────────────────────────")
    for k, v in summary.items():
        if k != "Dataset": print(f"  {k:<30} {v}")
    print(f"\nResults in {out_dir}/\n")


if __name__ == "__main__":
    main()
