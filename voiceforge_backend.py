import os, uuid, json, threading, time, mimetypes, shutil
from pathlib import Path
from typing import Optional

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

_BASE    = Path(__file__).resolve().parent
_DATA    = Path.home() / ".voiceforge"
OUT_DIR  = _BASE / "outputs"
UPL_DIR  = _BASE / "uploads"
VOI_DIR  = _BASE / "voices"
PRE_FILE = _DATA / "presets.json"
CFG_FILE = _DATA / "model_config.json"
LOG_FILE = _DATA / "backend.log"

for d in [OUT_DIR, UPL_DIR, VOI_DIR, _DATA]:
    d.mkdir(parents=True, exist_ok=True)

def _log(msg):
    try:
        ts = time.strftime("%H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {msg}\n")
    except: pass

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="VoiceForge", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def load_cfg():
    defaults = {"device": "cuda", "dtype": "bfloat16"}
    try:
        if CFG_FILE.exists():
            return {**defaults, **json.loads(CFG_FILE.read_text())}
    except: pass
    return defaults

def save_cfg(s):
    try:
        _DATA.mkdir(exist_ok=True)
        CFG_FILE.write_text(json.dumps(s, indent=2))
    except: pass

def resolve_device(s):
    try:
        import torch
        has = torch.cuda.is_available()
    except:
        has = False
    d = s.get("device", "cuda")
    if d == "cuda": return "cuda:0" if has else "cpu"
    if d == "cpu":  return "cpu"
    return "cuda:0" if has else "cpu"

def resolve_dtype(device, s):
    import torch
    dt = s.get("dtype", "bfloat16")
    m = {"float16": torch.float16, "float32": torch.float32, "bfloat16": torch.bfloat16}
    if dt in m: return m[dt]
    return torch.bfloat16 if "cuda" in device else torch.float32

_model = None; _mdev = None; _mdtype = None; _merr = None
_lock  = threading.Lock()

def get_model():
    global _model, _mdev, _mdtype, _merr
    s   = load_cfg()
    dev = resolve_device(s)
    import torch
    dtype = resolve_dtype(dev, s)
    with _lock:
        if _model and (_mdev != dev or _mdtype != dtype):
            _model = None; _merr = None
        if _merr:  raise RuntimeError(_merr)
        if _model: return _model
        try:
            import torch
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            from omnivoice import OmniVoice
            import torch
            # Thu 8-bit quantization truoc (can bitsandbytes)
            # Giam VRAM tu ~16GB xuong ~8GB
            loaded = False
            if "cuda" in dev:
                try:
                    import bitsandbytes
                    _log("Loading model 8-bit quantization (giam VRAM)")
                    _model = OmniVoice.from_pretrained(
                        "k2-fsa/OmniVoice",
                        load_in_8bit=True,
                        device_map="auto"
                    )
                    loaded = True
                    _log("Model loaded with 8-bit OK")
                except Exception as e8:
                    _log(f"8-bit failed ({e8}), thu binh thuong...")
            if not loaded:
                _log(f"Loading model on {dev} dtype={dtype}")
                _model = OmniVoice.from_pretrained(
                    "k2-fsa/OmniVoice",
                    device_map=dev,
                    dtype=dtype
                )
            _mdev   = dev; _mdtype = dtype
            _log(f"Model ready on {dev}")
            return _model
        except Exception as e:
            _merr = str(e); _log(f"Load FAILED: {e}"); raise

def clear_gpu_cache():
    try:
        import torch, gc
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except: pass

def apply_effects(audio, volume=1.0, pitch=1.0):
    """Ap dung volume va pitch shift vao audio tensor"""
    import torch
    result = audio
    # Volume: nhan he so
    if abs(volume - 1.0) > 0.01:
        result = [a * float(volume) for a in result]
    # Pitch: resample de thay doi cao do
    if abs(pitch - 1.0) > 0.01:
        import torchaudio
        orig_sr = 24000
        new_sr  = int(orig_sr / float(pitch))
        resampled = []
        for a in result:
            r = torchaudio.functional.resample(a, orig_sr, new_sr)
            # Resample lai ve 24000 de giu sample rate
            r = torchaudio.functional.resample(r, new_sr, orig_sr)
            resampled.append(r)
        result = resampled
    return result

