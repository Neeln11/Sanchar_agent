"""
Commercially permitted zero-cost Hindi TTS (ai4bharat/IndicF5) and ASR (ai4bharat/indic-conformer-600m-multilingual).

All model revisions are pinned to full 40-character Hugging Face commit SHAs.
Never falls back silently to commercially uncleared TTS (e.g. edge-tts).
"""

import gc
import os
import sys
import types
import wave
import numpy as np
import soundfile as sf

INDICF5_REPO = "ai4bharat/IndicF5"
INDICF5_REVISION = "fb652a96e508091045890dae5bb99fe511facbcf"

INDIC_CONFORMER_REPO = "ai4bharat/indic-conformer-600m-multilingual"
INDIC_CONFORMER_REVISION = "2a77d305038dfc502fd9464e7d028b90381976cb"

_TTS_STATE = None
_ASR_MODEL = None
_REF_CACHE = {}


class CommercialVoiceLicenseError(RuntimeError):
    """Raised when a reference voice lacks commercial clearance for production TTS."""


def _ensure_hf_token():
    """Securely load HF_TOKEN from .env if not already in environment, without logging it."""
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"]
    try:
        from dotenv import load_dotenv
        env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
        if os.path.exists(env_path):
            load_dotenv(env_path, override=False)
    except Exception:
        pass
    return os.environ.get("HF_TOKEN")


def is_reference_voice_commercially_cleared(ref_wav_path):
    """
    Verify commercial provenance of a reference voice WAV.
    Rejects edge-tts / benchmark_audio derived clips for production voice cloning.
    """
    if not ref_wav_path:
        return False, "Missing reference voice path"
    norm = os.path.abspath(ref_wav_path).replace("\\", "/").lower()
    if "/benchmark_audio/" in norm or "edge_tts" in norm or "swaraneural" in norm or "madhurneural" in norm:
        return False, "Reference voice derived from edge-tts/benchmark_audio lacks commercial voice-cloning rights"
    if "models--ai4bharat--indicf5" in norm and "/prompts/" in norm:
        return True, "AI4Bharat IndicF5 official prompt (CC-BY-4.0 Rasa / MIT IndicF5)"
    if os.environ.get("TFE_REFERENCE_VOICE_WAV") and os.path.abspath(os.environ["TFE_REFERENCE_VOICE_WAV"]) == os.path.abspath(ref_wav_path):
        if os.environ.get("TFE_REFERENCE_VOICE_LICENSED", "").strip() == "1":
            return True, "User-authorized original Hindi reference recording"
        return False, "TFE_REFERENCE_VOICE_WAV set without TFE_REFERENCE_VOICE_LICENSED=1 confirmation"
    return False, "Unverified reference voice provenance"


def resolve_reference_voice(require_commercial=True):
    """Resolve reference WAV and transcript, enforcing commercial voice safety when required."""
    env_wav = os.environ.get("TFE_REFERENCE_VOICE_WAV", "").strip()
    env_txt = os.environ.get("TFE_REFERENCE_VOICE_TEXT", "").strip()
    if env_wav and os.path.exists(env_wav) and env_txt:
        ok, reason = is_reference_voice_commercially_cleared(env_wav)
        if require_commercial and not ok:
            raise CommercialVoiceLicenseError(reason)
        return env_wav, env_txt, reason

    if require_commercial:
        raise CommercialVoiceLicenseError(
            "No commercially cleared original Hindi reference voice configured. "
            "Set TFE_REFERENCE_VOICE_WAV, TFE_REFERENCE_VOICE_TEXT, and TFE_REFERENCE_VOICE_LICENSED=1 "
            "with a 3-5 second original consented Hindi voice recording."
        )

    # Non-production / dev benchmark fallback only when require_commercial=False
    base_dir = os.path.dirname(os.path.abspath(__file__))
    for cand in (
        os.path.join(base_dir, "reports", "v2.3.4_final_acceptance", "benchmark_audio", "pos_01_single_digit_clean_voice.wav"),
        os.path.join(base_dir, "Viral_Clips", "Benchmark_Audio", "pos_01_single_digit_clean_voice.wav"),
        os.path.join(base_dir, "benchmark_audio", "pos_01_single_digit_clean_voice.wav"),
    ):
        if os.path.exists(cand):
            return cand, "भारत ने पांच नए समझौते किए", "DEV_BENCHMARK_ONLY_NON_COMMERCIAL"
    raise FileNotFoundError("No reference voice WAV available")


