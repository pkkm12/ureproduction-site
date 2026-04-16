"""
BeatmakerKiller — Sample Analyzer
Classifies WAV samples by musical role using audio feature extraction.
Returns category + confidence score.
"""
import numpy as np
from scipy import signal
import wave

SAMPLE_RATE = 44100

CATEGORIES = [
    'kick', 'snare', 'clap', 'hihat', 'openhat', 'perc',
    'bass808', 'melody', 'pad', 'arp', 'chords', 'fx',
]

# Feature thresholds derived from typical trap production samples
# Each category has a profile: (feature_name, weight, ideal_range_low, ideal_range_high)
PROFILES = {
    'kick': {
        'spectral_centroid': (0, 300),
        'duration': (0.05, 0.5),
        'transient_strength': (0.5, 1.0),
        'harmonic_ratio': (0.3, 0.9),
        'rms_energy': (0.1, 1.0),
        'is_percussive': True,
        'is_pitched': False,
    },
    'snare': {
        'spectral_centroid': (800, 5000),
        'duration': (0.05, 0.4),
        'transient_strength': (0.4, 1.0),
        'harmonic_ratio': (0.1, 0.5),
        'rms_energy': (0.05, 0.8),
        'is_percussive': True,
        'is_pitched': False,
    },
    'clap': {
        'spectral_centroid': (1000, 6000),
        'duration': (0.05, 0.3),
        'transient_strength': (0.3, 0.9),
        'harmonic_ratio': (0.05, 0.3),
        'rms_energy': (0.03, 0.6),
        'is_percussive': True,
        'is_pitched': False,
    },
    'hihat': {
        'spectral_centroid': (5000, 18000),
        'duration': (0.01, 0.12),
        'transient_strength': (0.3, 1.0),
        'harmonic_ratio': (0.0, 0.15),
        'rms_energy': (0.01, 0.5),
        'is_percussive': True,
        'is_pitched': False,
    },
    'openhat': {
        'spectral_centroid': (4000, 16000),
        'duration': (0.1, 0.8),
        'transient_strength': (0.2, 0.8),
        'harmonic_ratio': (0.0, 0.2),
        'rms_energy': (0.01, 0.4),
        'is_percussive': True,
        'is_pitched': False,
    },
    'perc': {
        'spectral_centroid': (500, 8000),
        'duration': (0.02, 0.3),
        'transient_strength': (0.3, 1.0),
        'harmonic_ratio': (0.05, 0.5),
        'rms_energy': (0.02, 0.5),
        'is_percussive': True,
        'is_pitched': False,
    },
    'bass808': {
        'spectral_centroid': (30, 400),
        'duration': (0.3, 5.0),
        'transient_strength': (0.1, 0.7),
        'harmonic_ratio': (0.5, 1.0),
        'rms_energy': (0.1, 1.0),
        'is_percussive': False,
        'is_pitched': True,
    },
    'melody': {
        'spectral_centroid': (300, 4000),
        'duration': (0.1, 10.0),
        'transient_strength': (0.05, 0.6),
        'harmonic_ratio': (0.4, 1.0),
        'rms_energy': (0.02, 0.7),
        'is_percussive': False,
        'is_pitched': True,
    },
    'pad': {
        'spectral_centroid': (200, 3000),
        'duration': (0.5, 30.0),
        'transient_strength': (0.0, 0.3),
        'harmonic_ratio': (0.3, 1.0),
        'rms_energy': (0.01, 0.4),
        'is_percussive': False,
        'is_pitched': True,
    },
    'arp': {
        'spectral_centroid': (500, 5000),
        'duration': (0.3, 10.0),
        'transient_strength': (0.1, 0.6),
        'harmonic_ratio': (0.3, 0.9),
        'rms_energy': (0.02, 0.5),
        'is_percussive': False,
        'is_pitched': True,
    },
    'chords': {
        'spectral_centroid': (200, 3000),
        'duration': (0.3, 15.0),
        'transient_strength': (0.05, 0.5),
        'harmonic_ratio': (0.4, 1.0),
        'rms_energy': (0.02, 0.5),
        'is_percussive': False,
        'is_pitched': True,
    },
    'fx': {
        'spectral_centroid': (500, 12000),
        'duration': (0.1, 5.0),
        'transient_strength': (0.0, 0.8),
        'harmonic_ratio': (0.0, 0.6),
        'rms_energy': (0.01, 0.5),
        'is_percussive': False,
        'is_pitched': False,
    },
}


