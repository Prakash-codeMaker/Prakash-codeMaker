from __future__ import annotations
import argparse,csv,json,time
from pathlib import Path
from faster_whisper import WhisperModel

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--manifest",required=True); ap.add_argument("--model-path",required=True); ap.add_argument("--output",required=True)
    ap.add_argument("--model-id",required=True); ap.add_argument("--model-revision",required=True); ap.add_argument("--model-license",required=True)
    ap.add_argument("--language",default="hi"); ap.add_argument("--threads",type=int,default=2)
    a=ap.parse_args()
    rows=[json.loads(x) for x in Path(a.manifest).read_text(encoding="utf-8").splitlines() if x.strip()]
    model=WhisperModel(a.model_path,device="cpu",compute_type="int8",cpu_threads=a.threads,num_workers=1)
    size=sum(p.stat().st_size for p in Path(a.model_path).rglob("*") if p.is_file())/(1024*1024)
    fields=["sample_id","prediction","model_id","model_revision","model_license","latency_ms","real_time_factor","model_size_mb","rss_mb_observed_max"]
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    with Path(a.output).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        audio_total=elapsed_total=0.0
        for i,row in enumerate(rows,1):
            start=time.perf_counter()
            segs,_=model.transcribe(row["audio_path"],language=a.language,task="transcribe",beam_size=1,condition_on_previous_text=False)
            text=" ".join(s.text.strip() for s in segs).strip()
            elapsed=time.perf_counter()-start
            duration=float(row.get("duration_seconds") or 0)
            audio_total+=duration; elapsed_total+=elapsed
            w.writerow({"sample_id":row["sample_id"],"prediction":text,"model_id":a.model_id,
              "model_revision":a.model_revision,"model_license":a.model_license,"latency_ms":round(elapsed*1000,3),
              "real_time_factor":round(elapsed/max(duration,1e-9),6),"model_size_mb":round(size,3),"rss_mb_observed_max":""})
            if i%100==0: print(json.dumps({"transcribed":i,"total":len(rows)}),flush=True)
    print(json.dumps({"predictions":len(rows),"audio_seconds":audio_total,"inference_seconds":elapsed_total,"model_size_mb":round(size,3)}))
if __name__=="__main__": main()