def unload_indicf5_tts():
    """Release IndicF5 weights from RAM before loading ASR."""
    global _TTS_STATE
    if _TTS_STATE is not None:
        _TTS_STATE = None
        _REF_CACHE.clear()
        gc.collect()


def unload_indic_conformer_asr():
    """Release IndicConformer ONNX session from RAM."""
    global _ASR_MODEL
    if _ASR_MODEL is not None:
        _ASR_MODEL = None
        gc.collect()


def _load_indicf5_snapshot():
    from huggingface_hub import snapshot_download
    tok = _ensure_hf_token()
    try:
        return snapshot_download(INDICF5_REPO, revision=INDICF5_REVISION, local_files_only=True)
    except Exception:
        return snapshot_download(INDICF5_REPO, revision=INDICF5_REVISION, token=tok)


def get_indicf5_tts(cpu_threads=None):
    """Load ai4bharat/IndicF5 once per batch with torchaudio soundfile shim and clean state_dict."""
    global _TTS_STATE
    if _TTS_STATE is not None:
        return _TTS_STATE

    unload_indic_conformer_asr()

    import torch
    import torchaudio
    import transformers  # Must import before stubbing optional training-only deps

    if cpu_threads is None:
        cpu_threads = min(8, os.cpu_count() or 4)
    torch.set_num_threads(int(cpu_threads))

    if not getattr(torchaudio.load, "_tfe_sf_shimmed", False):
        def _sf_load(p, *a, **kw):
            data, sr = sf.read(p, dtype="float32")
            t = torch.from_numpy(data)
            return (t.unsqueeze(0) if t.ndim == 1 else t.T), sr
        _sf_load._tfe_sf_shimmed = True
        torchaudio.load = _sf_load

    for mod in ("wandb", "accelerate", "bitsandbytes", "datasets"):
        if mod not in sys.modules:
            m_stub = types.ModuleType(mod)
            if mod == "accelerate":
                m_stub.Accelerator = object
                utils_sub = types.ModuleType("accelerate.utils")
                utils_sub.DistributedDataParallelKwargs = object
                sys.modules["accelerate.utils"] = utils_sub
            elif mod == "datasets":
                m_stub.Dataset = object
                m_stub.load_from_disk = lambda *a, **kw: None
            sys.modules[mod] = m_stub

    local_dir = _load_indicf5_snapshot()
    if local_dir not in sys.path:
        sys.path.insert(0, local_dir)

    from f5_tts.infer.utils_infer import (
        infer_process,
        load_vocoder,
        preprocess_ref_audio_text,
        n_fft,
        hop_length,
        win_length,
        n_mel_channels,
        target_sample_rate,
        ode_method,
    )
    from f5_tts.model import CFM, DiT
    from f5_tts.model.utils import get_tokenizer
    from safetensors.torch import load_file

    vocoder = load_vocoder(vocoder_name="vocos", is_local=False, device="cpu")
    vocab_file = os.path.join(local_dir, "checkpoints", "vocab.txt")
    vocab_char_map, vocab_size = get_tokenizer(vocab_file, "custom")
    ema_model = CFM(
        transformer=DiT(
            dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512,
            conv_layers=4, text_num_embeds=vocab_size, mel_dim=n_mel_channels,
        ),
        mel_spec_kwargs=dict(
            n_fft=n_fft, hop_length=hop_length, win_length=win_length,
            n_mel_channels=n_mel_channels, target_sample_rate=target_sample_rate,
            mel_spec_type="vocos",
        ),
        odeint_kwargs=dict(method=ode_method),
        vocab_char_map=vocab_char_map,
    ).to("cpu")

    raw_sd = load_file(os.path.join(local_dir, "model.safetensors"), device="cpu")
    clean_sd = {
        k.replace("ema_model._orig_mod.", ""): v
        for k, v in raw_sd.items()
        if k.startswith("ema_model._orig_mod.")
    }
    ema_model.load_state_dict(clean_sd, strict=False)
    ema_model.eval()

    _TTS_STATE = {
        "local_dir": local_dir,
        "ema_model": ema_model,
        "vocoder": vocoder,
        "infer_process": infer_process,
        "preprocess_ref_audio_text": preprocess_ref_audio_text,
    }
    return _TTS_STATE