def load_wav_data(filepath):
    """Load WAV file and return float32 array + sample rate."""
    with wave.open(filepath, 'r') as wf:
        frames = wf.readframes(wf.getnframes())
        sw = wf.getsampwidth()
        ch = wf.getnchannels()
        sr = wf.getframerate()

    if sw == 1:
        d = np.frombuffer(frames, np.uint8).astype(np.float32) / 128. - 1.
    elif sw == 2:
        d = np.frombuffer(frames, np.int16).astype(np.float32) / 32768.
    elif sw == 3:
        raw = np.frombuffer(frames, np.uint8)
        n = len(raw) // 3
        d = np.zeros(n, np.float32)
        for i in range(n):
            v = int(raw[i * 3]) | (int(raw[i * 3 + 1]) << 8) | (int(raw[i * 3 + 2]) << 16)
            if v >= 0x800000:
                v -= 0x1000000
            d[i] = v / 8388608.
    else:
        d = np.frombuffer(frames, np.int32).astype(np.float32) / 2147483648.

    if ch == 2:
        d = d.reshape(-1, 2).mean(axis=1)
    return d, sr


def extract_features(audio, sr=SAMPLE_RATE):
    """Extract audio features for classification."""
    n = len(audio)
    if n == 0:
        return {}

    duration = n / sr

    # RMS energy
    rms = float(np.sqrt(np.mean(audio ** 2)))

    # Spectral centroid
    fft = np.abs(np.fft.rfft(audio))
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    if np.sum(fft) > 0:
        spectral_centroid = float(np.sum(freqs * fft) / np.sum(fft))
    else:
        spectral_centroid = 0.0

    # Transient strength: ratio of peak in first 10ms vs overall peak
    peak = np.max(np.abs(audio))
    onset_samples = min(int(0.01 * sr), n)
    onset_peak = np.max(np.abs(audio[:onset_samples])) if onset_samples > 0 else 0
    transient_strength = float(onset_peak / max(peak, 1e-10))

    # Harmonic ratio: energy in harmonic partials vs total
    # Simple: ratio of energy below 2kHz vs total (for bass/tonal detection)
    low_cutoff = int(2000 * n / sr)
    if low_cutoff > 0 and len(fft) > low_cutoff:
        low_energy = float(np.sum(fft[:low_cutoff] ** 2))
        total_energy = float(np.sum(fft ** 2))
        harmonic_ratio = low_energy / max(total_energy, 1e-10)
    else:
        harmonic_ratio = 0.5

    # Spectral flatness (noise vs tonal)
    geo_mean = np.exp(np.mean(np.log(fft + 1e-10)))
    arith_mean = np.mean(fft)
    spectral_flatness = float(geo_mean / max(arith_mean, 1e-10))

    # Decay rate: how fast the signal decays
    env_chunks = 20
    chunk_size = max(1, n // env_chunks)
    envelope = [float(np.sqrt(np.mean(audio[i * chunk_size:(i + 1) * chunk_size] ** 2)))
                for i in range(min(env_chunks, n // max(chunk_size, 1)))]
    if len(envelope) >= 3 and envelope[0] > 0:
        decay_rate = 1.0 - (envelope[-1] / max(envelope[0], 1e-10))
    else:
        decay_rate = 0.5

    # Pitch detection (autocorrelation)
    is_pitched = False
    if n > 200:
        corr = np.correlate(audio[:min(n, sr // 2)], audio[:min(n, sr // 2)], mode='full')
        corr = corr[len(corr) // 2:]
        # Find first peak after lag 0
        min_lag = int(sr / 2000)  # 2kHz max
        max_lag = int(sr / 30)    # 30Hz min
        if max_lag < len(corr) and min_lag < max_lag:
            search = corr[min_lag:max_lag]
            if len(search) > 0 and corr[0] > 0:
                pitch_confidence = float(np.max(search) / corr[0])
                is_pitched = pitch_confidence > 0.3

    # Is percussive: fast transient + fast decay + noisy
    is_percussive = (transient_strength > 0.3 and duration < 0.8 and spectral_flatness > 0.1)

    return {
        'duration': duration,
        'rms_energy': rms,
        'spectral_centroid': spectral_centroid,
        'transient_strength': transient_strength,
        'harmonic_ratio': harmonic_ratio,
        'spectral_flatness': spectral_flatness,
        'decay_rate': decay_rate,
        'is_pitched': is_pitched,
        'is_percussive': is_percussive,
    }


def _score_category(features, cat_name):
    """Score how well features match a category profile. Returns 0-100."""
    profile = PROFILES.get(cat_name)
    if not profile:
        return 0

    scores = []

    # Spectral centroid match
    lo, hi = profile['spectral_centroid']
    sc = features.get('spectral_centroid', 0)
    if lo <= sc <= hi:
        scores.append(100)
    else:
        dist = min(abs(sc - lo), abs(sc - hi))
        span = hi - lo
        scores.append(max(0, int(100 - (dist / max(span, 1)) * 100)))

    # Duration match
    lo, hi = profile['duration']
    dur = features.get('duration', 0)
    if lo <= dur <= hi:
        scores.append(100)
    else:
        dist = min(abs(dur - lo), abs(dur - hi))
        scores.append(max(0, int(100 - dist * 200)))

    # Transient strength match
    lo, hi = profile['transient_strength']
    ts = features.get('transient_strength', 0)
    if lo <= ts <= hi:
        scores.append(90)
    else:
        scores.append(max(0, int(90 - abs(ts - (lo + hi) / 2) * 150)))

    # Harmonic ratio match
    lo, hi = profile['harmonic_ratio']
    hr = features.get('harmonic_ratio', 0)
    if lo <= hr <= hi:
        scores.append(85)
    else:
        scores.append(max(0, int(85 - abs(hr - (lo + hi) / 2) * 120)))

    # RMS energy match
    lo, hi = profile['rms_energy']
    rms = features.get('rms_energy', 0)
    if lo <= rms <= hi:
        scores.append(80)
    else:
        scores.append(max(0, int(80 - abs(rms - (lo + hi) / 2) * 100)))

    # Percussive match
    if profile['is_percussive'] == features.get('is_percussive', False):
        scores.append(90)
    else:
        scores.append(20)

    # Pitched match
    if profile['is_pitched'] == features.get('is_pitched', False):
        scores.append(85)
    else:
        scores.append(25)

    return int(np.mean(scores)) if scores else 0


def classify_sample(filepath):
    """
    Classify a WAV sample.
    Returns: {
        'category': str,
        'confidence': int (0-100),
        'all_scores': {cat: score, ...},
        'features': {...}
    }
    """
    try:
        audio, sr = load_wav_data(filepath)
    except Exception as e:
        return {'category': 'fx', 'confidence': 0, 'all_scores': {}, 'features': {}, 'error': str(e)}

    if sr != SAMPLE_RATE:
        audio = signal.resample(audio, int(len(audio) * SAMPLE_RATE / sr)).astype(np.float32)

    features = extract_features(audio, SAMPLE_RATE)

    # Score against all categories
    all_scores = {}
    for cat in CATEGORIES:
        all_scores[cat] = _score_category(features, cat)

    # Pick best
    best_cat = max(all_scores, key=all_scores.get)
    confidence = all_scores[best_cat]

    return {
        'category': best_cat,
        'confidence': confidence,
        'all_scores': all_scores,
        'features': {k: round(v, 4) if isinstance(v, float) else v for k, v in features.items()},
    }
