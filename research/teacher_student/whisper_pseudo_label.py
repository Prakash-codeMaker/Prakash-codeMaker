from __future__ import annotations
import argparse, hashlib, json, math, time
from pathlib import Path

def sha_files(root):
    out={}
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in {".bin",".safetensors",".json"}: continue
        h=hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
        out[str(p.relative_to(root))]=h.hexdigest()
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--manifest",required=True); ap.add_argument("--model-path",required=True); ap.add_argument("--output",required=True)
    ap.add_argument("--model-id",required=True); ap.add_argument("--model-revision",required=True); ap.add_argument("--model-license",required=True)
    ap.add_argument("--language",default="hi"); ap.add_argument("--min-avg-logprob",type=float,default=-0.75)
    ap.add_argument("--max-no-speech-probability",type=float,default=0.35); ap.add_argument("--max-compression-ratio",type=float,default=2.4)
    ap.add_argument("--rights-reviewed",action="store_true"); ap.add_argument("--distillation-permitted",action="store_true")
    ap.add_argument("--cpu-threads",type=int,default=2)
    a=ap.parse_args()
    if a.distillation_permitted and not a.rights_reviewed: ap.error("--distillation-permitted requires --rights-reviewed")
    if a.distillation_permitted and a.model_license.lower() not in {"apache-2.0","mit"}: ap.error("only reviewed Apache-2.0 or MIT teachers are enabled")
    from faster_whisper import WhisperModel
    rows=[json.loads(x) for x in Path(a.manifest).read_text(encoding="utf-8").splitlines() if x.strip()]
    if not rows: raise ValueError("unlabelled manifest is empty")
    for row in rows:
        if str(row.get("text") or "").strip(): raise ValueError("refusing to pseudo-label an audio row with existing human text")
        if not Path(row["audio_path"]).is_file(): raise FileNotFoundError(row["audio_path"])
    root=Path(a.model_path)
    model=WhisperModel(str(root),device="cpu",compute_type="int8",cpu_threads=a.cpu_threads,num_workers=1)
    weights=sha_files(root); accepted=[]; rejected={"empty":0,"logprob":0,"no_speech":0,"compression":0,"script":0}
    total_sec=0; started=time.perf_counter()
    for i,row in enumerate(rows,1):
        total_sec+=float(row.get("duration_seconds") or 0)
        segments,_=model.transcribe(row["audio_path"],language=a.language,task="transcribe",beam_size=1,condition_on_previous_text=False,vad_filter=False)
        segments=list(segments); text=" ".join(x.text.strip() for x in segments).strip()
        if not text: rejected["empty"]+=1; continue
        avg=sum(float(x.avg_logprob) for x in segments)/len(segments)
        nospeech=max(float(x.no_speech_prob) for x in segments)
        compression=max(float(x.compression_ratio) for x in segments)
        if avg<a.min_avg_logprob: rejected["logprob"]+=1; continue
        if nospeech>a.max_no_speech_probability: rejected["no_speech"]+=1; continue
        if compression>a.max_compression_ratio: rejected["compression"]+=1; continue
        devanagari=sum(ch.isalpha() and 0x0900 <= ord(ch) <= 0x097F for ch in text)
        letters=sum(ch.isalpha() for ch in text)
        ratio=devanagari/max(1,letters)
        if letters and ratio<0.45: rejected["script"]+=1; continue
        confidence=max(0,min(1,math.exp(min(0,avg))*(1-nospeech)))
        accepted.append({"sample_id":row["sample_id"],"pseudo_text":text,"label_source":"teacher_pseudo",
          "teacher_ids":[a.model_id],"teacher_families":["whisper"],"model_revision":a.model_revision,"model_license":a.model_license,
          "teacher_confidence":round(confidence,5),"audio_sha256":row.get("audio_sha256"),"confidence_details":{"average_log_probability":round(avg,5),
          "max_no_speech_probability":round(nospeech,5),"max_compression_ratio":round(compression,5),
          "devanagari_letter_ratio":round(ratio,5)},"human_reference_overwritten":False})
        if i%100==0: print(json.dumps({"processed":i,"total":len(rows),"accepted":len(accepted)}),flush=True)
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in accepted),encoding="utf-8")
    confidence_values=sorted(x["teacher_confidence"] for x in accepted)
    script_values=sorted(x["confidence_details"]["devanagari_letter_ratio"] for x in accepted)
    def distribution(values):
        if not values:
            return {"count":0,"min":None,"p10":None,"median":None,"p90":None,"max":None,"mean":None}
        last=len(values)-1
        return {
            "count":len(values),
            "min":round(values[0],5),
            "p10":round(values[int(last*0.10)],5),
            "median":round(values[int(last*0.50)],5),
            "p90":round(values[int(last*0.90)],5),
            "max":round(values[-1],5),
            "mean":round(sum(values)/len(values),5),
        }
    confidence_summary=distribution(confidence_values)
    script_ratio_summary=distribution(script_values)
    report={"model_id":a.model_id,"model_revision":a.model_revision,"model_license":a.model_license,"model_file_sha256":weights,
      "input_manifest":a.manifest,"output_manifest":str(out),"input_samples":len(rows),"accepted_pseudo_labels":len(accepted),
      "acceptance_rate":len(accepted)/max(1,len(rows)),"rejected_by_reason":rejected,"teacher_confidence_distribution":confidence_summary,"devanagari_letter_ratio_distribution":script_ratio_summary,"audio_seconds":round(total_sec,3),
      "inference_seconds":round(time.perf_counter()-started,3),"thresholds":{"min_avg_logprob":a.min_avg_logprob,
      "max_no_speech_probability":a.max_no_speech_probability,"max_compression_ratio":a.max_compression_ratio,
      "min_devanagari_letter_ratio":0.45},"rights_reviewed_attestation":a.rights_reviewed,
      "distillation_permitted_attestation":a.distillation_permitted,
      "warning":"Pseudo-labels are fallible teacher predictions, not human truth; filters do not prove correctness."}
    out.with_suffix(".report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=="__main__": main()
