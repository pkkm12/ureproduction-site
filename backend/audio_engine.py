import numpy as np
from scipy import signal
import wave
import os

SAMPLE_RATE = 44100
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
SCALES = {
    'minor': [0, 2, 3, 5, 7, 8, 10],
    'minor_pentatonic': [0, 3, 5, 7, 10],
    'harmonic_minor': [0, 2, 3, 5, 7, 8, 11],
    'phrygian': [0, 1, 3, 5, 7, 8, 10],
}
TIMBRES = {
    'dark_bell': {'h': [(1, .7), (2, .3), (3, .15), (5, .05)], 'a': .005, 'd': .3, 's': .3, 'r': .2},
    'piano': {'h': [(1, .6), (2, .3), (3, .2), (4, .1), (5, .08), (6, .05)], 'a': .01, 'd': .2, 's': .5, 'r': .3},
    'warm_lead': {'h': [(1, .8), (2, .15), (3, .05)], 'a': .02, 'd': .1, 's': .6, 'r': .15},
    'harsh_lead': {'h': [(1, .5), (3, .3), (5, .15), (7, .05)], 'a': .002, 'd': .1, 's': .4, 'r': .1},
}
STYLE_CONFIGS = {
    'dark_trap':      {'timbre': 'dark_bell',  'oct': 5, 'prog': [0, 5, 3, 6], 'mel_density': .5},
    'melodic_trap':   {'timbre': 'warm_lead',  'oct': 5, 'prog': [0, 6, 3, 5], 'mel_density': .7},
    'aggressive_trap':{'timbre': 'harsh_lead', 'oct': 4, 'prog': [0, 3, 5, 6], 'mel_density': .4},
    'sad_piano_trap': {'timbre': 'piano',      'oct': 5, 'prog': [0, 5, 3, 6], 'mel_density': .65},
    'drill':          {'timbre': 'dark_bell',  'oct': 4, 'prog': [0, 5, 1, 6], 'mel_density': .45},
}
MIX = {
    'kick': .9, 'snare': .85, 'clap': .7, 'hihat': .42, 'openhat': .35,
    'perc': .45, 'bass808': .88, 'fx': .35, 'melody': .5,
    'counter': .3, 'chords': .3, 'arp': .22, 'pad': .2,
}

# ─── FIXED PATTERNS (16 steps = 1 bar, professional trap) ───

# KICK: base pos 0,6,10,14 — variations add 3,7,11
KICK_BASE =       [1, 0, 0, 0,  0, 0, 1, 0,  0, 0, 1, 0,  0, 0, 1, 0]
KICK_VAR_A =      [1, 0, 0, 1,  0, 0, 1, 0,  0, 0, 1, 0,  0, 0, 1, 0]
KICK_VAR_B =      [1, 0, 0, 0,  0, 0, 1, 1,  0, 0, 1, 0,  0, 0, 1, 0]
KICK_VAR_C =      [1, 0, 0, 1,  0, 0, 1, 1,  0, 0, 1, 1,  0, 0, 1, 0]
KICK_FILL =       [1, 0, 1, 0,  1, 0, 1, 0,  1, 0, 1, 0,  1, 0, 1, 0]
KICK_CHORUS =     [1, 0, 0, 1,  0, 0, 1, 1,  0, 0, 1, 1,  0, 0, 1, 0]

# SNARE: always on 4 and 12, ghost on 11
SNARE_BASE =      [0, 0, 0, 0,  1, 0, 0, 0,  0, 0, 0, 0,  1, 0, 0, 0]
SNARE_GHOST =     [0, 0, 0, 0,  1, 0, 0, 0,  0, 0, 0,.4,  1, 0, 0, 0]
SNARE_FILL =      [0, 0, 0, 0,  1, 0, 0, 0,  0, 0,.5,.5,  1, 0,.6,.7]

# HI-HAT: continuous 16 steps, velocity pattern, rolls on 6,7,14,15
# positive = normal hit with velocity, negative = roll (3 hits in 1 step)
HH_VERSE = [
    .9, .4, .7, .4,  .9, .5, -.7, -.7,
    .9, .4, .7, .4,  .9, .5, -.7, -.8,
]
HH_CHORUS = [
    1., .5, .8, .5,  1., .6, -.9, -.9,
    1., .5, .8, .5,  1., .6, -.9, -1.,
]
HH_INTRO = [
    .5, .2, .4, .2,  .5, .3, .4, .3,
    .5, .2, .4, .2,  .5, .3, .4, .3,
]