def synthesize_hindi_wav(
    text,
    out_wav_path,
    nfe_step=12,
    speed=1.0,
    ref_wav_path=None,
    ref_text=None,
    require_commercial=True,
    target_sr=24000,
    seed=None,
):
    """Synthesize Hindi speech to WAV using IndicF5 with cached reference preprocessing."""
    import torch

    if seed is not None:
        torch.manual_seed(int(seed))

    if not ref_wav_path or not ref_text:
        ref_wav_path, ref_text, _ = resolve_reference_voice(require_commercial=require_commercial)
    elif require_commercial:
        ok, reason = is_reference_voice_commercially_cleared(ref_wav_path)
        if not ok:
            raise CommercialVoiceLicenseError(reason)

    state = get_indicf5_tts()
    cache_key = (os.path.abspath(ref_wav_path), ref_text)
    if cache_key not in _REF_CACHE:
        _REF_CACHE[cache_key] = state["preprocess_ref_audio_text"](ref_wav_path, ref_text)
    ref_audio, proc_ref_text = _REF_CACHE[cache_key]

    with torch.inference_mode():
        audio, sr, _ = state["infer_process"](
            ref_audio,
            proc_ref_text,
            text,
            state["ema_model"],
            state["vocoder"],
            mel_spec_type="vocos",
            nfe_step=int(nfe_step),
            speed=float(speed),
            device="cpu",
        )

    arr = np.array(audio, dtype=np.float32)
    if sr != target_sr:
        import torchaudio
        t = torchaudio.functional.resample(torch.from_numpy(arr).unsqueeze(0), sr, target_sr)
        arr = t.squeeze(0).numpy()
        sr = target_sr

    os.makedirs(os.path.dirname(os.path.abspath(out_wav_path)), exist_ok=True)
    sf.write(out_wav_path, arr, samplerate=sr, subtype="PCM_16")
    return out_wav_path, round(len(arr) / float(sr), 3)


def get_indic_conformer_asr():
    """Load ai4bharat/indic-conformer-600m-multilingual ONNX CPU once per batch."""
    global _ASR_MODEL
    if _ASR_MODEL is not None:
        return _ASR_MODEL

    unload_indicf5_tts()
    from transformers import AutoModel

    tok = _ensure_hf_token()
    try:
        _ASR_MODEL = AutoModel.from_pretrained(
            INDIC_CONFORMER_REPO,
            revision=INDIC_CONFORMER_REVISION,
            trust_remote_code=True,
            local_files_only=True,
        )
    except Exception:
        _ASR_MODEL = AutoModel.from_pretrained(
            INDIC_CONFORMER_REPO,
            revision=INDIC_CONFORMER_REVISION,
            trust_remote_code=True,
            token=tok,
        )
    return _ASR_MODEL


def transcribe_hindi_wav(wav_path, start_sec=None, end_sec=None, decoder="rnnt"):
    """Transcribe a WAV file (or slice) using IndicConformer RNNT ONNX CPU."""
    import torch
    import torchaudio

    model = get_indic_conformer_asr()
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        nch = wf.getnchannels()
        if start_sec is not None and end_sec is not None and end_sec > start_sec:
            s_frame = max(0, int(start_sec * sr))
            e_frame = min(nframes, int(end_sec * sr))
            wf.setpos(s_frame)
            pcm = wf.readframes(max(1, e_frame - s_frame))
        else:
            pcm = wf.readframes(nframes)

    arr = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        arr = arr.reshape(-1, nch).mean(axis=1)
    if len(arr) < 800:
        return ""
    t = torch.from_numpy(arr).unsqueeze(0)
    if sr != 16000:
        t = torchaudio.functional.resample(t, sr, 16000)
    return (model(t, "hi", decoder) or "").strip()