def save_audio(audio, out_dir=None, filename=None, volume=1.0, pitch=1.0):
    import torchaudio
    # Ap dung hieu ung truoc khi luu
    if volume != 1.0 or pitch != 1.0:
        audio = apply_effects(audio, volume, pitch)
    fn  = (filename.strip() if filename and filename.strip() else uuid.uuid4().hex[:10]) + ".wav"
    fp  = OUT_DIR / fn
    torchaudio.save(str(fp), audio[0], 24000)
    local = str(fp)
    if out_dir and out_dir.strip():
        d = Path(out_dir.strip())
        d.mkdir(parents=True, exist_ok=True)
        dest = d / fn
        shutil.copy2(str(fp), str(dest))
        local = str(dest)
    return {"url": "/outputs/" + fn, "local_path": local}

# ── Health ────────────────────────────────────────────────────────
@app.get("/api/health")
async def health():
    s = load_cfg()
    try:
        import torch
        has  = torch.cuda.is_available()
        gpu  = torch.cuda.get_device_name(0) if has else None
        vram = None
        if has:
            u = torch.cuda.memory_allocated(0) / 1024**3
            t = torch.cuda.get_device_properties(0).total_memory / 1024**3
            vram = f"{u:.1f}/{t:.0f}GB"
    except:
        has = False; gpu = None; vram = None
    return {"status": "ok", "cuda": has, "device": resolve_device(s),
            "gpu_name": gpu, "vram": vram, "model_loaded": _model is not None,
            "model_device": str(_mdev) if _mdev else None, "model_error": _merr}

# ── Settings ──────────────────────────────────────────────────────
@app.get("/api/settings")
async def get_settings(): return load_cfg()

@app.post("/api/settings")
async def set_settings(body: dict):
    global _model, _merr
    d  = body.get("device", "cuda"); dt = body.get("dtype", "bfloat16")
    if d not in {"auto","cuda","cpu"} or dt not in {"auto","float16","float32","bfloat16"}:
        raise HTTPException(400, "Invalid")
    save_cfg({"device": d, "dtype": dt})
    _model = None; _merr = None
    return {"ok": True}

# ── TTS ───────────────────────────────────────────────────────────
@app.post("/api/tts/auto")
async def tts_auto(text: str=Form(...), num_step: int=Form(16),
                   speed: float=Form(1.0), output_path: str=Form(""), filename: str=Form("")):
    if not text.strip(): raise HTTPException(400, "Empty text")
    t0 = time.time()
    _log(f"TTS auto: {len(text)} chars, steps={num_step}")
    try:
        r = save_audio(get_model().generate(text=text, num_step=num_step, speed=speed),
                       output_path or None, filename or None)
        _log(f"Done in {time.time()-t0:.1f}s on {_mdev}")
        return JSONResponse({"success": True, "audio_url": r["url"],
                             "local_path": r["local_path"], "elapsed": round(time.time()-t0,1)})
    except Exception as e:
        _log(f"Error: {e}"); raise HTTPException(500, str(e))

@app.post("/api/tts/design")
async def tts_design(text: str=Form(...), instruct: str=Form(...),
                     num_step: int=Form(16), speed: float=Form(1.0),
                     output_path: str=Form(""), filename: str=Form("")):
    if not text.strip(): raise HTTPException(400, "Empty text")
    t0 = time.time()
    clear_gpu_cache()
    try:
        import torch
        with torch.no_grad():
            audio = get_model().generate(text=text, instruct=instruct,
                       num_step=num_step, speed=speed)
        r = save_audio(audio, output_path or None, filename or None)
        return JSONResponse({"success": True, "audio_url": r["url"],
                             "local_path": r["local_path"], "elapsed": round(time.time()-t0,1)})
    except Exception as e:
        _log(f"Design error: {e}"); raise HTTPException(500, str(e))

