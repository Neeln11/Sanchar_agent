import numpy as np
import wave
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(BASE_DIR, "Viral_Clips", "Source", "bgm"), exist_ok=True)
SR = 44100

def save_wav(path, audio):
    # Apply smooth 0.6s fade-in and 1.2s fade-out to avoid abrupt starts/endings
    fade_in = min(len(audio) // 4, int(SR * 0.6))
    fade_out = min(len(audio) // 4, int(SR * 1.2))
    if fade_in > 0:
        audio[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    if fade_out > 0:
        audio[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)
    audio = np.clip(audio, -0.98, 0.98)
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print("Saved:", path)

def make_editorial_business_bgm(duration=50.0):
    # Clean, modern minimalist marimba/pluck + warm bass pulse (105 BPM)
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    bar_len = 60.0 / 105.0 * 4.0  # ~2.285s per bar
    chords = [
        [261.63, 329.63, 392.00], # Cmaj
        [220.00, 261.63, 329.63], # Am
        [174.61, 220.00, 261.63], # Fmaj
        [196.00, 246.94, 293.66], # Gmaj
    ]
    roots = [65.41, 55.0, 43.65, 49.0]
    mix = np.zeros_like(t)
    step = bar_len / 8.0
    for i in range(int(duration / step)):
        c_idx = (i // 8) % 4
        note_idx = i % 3
        t0 = i * step
        mask = (t >= t0) & (t < t0 + step * 1.4)
        tm = t[mask] - t0
        f = chords[c_idx][note_idx]
        pluck = 0.22 * np.sin(2 * np.pi * f * tm) * np.exp(-9.0 * tm)
        mix[mask] += pluck
        if i % 2 == 0:
            bf = roots[c_idx]
            bass = 0.28 * np.sin(2 * np.pi * bf * tm) * np.exp(-5.0 * tm)
            mix[mask] += bass
    save_wav(os.path.join(BASE_DIR, "Viral_Clips", "Source", "bgm", "editorial.wav"), mix * 0.65)

def make_psychology_ambient_bgm(duration=50.0):
    # Moody, thought-provoking ambient chord pad + soft clockwork tick
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    drone = (
        0.24 * np.sin(2 * np.pi * 110.0 * t)
        + 0.16 * np.sin(2 * np.pi * 164.81 * t)
        + 0.12 * np.sin(2 * np.pi * 261.63 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.2 * t))
    )
    # Soft 60 BPM clockwork tick
    tick_phase = t % 1.0
    tick = 0.14 * np.sin(2 * np.pi * 1200.0 * tick_phase) * np.exp(-65.0 * tick_phase)
    save_wav(os.path.join(BASE_DIR, "Viral_Clips", "Source", "bgm", "psychology.wav"), (drone + tick) * 0.5)

def make_science_pulse_bgm(duration=50.0):
    # Driving 120 BPM futuristic tech bass + crisp harmonic pulse
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    beat = (t * 2.0) % 1.0
    sub = 0.35 * np.sin(2 * np.pi * 55.0 * t) * np.exp(-4.0 * beat)
    arp_phase = (t * 4.0) % 1.0
    arp = 0.14 * np.sin(2 * np.pi * 220.0 * t) * np.exp(-8.0 * arp_phase)
    kick = 0.28 * np.sin(2 * np.pi * (48.0 + 70.0 * np.exp(-26.0 * beat)) * beat) * np.exp(-15.0 * beat)
    save_wav(os.path.join(BASE_DIR, "Viral_Clips", "Source", "bgm", "science.wav"), (sub + arp + kick) * 0.55)

if __name__ == "__main__":
    make_editorial_business_bgm()
    make_psychology_ambient_bgm()
    make_science_pulse_bgm()
