from __future__ import annotations
import argparse,json
from pathlib import Path

def read(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--human-manifest",action="append",required=True)
    ap.add_argument("--pseudo-manifest",required=True)
    ap.add_argument("--output",required=True)
    a=ap.parse_args()
    rows=[]; ids=set(); hashes=set(); counts={}
    for path in a.human_manifest:
        for row in read(path):
            if not str(row.get("text") or "").strip(): raise ValueError(f"empty human label: {row.get('sample_id')}")
            sid=str(row["sample_id"]); h=str(row.get("audio_sha256") or "")
            if sid in ids or (h and h in hashes): continue
            ids.add(sid)
            if h: hashes.add(h)
            row["label_source"]="human"; rows.append(row)
            key=str(row.get("source_dataset","unspecified")); counts[key]=counts.get(key,0)+1
    for row in read(a.pseudo_manifest):
        if (
            not str(row.get("text") or "").strip()
            or row.get("label_source") not in {"teacher_pseudo", "teacher_consensus"}
        ):
            raise ValueError(f"invalid pseudo-label training row: {row.get('sample_id')}")
        if row.get("label_source") == "teacher_consensus":
            teacher_families = set(row.get("teacher_families") or [])
            required_families = {
                "whisper_seq2seq",
                "indicconformer_ctc",
                "sravaani_fastconformer_tdt",
            }
            if not required_families.issubset(teacher_families):
                missing = sorted(required_families - teacher_families)
                raise ValueError(
                    f"consensus pseudo-label is missing independent teacher provenance "
                    f"{missing}: {row.get('sample_id')}"
                )
        sid=str(row["sample_id"]); h=str(row.get("audio_sha256") or "")
        if sid in ids or (h and h in hashes): continue
        ids.add(sid)
        if h: hashes.add(h)
        rows.append(row)
        key=str(row.get("source_dataset","unspecified")); counts[key]=counts.get(key,0)+1
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
    report={"output":str(out),"training_records":len(rows),"human_records":sum(x.get("label_source")=="human" for x in rows),
      "teacher_pseudo_records":sum(x.get("label_source") in {"teacher_pseudo", "teacher_consensus"} for x in rows),
      "teacher_consensus_records":sum(x.get("label_source")=="teacher_consensus" for x in rows),
      "records_by_source_dataset":counts,"duplicate_audio_or_ids_skipped":True,"validation_test_manifests_read":False,"human_references_overwritten":False}
    out.with_suffix(".report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
