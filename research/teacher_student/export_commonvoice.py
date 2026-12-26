from __future__ import annotations
import argparse, csv, hashlib, json, subprocess
from pathlib import Path
import soundfile as sf
from huggingface_hub import HfApi, snapshot_download

def digest(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024), b""): h.update(chunk)
    return h.hexdigest()

def convert(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-i",str(src),"-ac","1","-ar","16000","-c:a","flac",str(dst)],check=True,stderr=subprocess.PIPE)
    info=sf.info(str(dst))
    if info.channels!=1 or info.samplerate!=16000 or info.frames<=0: raise RuntimeError(f"bad audio: {src}")
    return float(info.duration)

def metadata(path: Path):
    with path.open("r",encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f,delimiter="\t"))

def export_human(root: Path,out: Path,split: str,revision: str,forbidden: set[str],limit: int):
    splitroot=root/split; clips=splitroot/"clips"
    table=splitroot/("metadata.tsv" if split=="train" else "metadata.csv")
    rows=[]; hashes=set(); seen=set()
    adir=out/"audio"/f"cv_{split}_human"
    for row in metadata(table):
        name=(row.get("file_name") or row.get("path") or "").strip()
        text=(row.get("text") or row.get("sentence") or "").strip()
        if not name or not text or name in seen: continue
        seen.add(name); src=clips/Path(name).name
        if not src.is_file(): continue
        h=digest(src)
        if h in forbidden or h in hashes: continue
        dst=adir/f"{h[:20]}.flac"
        try: duration=convert(src,dst)
        except Exception as exc:
            print(json.dumps({"skip":name,"reason":type(exc).__name__}),flush=True); continue
        if not 0.3<=duration<=25: dst.unlink(missing_ok=True); continue
        rows.append({"sample_id":f"cv_{split}_{h[:20]}","audio_path":str(dst.resolve()),"text":text,
          "label_source":"human","speaker_id":f"common_voice_official_split:{split}",
          "speaker_id_source":"split_sentinel_no_row_level_speaker_ids","language":"hi","duration_seconds":round(duration,4),
          "sample_rate":16000,"source_dataset":"dhruvkys/hi-asr-1k","source_dataset_license":"CC0-1.0",
          "source_dataset_credit":"Mozilla Common Voice contributors; subset packaging by dhruvkys",
          "data_kind":"real_dataset","source_split":split,"source_revision":revision,"audio_sha256":h})
        hashes.add(h)
        if limit and len(rows)>=limit: break
    manifest=out/f"common_voice_{split}_human.jsonl"
    manifest.parent.mkdir(parents=True,exist_ok=True)
    manifest.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
    return manifest,hashes,len(rows)

def export_unlabelled(root: Path,out: Path,revision: str,forbidden: set[str],limit: int):
    srcdir=root/"train"/"audio"; adir=out/"audio"/"cv_train_unlabelled"
    rows=[]; hashes=set()
    for src in sorted(srcdir.glob("*.mp3")):
        h=digest(src)
        if h in forbidden or h in hashes: continue
        dst=adir/f"{h[:20]}.flac"
        try: duration=convert(src,dst)
        except Exception as exc:
            print(json.dumps({"skip":src.name,"reason":type(exc).__name__}),flush=True); continue
        if not 0.3<=duration<=25: dst.unlink(missing_ok=True); continue
        rows.append({"sample_id":f"cv_train_unlabelled_{h[:20]}","audio_path":str(dst.resolve()),"text":"",
          "label_source":"unlabelled","speaker_id":"common_voice_official_split:train_audio_only",
          "speaker_id_source":"no_row_level_speaker_ids_available","language":"hi","duration_seconds":round(duration,4),
          "sample_rate":16000,"source_dataset":"dhruvkys/hi-asr-1k","source_dataset_license":"CC0-1.0",
          "source_dataset_credit":"Mozilla Common Voice contributors; subset packaging by dhruvkys",
          "data_kind":"real_dataset","source_split":"train_audio_only_no_transcript","source_revision":revision,"audio_sha256":h})
        hashes.add(h)
        if limit and len(rows)>=limit: break
    manifest=out/"common_voice_train_unlabelled.jsonl"
    manifest.parent.mkdir(parents=True,exist_ok=True)
    manifest.write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
    return manifest,hashes,len(rows)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output-dir",required=True); ap.add_argument("--dataset-dir",default="")
    ap.add_argument("--max-train-human",type=int,default=1000); ap.add_argument("--max-train-unlabelled",type=int,default=800); ap.add_argument("--max-test",type=int,default=1000)
    a=ap.parse_args(); out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    if a.dataset_dir: root=Path(a.dataset_dir); revision="local-supplied-dataset-dir"
    else:
        info=HfApi().dataset_info("dhruvkys/hi-asr-1k",revision="main"); revision=info.sha or "main"
        root=Path(snapshot_download(repo_id="dhruvkys/hi-asr-1k",repo_type="dataset",revision=revision,
          allow_patterns=["README.md","train/clips/*.mp3","train/audio/*.mp3","train/metadata.tsv","test/clips/*.mp3","test/metadata.csv","test/metadata.tsv"]))
    train, hashes, ntrain=export_human(root,out,"train",revision,set(),a.max_train_human)
    unl, uh, nunl=export_unlabelled(root,out,revision,hashes,a.max_train_unlabelled)
    test, th, ntest=export_human(root,out,"test",revision,hashes|uh,a.max_test)
    if not ntrain or not nunl or not ntest: raise RuntimeError(f"empty exported split: {ntrain=} {nunl=} {ntest=}")
    provenance={"dataset":"dhruvkys/hi-asr-1k","source":"Mozilla Common Voice Hindi","revision":revision,"license":"CC0-1.0",
      "train_human_records":ntrain,"train_audio_only_records":nunl,"test_records":ntest,
      "split_policy":"train/clips human transcripts; train/audio has no transcript and is teacher-pseudo-labelled; test/clips reserved for final evaluation",
      "speaker_ids":"split-level sentinels only; no speaker-cluster inference","audio_policy":"raw MP3 remains ephemeral; artifacts exclude converted audio",
      "dedupe":"original MP3 SHA-256 compared across train, unlabelled pool and held-out test"}
    (out/"common_voice_provenance.json").write_text(json.dumps(provenance,indent=2),encoding="utf-8")
    print(json.dumps({"train_manifest":str(train),"train_human":ntrain,"unlabelled_manifest":str(unl),"unlabelled":nunl,"test_manifest":str(test),"test":ntest,"revision":revision},indent=2))

if __name__=="__main__": main()