# OPEN HAT: pos 7 and 15
OH_BASE =         [0, 0, 0, 0,  0, 0, 0, 1,  0, 0, 0, 0,  0, 0, 0, 1]

# PERC: pos 5 and 13
PERC_BASE =       [0, 0, 0, 0,  0, 1, 0, 0,  0, 0, 0, 0,  0, 1, 0, 0]
PERC_CHORUS =     [0, 0, 0, 0,  0, 1, 0, 0,  0, 0, 1, 0,  0, 1, 0, 0]

# 808 BASS: pos 0,6,10,14
BASS_BASE =       [1, 0, 0, 0,  0, 0, 1, 0,  0, 0, 1, 0,  0, 0, 1, 0]
BASS_VAR =        [1, 0, 0, 0,  0, 0, 1, 0,  0, 0, 1, 0,  0, 0, 0, 1]


def midi_to_freq(m):
    return 440. * (2. ** ((m - 69) / 12.))


def note_to_midi(n, o=4):
    return (o + 1) * 12 + NOTE_NAMES.index(n)


def scale_notes(root, sc, octaves=3):
    ivs = SCALES.get(sc, SCALES['minor'])
    ns = []
    for o in range(-1, octaves):
        for iv in ivs:
            n = root + o * 12 + iv
            if 0 <= n <= 127:
                ns.append(n)
    return sorted(set(ns))


def load_sample(fp):
    with wave.open(fp, 'r') as wf:
        frames = wf.readframes(wf.getnframes())
        sw, ch, sr = wf.getsampwidth(), wf.getnchannels(), wf.getframerate()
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
    if sr != SAMPLE_RATE:
        d = signal.resample(d, int(len(d) * SAMPLE_RATE / sr)).astype(np.float32)
    return d


def pitch_sample(s, semi):
    if abs(semi) < .01:
        return s.copy()
    r = 2. ** (semi / 12.)
    nl = max(1, int(len(s) / r))
    return signal.resample(s, nl).astype(np.float32)