@app.post("/api/tts/clone_by_id")
async def tts_clone_by_id(voice_id: str=Form(...), text: str=Form(...),
                           num_step: int=Form(16), speed: float=Form(1.0),
                           output_path: str=Form(""), filename: str=Form("")):
    if not text.strip(): raise HTTPException(400, "Empty text")
    files = [f for f in VOI_DIR.glob(voice_id + ".*") if f.suffix != ".json"]
    if not files: raise HTTPException(404, "Voice not found")
    t0 = time.time()
    clear_gpu_cache()
    try:
        meta_file = VOI_DIR / (voice_id + ".json")
        stored_ref = "."
        if meta_file.exists():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                rt = meta.get("ref_text","").strip()
                stored_ref = rt if rt else "."
            except: pass
        kw = dict(text=text, ref_audio=str(files[0]),
                  num_step=num_step, speed=speed)
        # Chi truyen ref_text neu nguoi dung da nhap transcript thuc su
        if stored_ref and stored_ref.strip() and stored_ref.strip() != ".":
            kw["ref_text"] = stored_ref.strip()
        import torch
        model = get_model()
        with torch.no_grad():
            audio = model.generate(**kw)
        r = save_audio(audio, output_path or None, filename or None)
        _log(f"Clone done in {time.time()-t0:.1f}s")
        return JSONResponse({"success": True, "audio_url": r["url"],
                             "local_path": r["local_path"], "elapsed": round(time.time()-t0,1)})
    except Exception as e:
        _log(f"Clone error: {e}")
        raise HTTPException(500, str(e))

# ── Voices ────────────────────────────────────────────────────────
@app.get("/api/voices")
async def list_voices():
    voices = []
    for f in sorted(VOI_DIR.iterdir()):
        if f.suffix == ".json":
            try: voices.append(json.loads(f.read_text(encoding="utf-8")))
            except: pass
    return {"voices": voices}

@app.post("/api/voices/save")
async def save_voice(name: str=Form(...), mode: str=Form("clone"),
                     ref_text: str=Form(""), instruct: str=Form(""),
                     speed: float=Form(1.0), volume: float=Form(1.0),
                     pitch: float=Form(1.0), note: str=Form(""),
                     ref_audio: Optional[UploadFile]=File(None)):
    vid = str(int(time.time() * 1000))
    audio_file = ""
    if ref_audio and ref_audio.filename:
        ap = VOI_DIR / (vid + Path(ref_audio.filename).suffix)
        ap.write_bytes(await ref_audio.read())
        audio_file = ap.name
    info = {"id": vid, "name": name, "mode": mode, "audio_file": audio_file,
            "ref_text": ref_text, "instruct": instruct,
            "speed": speed, "volume": volume, "pitch": pitch,
            "note": note, "created": vid}
    (VOI_DIR / (vid + ".json")).write_text(json.dumps(info, ensure_ascii=False))
    return {"ok": True, "voice": info}

@app.delete("/api/voices/{vid}")
async def delete_voice(vid: str):
    for f in VOI_DIR.glob(vid + "*"): f.unlink(missing_ok=True)
    return {"ok": True}

# ── Presets ───────────────────────────────────────────────────────
def _load_presets():
    try:
        if PRE_FILE.exists(): return json.loads(PRE_FILE.read_text(encoding="utf-8"))
    except: pass
    return []

def _save_presets(data):
    _DATA.mkdir(exist_ok=True)
    PRE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

@app.get("/api/presets")
async def get_presets(): return {"presets": _load_presets()}

@app.post("/api/presets/save")
async def save_preset(body: dict):
    presets = _load_presets()
    pid = str(int(time.time() * 1000))
    p   = {"id": pid, "name": body.get("name","Preset"),
           "voice_type": body.get("voice_type","omni"),
           "instruct":   body.get("instruct",""),
           "voice_id":   body.get("voice_id",""),
           "language":   body.get("language","auto"),
           "language_label": body.get("language_label","Tu dong"),
           "speed":  body.get("speed",1.0),
           "volume": body.get("volume",1.0),
           "pitch":  body.get("pitch",1.0),
           "created": pid}
    presets.append(p)
    _save_presets(presets)
    return {"ok": True, "preset": p}

@app.delete("/api/presets/{pid}")
async def del_preset(pid: str):
    _save_presets([p for p in _load_presets() if p.get("id") != pid])
    return {"ok": True}

# ── Static ────────────────────────────────────────────────────────


@app.get("/")
async def index(): return FileResponse(str(_BASE / "index.html"))

@app.get("/{path:path}")
async def static(path: str):
    fp = _BASE / path
    if fp.exists() and fp.is_file():
        mt, _ = mimetypes.guess_type(str(fp))
        return FileResponse(str(fp), media_type=mt or "application/octet-stream")
    return FileResponse(str(_BASE / "index.html"))

app.mount("/outputs", StaticFiles(directory=str(OUT_DIR)), name="outputs")