class TrapBeatEngine:
    def __init__(self):
        self.sr = SAMPLE_RATE
        self.samples = {}

    def load_user_samples(self, sample_dir):
        self.samples = {}
        for name in ['kick', 'snare', 'clap', 'hihat', 'openhat', 'perc', 'bass808', 'fx',
                      'melody', 'counter_melody', 'arp', 'pad', 'chords']:
            p = os.path.join(sample_dir, f'{name}.wav')
            if os.path.exists(p):
                try:
                    self.samples[name] = load_sample(p)
                except Exception:
                    pass

    def _gs(self, name):
        if name in self.samples:
            return self.samples[name]
        return self._fb(name)

    def _has_sample(self, name):
        return name in self.samples

    def _loop_sample(self, sample, total_samples):
        if len(sample) == 0:
            return np.zeros(total_samples, np.float32)
        if len(sample) >= total_samples:
            return sample[:total_samples].copy()
        reps = (total_samples // len(sample)) + 1
        looped = np.tile(sample, reps)[:total_samples]
        fade = min(int(.01 * self.sr), len(sample) // 4)
        if fade > 0:
            for i in range(reps - 1):
                pos = (i + 1) * len(sample)
                if pos + fade < total_samples and pos - fade >= 0:
                    looped[pos - fade:pos] *= np.linspace(1, 0, fade)
                    looped[pos:pos + fade] *= np.linspace(0, 1, fade)
        return looped

    def _fb(self, name):
        sr = self.sr
        if name == 'kick':
            n = int(sr * .35)
            t = np.linspace(0, .35, n)
            f = 160 * np.exp(-t * 12) + 38
            s = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 7)
            cn = min(int(.004 * sr), n)
            s[:cn] += np.random.randn(cn) * np.exp(-np.linspace(0, 6, cn)) * .25
            return (s * .9).astype(np.float32)
        if name == 'snare':
            n = int(sr * .22)
            t = np.linspace(0, .22, n)
            ns = np.random.randn(n) * np.exp(-t * 18)
            tn = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 25)
            s = ns * .65 + tn * .35
            try:
                b, a = signal.butter(3, [150 / (sr / 2), 9000 / (sr / 2)], 'band')
                s = signal.lfilter(b, a, s)
            except Exception:
                pass
            return (s * .8).astype(np.float32)
        if name == 'clap':
            n = int(sr * .18)
            s = np.zeros(n, np.float32)
            for off in [0, .008, .015, .02]:
                st = int(off * sr)
                rem = n - st
                if rem > 0:
                    s[st:] += np.random.randn(rem) * np.exp(-np.linspace(0, 15, rem)) * .5
            try:
                b, a = signal.butter(3, [500 / (sr / 2), 4000 / (sr / 2)], 'band')
                s = signal.lfilter(b, a, s)
            except Exception:
                pass
            return (s * .7).astype(np.float32)
        if name == 'hihat':
            n = int(sr * .06)
            t = np.linspace(0, .06, n)
            s = np.random.randn(n) * np.exp(-t * 70)
            try:
                b, a = signal.butter(3, 6000 / (sr / 2), 'high')
                s = signal.lfilter(b, a, s)
            except Exception:
                pass
            return (s * .35).astype(np.float32)
        if name == 'openhat':
            n = int(sr * .25)
            t = np.linspace(0, .25, n)
            s = np.random.randn(n) * np.exp(-t * 12)
            try:
                b, a = signal.butter(3, 5000 / (sr / 2), 'high')
                s = signal.lfilter(b, a, s)
            except Exception:
                pass
            return (s * .3).astype(np.float32)
        if name == 'perc':
            n = int(sr * .1)
            t = np.linspace(0, .1, n)
            s = np.sin(2 * np.pi * 800 * t) * np.exp(-t * 40)
            s += np.random.randn(n) * np.exp(-t * 50) * .3
            return (s * .5).astype(np.float32)
        if name == 'bass808':
            n = int(sr * 1.)
            t = np.linspace(0, 1., n)
            f = midi_to_freq(36)
            pe = 1. + .6 * np.exp(-t * 25)
            s = np.sin(2 * np.pi * np.cumsum(f * pe) / sr)
            s = np.tanh(s * 1.8) / np.tanh(1.8) * np.exp(-t * .8)
            return (s * .85).astype(np.float32)
        if name == 'fx':
            n = int(sr * .5)
            return (np.random.randn(n) * np.linspace(0, 1, n) * .3).astype(np.float32)
        return np.zeros(int(.1 * sr), np.float32)

    # ─── STRUCTURE ───

    def build_structure(self, dur, bpm):
        spb = 4 * 60. / bpm
        tb = max(int(dur / spb), 8)
        if tb <= 16:
            sec = [('intro', 2), ('verse', 5), ('chorus', 5), ('outro', 4)]
        elif tb <= 32:
            sec = [('intro', 4), ('verse', 8), ('chorus', 8), ('verse', 8), ('outro', 4)]
        elif tb <= 64:
            sec = [('intro', 4), ('verse', 12), ('chorus', 8), ('verse', 12), ('chorus', 8), ('outro', 4)]
        else:
            i_b, o_b = 8, 8
            body = tb - i_b - o_b
            vb = body // 4
            cb = body // 4
            sec = [('intro', i_b), ('verse', vb + body - 4 * (body // 4)),
                   ('chorus', cb), ('verse', vb), ('chorus', cb), ('outro', o_b)]
        al = sum(b for _, b in sec)
        if al < tb:
            d = tb - al
            for i, (n, b) in enumerate(sec):
                if n == 'verse':
                    sec[i] = (n, b + d)
                    break
        elif al > tb:
            d = al - tb
            for i in range(len(sec) - 2, 0, -1):
                n, b = sec[i]
                r = min(d, b - 2)
                if r > 0:
                    sec[i] = (n, b - r)
                    d -= r
                if d <= 0:
                    break
        return sec

    # ─── KICK PATTERN ───

    def _kick_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)

        for bar in range(bars):
            off = bar * 16

            # Section-based pattern selection
            if sec == 'intro':
                if bar < 2:
                    continue  # No kick first 2 bars of intro
                pat = KICK_BASE
                vel = .6
            elif sec == 'verse':
                # Alternate base and variation A every 2 bars
                if bar % 4 < 2:
                    pat = KICK_BASE
                else:
                    pat = KICK_VAR_A
                vel = .85
            elif sec == 'chorus':
                # Denser kick in chorus, alternate between chorus and var_c
                if bar % 4 < 2:
                    pat = KICK_CHORUS
                else:
                    pat = KICK_VAR_C
                vel = 1.0
            elif sec == 'outro':
                if bar > bars - 2:
                    pat = [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]  # minimal
                else:
                    pat = KICK_BASE
                vel = .5 + .3 * (1 - bar / max(bars, 1))
            else:
                pat = KICK_BASE
                vel = .8

            # Fill at last bar of 4-bar phrase
            if (bar + 1) % 4 == 0 and sec in ['verse', 'chorus']:
                pat = KICK_FILL

            for s in range(16):
                if pat[s]:
                    p[off + s] = float(pat[s]) * vel

        return p

    # ─── SNARE PATTERN ───

    def _snare_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)

        for bar in range(bars):
            off = bar * 16

            if sec == 'intro':
                if bar < 2:
                    continue
                # Light snare in intro
                p[off + 4] = .5
                p[off + 12] = .5
            elif sec == 'verse':
                # Standard snare on 4 and 12, ghost on 11 every other bar
                p[off + 4] = .9
                p[off + 12] = .9
                if bar % 2 == 1:
                    p[off + 11] = .35  # ghost snare
            elif sec == 'chorus':
                # Full snare, ghost every bar, extra hits at phrase ends
                p[off + 4] = 1.0
                p[off + 12] = 1.0
                p[off + 11] = .4  # ghost every bar in chorus
                # Snare roll at end of 4-bar phrase
                if (bar + 1) % 4 == 0:
                    p[off + 13] = .5
                    p[off + 14] = .6
                    p[off + 15] = .7
            elif sec == 'outro':
                if bar < bars - 1:
                    p[off + 4] = .6
                    p[off + 12] = .6
                # Last bar: no snare (fade out)

        return p

    # ─── CLAP PATTERN ───

    def _clap_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)

        for bar in range(bars):
            off = bar * 16
            if sec == 'intro' and bar < 2:
                continue
            # Clap layers with snare on 4 and 12
            if sec == 'chorus':
                p[off + 4] = .75
                p[off + 12] = .75
            else:
                p[off + 4] = .55
                p[off + 12] = .55

        return p

    # ─── HI-HAT PATTERN (CONTINUOUS, ROLLS) ───

    def _hh_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)

        for bar in range(bars):
            off = bar * 16

            if sec == 'intro':
                pat = HH_INTRO
                # First bar even lighter
                if bar == 0:
                    for s in range(16):
                        p[off + s] = HH_INTRO[s] * .5
                    continue
            elif sec == 'chorus':
                pat = HH_CHORUS
            else:
                pat = HH_VERSE

            # Apply pattern
            for s in range(16):
                p[off + s] = pat[s]

            # Outro: progressively thin out
            if sec == 'outro':
                fade = 1.0 - (bar / max(bars, 1)) * .6
                for s in range(16):
                    p[off + s] *= fade

        return p

    # ─── OPEN HAT PATTERN ───

    def _oh_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)

        for bar in range(bars):
            off = bar * 16

            if sec == 'intro':
                # No open hat in intro
                continue
            elif sec == 'chorus':
                # Open hat on 7 and 15 every bar, full velocity
                p[off + 7] = .85
                p[off + 15] = .85
            elif sec == 'verse':
                # Open hat on 7 and 15, slightly softer
                p[off + 7] = .7
                p[off + 15] = .7
            elif sec == 'outro':
                if bar < bars - 2:
                    p[off + 7] = .5
                    p[off + 15] = .5

        return p

    # ─── PERCUSSION PATTERN ───

    def _perc_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)

        for bar in range(bars):
            off = bar * 16

            if sec == 'intro':
                continue  # No perc in intro
            elif sec == 'chorus':
                # Perc on 5 and 13, extra hit on 10 for more groove
                p[off + 5] = .8
                p[off + 13] = .8
                if bar % 2 == 0:
                    p[off + 10] = .5
            elif sec == 'verse':
                # Perc on 5 and 13
                p[off + 5] = .65
                p[off + 13] = .65
            elif sec == 'outro':
                if bar < bars - 2:
                    p[off + 5] = .4
                    p[off + 13] = .4

        return p

    # ─── 808 BASS NOTES ───

    def _bass_notes(self, root, sc, style, sec, bars, ai_bass=None):
        total = bars * 16
        ns = np.zeros(total, np.int32)
        br = root - 24  # bass root 2 octaves down
        ivs = SCALES.get(sc, SCALES['minor'])
        prog = STYLE_CONFIGS.get(style, {}).get('prog', [0, 5, 3, 6])

        for bar in range(bars):
            off = bar * 16

            if sec == 'intro' and bar < 2:
                continue

            # Get current chord root from progression
            pi = (bar // 2) % len(prog)
            dg = prog[pi]
            chord_root = br + ivs[dg % len(ivs)]

            # Neighboring note for variation (step up in scale)
            next_dg = (dg + 1) % len(ivs)
            neighbor = br + ivs[next_dg % len(ivs)]

            if ai_bass is not None:
                # AI-driven bass
                for s in range(16):
                    ai_idx = s % len(ai_bass)
                    deg = ai_bass[ai_idx]
                    if deg >= 0:
                        ns[off + s] = br + ivs[deg % len(ivs)]
            else:
                # Fixed pattern: 0, 6, 10, 14
                if sec == 'chorus':
                    # Denser bass in chorus with variation
                    ns[off + 0] = chord_root
                    ns[off + 6] = chord_root
                    ns[off + 10] = chord_root
                    ns[off + 14] = neighbor if bar % 2 == 1 else chord_root
                    # Extra note in chorus
                    if bar % 4 >= 2:
                        ns[off + 3] = chord_root
                elif sec == 'verse':
                    ns[off + 0] = chord_root
                    ns[off + 6] = chord_root
                    ns[off + 10] = chord_root
                    ns[off + 14] = chord_root
                    # Variation every 4 bars
                    if bar % 4 == 3:
                        ns[off + 14] = neighbor
                elif sec == 'outro':
                    if bar < bars - 2:
                        ns[off + 0] = chord_root
                        ns[off + 10] = chord_root
                else:
                    # Intro (bars 2+)
                    ns[off + 0] = chord_root
                    ns[off + 10] = chord_root

        return ns

    # ─── MELODY NOTES (STEPWISE, REPETITIVE MOTIFS) ───

    def _melody_notes(self, root, sc, style, sec, bars, ai_mel=None):
        total = bars * 16
        ns = np.zeros(total, np.int32)
        cfg = STYLE_CONFIGS.get(style, STYLE_CONFIGS['dark_trap'])
        mr = root + (cfg['oct'] - 4) * 12
        sn = scale_notes(mr, sc, 2)
        if not sn:
            return ns

        ivs = SCALES.get(sc, SCALES['minor'])

        if ai_mel is not None:
            # Build phrase from AI scale degrees
            phrase = []
            for deg in ai_mel:
                if deg >= 0:
                    note = mr + ivs[deg % len(ivs)]
                    phrase.append(note)
                else:
                    phrase.append(0)
            # Pad to 16 if needed
            while len(phrase) < 16:
                phrase.append(0)
        else:
            # BUILD A MUSICAL PHRASE: stepwise motion, repetitive motif
            # Create a 4-note motif that repeats with variation
            mid = len(sn) // 2
            # Start from middle of scale
            motif_indices = [mid, mid + 1, mid + 2, mid + 1]  # stepwise up then back

            # Build 2-bar phrase (32 steps) from motif
            # Rhythm: notes on specific steps that sound musical
            # Verse rhythm: sparser
            verse_rhythm = [1, 0, 0, 0,  1, 0, 1, 0,  0, 0, 1, 0,  1, 0, 0, 0]
            chorus_rhythm = [1, 0, 1, 0,  1, 0, 1, 0,  1, 0, 1, 0,  1, 0, 1, 0]

            phrase = [0] * 16
            note_idx = 0
            rhythm = chorus_rhythm if sec == 'chorus' else verse_rhythm

            for s in range(16):
                if rhythm[s]:
                    idx = motif_indices[note_idx % len(motif_indices)]
                    idx = max(0, min(idx, len(sn) - 1))
                    phrase[s] = sn[idx]
                    note_idx += 1

        # Tile phrase across bars with section-appropriate handling
        for bar in range(bars):
            off = bar * 16

            if sec == 'intro':
                if bar < 2:
                    continue
                # Light melody in intro - only half the notes
                for s in range(16):
                    if s % 4 == 0 and phrase[s % len(phrase)] > 0:
                        ns[off + s] = phrase[s % len(phrase)]
                continue

            if sec == 'outro':
                if bar > bars // 2:
                    continue
                # Simplified outro melody
                for s in range(16):
                    if s % 4 == 0 and phrase[s % len(phrase)] > 0:
                        ns[off + s] = phrase[s % len(phrase)]
                continue

            # Verse and chorus: full phrase with bar-based variation
            for s in range(16):
                ns[off + s] = phrase[s % len(phrase)]

            # Every 4 bars, shift motif notes up by 1 scale degree for variation
            if bar % 4 >= 2:
                for s in range(16):
                    if ns[off + s] > 0 and ns[off + s] in sn:
                        idx = sn.index(ns[off + s])
                        # Shift up by 1, keep in bounds
                        new_idx = min(idx + 1, len(sn) - 1)
                        ns[off + s] = sn[new_idx]

        return ns

    # ─── CHORD NOTES ───

    def _chord_notes(self, root, sc, style, sec, bars, ai_prog=None):
        prog = ai_prog if ai_prog else STYLE_CONFIGS.get(style, {}).get('prog', [0, 5, 3, 6])
        ivs = SCALES.get(sc, SCALES['minor'])
        cr = root + 12
        out = []
        for bar in range(bars):
            if sec == 'intro' and bar < 2:
                out.append([])
                continue
            if sec == 'outro' and bar >= bars - 2:
                out.append([])
                continue
            pi = (bar // 2) % len(prog)
            dg = prog[pi]
            rn = cr + ivs[dg % len(ivs)]
            tn = cr + ivs[(dg + 2) % len(ivs)]
            fn = cr + ivs[(dg + 4) % len(ivs)]
            if tn <= rn:
                tn += 12
            if fn <= tn:
                fn += 12
            out.append([rn, tn, fn])
        return out

    # ─── SYNTHESIS ───

    def _synth_tone(self, freq, dur, timbre='dark_bell', vel=.5):
        n = int(self.sr * dur)
        if n <= 0:
            return np.zeros(1, np.float32)
        t = np.linspace(0, dur, n, endpoint=False)
        tb = TIMBRES.get(timbre, TIMBRES['dark_bell'])
        w = np.zeros(n, np.float32)
        for h, amp in tb['h']:
            if freq * h < self.sr / 2:
                w += np.sin(2 * np.pi * freq * h * t).astype(np.float32) * amp
        pk = np.max(np.abs(w))
        if pk > 0:
            w /= pk
        env = np.ones(n, np.float32) * tb['s']
        an = min(int(tb['a'] * self.sr), n - 1)
        dn = min(int(tb['d'] * self.sr), n - an - 1)
        rn = min(int(tb['r'] * self.sr), n - 1)
        if an > 0:
            env[:an] = np.linspace(0, 1, an)
        if dn > 0 and an + dn < n:
            env[an:an + dn] = np.linspace(1, tb['s'], dn)
        if rn > 0:
            env[-rn:] = np.linspace(tb['s'], 0, rn)
        return w * env * vel

    def _place(self, samp, pat, sd, tot):
        a = np.zeros(tot, np.float32)
        for s in range(len(pat)):
            v = pat[s]
            if v <= 0:
                continue
            pos = int(s * sd * self.sr)
            if pos >= tot:
                break
            buf = samp * v
            end = min(pos + len(buf), tot)
            a[pos:end] += buf[:end - pos]
        return a

    def _place_hh(self, samp, pat, sd, tot):
        a = np.zeros(tot, np.float32)
        for s in range(len(pat)):
            v = pat[s]
            if v == 0:
                continue
            pos = int(s * sd * self.sr)
            if pos >= tot:
                break
            if v > 0:
                buf = samp * v
                end = min(pos + len(buf), tot)
                a[pos:end] += buf[:end - pos]
            else:
                # Roll: 3 hits in 1 step (triplet)
                rv = abs(v)
                rd = sd / 3
                for r in range(3):
                    rp = pos + int(r * rd * self.sr)
                    vv = rv * (.5 + r * .2)  # crescendo roll
                    buf = samp * vv
                    end = min(rp + len(buf), tot)
                    if rp < tot:
                        a[rp:end] += buf[:end - rp]
        return a

    def _place_808(self, samp, notes, sd, tot):
        a = np.zeros(tot, np.float32)
        for s in range(len(notes)):
            note = notes[s]
            if note <= 0:
                continue
            pos = int(s * sd * self.sr)
            if pos >= tot:
                break
            ps = pitch_sample(samp, note - 36)
            ml = int(2 * 4 * sd * self.sr)
            for f in range(s + 1, len(notes)):
                if notes[f] > 0:
                    ml = int((f - s) * sd * self.sr)
                    break
            buf = ps[:ml]
            fn = min(int(.01 * self.sr), len(buf))
            if fn > 0 and len(buf) > fn:
                buf[-fn:] *= np.linspace(1, 0, fn)
            end = min(pos + len(buf), tot)
            a[pos:end] += buf[:end - pos]
        return a

    def _render_melody(self, notes, sd, tot, timbre, vel=.5):
        a = np.zeros(tot, np.float32)
        nd = sd * 3
        for s in range(len(notes)):
            note = notes[s]
            if note <= 0:
                continue
            pos = int(s * sd * self.sr)
            if pos >= tot:
                break
            tone = self._synth_tone(midi_to_freq(note), nd, timbre, vel)
            end = min(pos + len(tone), tot)
            a[pos:end] += tone[:end - pos]
        return a

    def _render_chords(self, chords, spb_sec, tot, timbre='warm_lead'):
        a = np.zeros(tot, np.float32)
        cd = spb_sec * 2
        for bar, chord in enumerate(chords):
            if not chord or bar % 2 != 0:
                continue
            pos = int(bar * spb_sec * self.sr)
            if pos >= tot:
                break
            for note in chord:
                tone = self._synth_tone(midi_to_freq(note), cd, timbre, .3)
                end = min(pos + len(tone), tot)
                a[pos:end] += tone[:end - pos]
        return a

    def _render_pad(self, root, dur_sec, tot):
        t = np.linspace(0, dur_sec, tot, endpoint=False)
        f = midi_to_freq(root)
        pad = np.zeros(tot, np.float32)
        for h in [1, 2, 3]:
            pad += np.sin(2 * np.pi * f * h * t / 2).astype(np.float32) / (h * 2)
        pad *= (.5 + .5 * np.sin(2 * np.pi * .1 * t)).astype(np.float32)
        atk = min(int(2. * self.sr), tot - 1)
        rel = min(int(2. * self.sr), tot - 1)
        if atk > 0:
            pad[:atk] *= np.linspace(0, 1, atk)
        if rel > 0:
            pad[-rel:] *= np.linspace(1, 0, rel)
        return pad * .15

    def _render_fx(self, boundaries, tot, spb_sec):
        a = np.zeros(tot, np.float32)
        fx = self._gs('fx')
        for bb in boundaries:
            pos = int(bb * spb_sec * self.sr)
            rd = int(2 * spb_sec * self.sr)
            rs = max(0, pos - rd)
            ad = pos - rs
            if ad > 0:
                riser = np.random.randn(ad).astype(np.float32) * (np.linspace(0, 1, ad) ** 2) * .25
                end = min(rs + ad, tot)
                a[rs:end] += riser[:end - rs]
            if pos < tot:
                end = min(pos + len(fx), tot)
                a[pos:end] += fx[:end - pos] * .5
        return a

    # ─── MIDI ───

    def generate_midi(self, bpm, all_melody, all_bass, all_chords):
        try:
            from midiutil import MIDIFile
        except ImportError:
            return None
        midi = MIDIFile(3)
        step_beats = 0.25
        for track, (name, notes) in enumerate([
            ('Melody', all_melody), ('808 Bass', all_bass), ('Chords', all_chords)
        ]):
            midi.addTrackName(track, 0, name)
            midi.addTempo(track, 0, bpm)
            if isinstance(notes[0] if notes else 0, (list, tuple)):
                for step, chord in enumerate(notes):
                    if chord:
                        for n in chord:
                            if n > 0:
                                midi.addNote(track, 0, int(n), step * step_beats * 4, 4 * step_beats, 100)
            else:
                for step, note in enumerate(notes):
                    if note and note > 0:
                        midi.addNote(track, 0, int(note), step * step_beats, 2 * step_beats, 100)
        return midi

    # ─── FULL RENDER ───

    def render_full_beat(self, bpm, dur_sec, style, key_name, scale_name, seed=None, ai_comp=None):
        if seed is not None:
            np.random.seed(seed)
        else:
            np.random.seed()

        root = note_to_midi(key_name, 4)
        spb = 4 * 60. / bpm
        sd = 60. / bpm / 4
        structure = self.build_structure(dur_sec, bpm)
        tb = sum(b for _, b in structure)
        td = tb * spb
        tot = int(td * self.sr)
        stems = {k: np.zeros(tot, np.float32) for k in ['drums', 'melody', 'harmony', 'bass', 'fx']}
        cfg = STYLE_CONFIGS.get(style, STYLE_CONFIGS['dark_trap'])
        boundaries = []
        bo = 0
        all_melody_notes = []
        all_bass_notes = []
        all_chord_notes = []

        ai_prog = ai_comp.get('progression') if ai_comp else None
        verse_mel = ai_comp.get('verse_melody') if ai_comp else None
        chorus_mel = ai_comp.get('chorus_melody') if ai_comp else None
        verse_bass = ai_comp.get('verse_bass') if ai_comp else None
        chorus_bass = ai_comp.get('chorus_bass') if ai_comp else None

        for sec_type, bars in structure:
            ss = int(bo * spb * self.sr)
            sn = int(bars * spb * self.sr)
            if bo > 0:
                boundaries.append(bo)
            ai_mel = chorus_mel if sec_type == 'chorus' else verse_mel
            ai_bas = chorus_bass if sec_type == 'chorus' else verse_bass

            # DRUMS
            kick = self._place(self._gs('kick'), self._kick_p(style, sec_type, bars), sd, sn)
            snare = self._place(self._gs('snare'), self._snare_p(style, sec_type, bars), sd, sn)
            clap = self._place(self._gs('clap'), self._clap_p(style, sec_type, bars), sd, sn)
            hh = self._place_hh(self._gs('hihat'), self._hh_p(style, sec_type, bars), sd, sn)
            oh = self._place(self._gs('openhat'), self._oh_p(style, sec_type, bars), sd, sn)
            perc = self._place(self._gs('perc'), self._perc_p(style, sec_type, bars), sd, sn)

            drums = (kick * MIX['kick'] + snare * MIX['snare'] + clap * MIX['clap'] +
                     hh * MIX['hihat'] + oh * MIX['openhat'] + perc * MIX['perc'])

            end = min(ss + sn, tot)
            al = end - ss
            stems['drums'][ss:end] += drums[:al]

            # BASS
            bass_n = self._bass_notes(root, scale_name, style, sec_type, bars, ai_bas)
            all_bass_notes.extend(bass_n.tolist())
            bass_a = self._place_808(self._gs('bass808'), bass_n, sd, sn)
            stems['bass'][ss:end] += bass_a[:al] * MIX['bass808']

            # MELODY
            if self._has_sample('melody'):
                mel_audio = self._loop_sample(self.samples['melody'], sn) * MIX['melody']
            else:
                mel_n = self._melody_notes(root, scale_name, style, sec_type, bars, ai_mel)
                all_melody_notes.extend(mel_n.tolist())
                mel_audio = self._render_melody(mel_n, sd, sn, cfg['timbre'], .5) * MIX['melody']

            if self._has_sample('counter_melody'):
                ctr_audio = self._loop_sample(self.samples['counter_melody'], sn) * MIX['counter']
            else:
                ctr_n = self._melody_notes(root, scale_name, style, sec_type, bars)
                ctr_audio = self._render_melody(ctr_n, sd, sn, cfg['timbre'], .3) * MIX['counter']

            stems['melody'][ss:end] += (mel_audio[:al] + ctr_audio[:al])

            # HARMONY
            if self._has_sample('arp'):
                arp_audio = self._loop_sample(self.samples['arp'], sn) * MIX['arp']
            else:
                arp_audio = np.zeros(sn, np.float32)

            chord_n = self._chord_notes(root, scale_name, style, sec_type, bars, ai_prog)
            all_chord_notes.extend(chord_n)

            if self._has_sample('chords'):
                chords_audio = self._loop_sample(self.samples['chords'], sn) * MIX['chords']
            else:
                chords_audio = self._render_chords(chord_n, spb, sn, 'warm_lead') * MIX['chords']

            if self._has_sample('pad'):
                pad_audio = self._loop_sample(self.samples['pad'], sn) * MIX['pad']
            else:
                pad_audio = self._render_pad(root, bars * spb, sn) * MIX['pad']

            stems['harmony'][ss:end] += (chords_audio[:al] + pad_audio[:al] + arp_audio[:al])
            bo += bars

        # FX
        stems['fx'] = self._render_fx(boundaries, tot, spb)

        # MASTER MIX
        master = np.zeros(tot, np.float32)
        sm = {'drums': .85, 'melody': .7, 'harmony': .5, 'bass': .9, 'fx': .4}
        for name, audio in stems.items():
            master += audio * sm.get(name, .5)

        pk = np.max(np.abs(master))
        if pk > 0:
            master = master / pk * .9

        for name in stems:
            p = np.max(np.abs(stems[name]))
            if p > 0:
                stems[name] = stems[name] / p * .9

        info = {
            'bpm': bpm,
            'key': f"{key_name} {scale_name.replace('_', ' ')}",
            'style': style.replace('_', ' '),
            'duration_seconds': round(td, 1),
            'structure': [(s, b) for s, b in structure],
            'total_bars': tb,
            'seed': seed,
            'ai_enhanced': ai_comp is not None,
        }

        midi_data = self.generate_midi(bpm, all_melody_notes, all_bass_notes, all_chord_notes)
        return master, stems, structure, info, midi_data

    def save_wav(self, audio, fp):
        d = np.clip(audio * 32767, -32768, 32767).astype(np.int16)
        with wave.open(fp, 'w') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sr)
            wf.writeframes(d.tobytes())

    def get_waveform(self, audio, pts=200):
        cs = max(1, len(audio) // pts)
        wf = []
        for i in range(pts):
            s = i * cs
            e = min(s + cs, len(audio))
            wf.append(float(np.max(np.abs(audio[s:e]))) if s < len(audio) else 0.)
        return wf
