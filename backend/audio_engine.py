"""
BeatmakerKiller — Industry-Level Audio Engine v6
Signature motif system, organic groove, deep section variations,
mood system, intelligent 808, pro drums, auto-mix.
"""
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
    'dorian': [0, 2, 3, 5, 7, 9, 10],
}
TIMBRES = {
    'dark_bell':  {'h': [(1,.7),(2,.3),(3,.15),(5,.05)], 'a':.005,'d':.3,'s':.3,'r':.2},
    'piano':      {'h': [(1,.6),(2,.3),(3,.2),(4,.1),(5,.08),(6,.05)], 'a':.01,'d':.2,'s':.5,'r':.3},
    'warm_lead':  {'h': [(1,.8),(2,.15),(3,.05)], 'a':.02,'d':.1,'s':.6,'r':.15},
    'harsh_lead': {'h': [(1,.5),(3,.3),(5,.15),(7,.05)], 'a':.002,'d':.1,'s':.4,'r':.1},
    'soft_pad':   {'h': [(1,.9),(2,.1)], 'a':.08,'d':.3,'s':.7,'r':.5},
    'pluck':      {'h': [(1,.7),(2,.25),(4,.1)], 'a':.002,'d':.15,'s':.1,'r':.08},
}

# ── MOOD SYSTEM ──
MOOD_CONFIGS = {
    'dark': {
        'scale_pref': 'minor', 'timbre': 'dark_bell', 'oct': 4,
        'mel_density': .5, 'drum_density': .75, 'bass_density': .7,
        'energy_curve': [.3, .6, .9, .6, 1.0, .7, 1.0, .3],
        'prog_options': [[0,5,3,6], [0,3,5,1], [0,6,3,5]],
        'hat_intensity': .8, 'swing': .14, 'humanize': 3,
    },
    'sad': {
        'scale_pref': 'harmonic_minor', 'timbre': 'piano', 'oct': 5,
        'mel_density': .65, 'drum_density': .55, 'bass_density': .5,
        'energy_curve': [.2, .5, .7, .5, .8, .6, .8, .2],
        'prog_options': [[0,5,3,6], [0,6,5,3], [5,3,6,0]],
        'hat_intensity': .55, 'swing': .1, 'humanize': 4,
    },
    'aggressive': {
        'scale_pref': 'minor', 'timbre': 'harsh_lead', 'oct': 4,
        'mel_density': .55, 'drum_density': .9, 'bass_density': .85,
        'energy_curve': [.4, .75, 1.0, .75, 1.0, .8, 1.0, .4],
        'prog_options': [[0,3,5,6], [0,1,5,3], [0,5,6,3]],
        'hat_intensity': 1.0, 'swing': .16, 'humanize': 2,
    },
    'melodic': {
        'scale_pref': 'minor_pentatonic', 'timbre': 'warm_lead', 'oct': 5,
        'mel_density': .8, 'drum_density': .6, 'bass_density': .6,
        'energy_curve': [.25, .55, .8, .55, .85, .65, .85, .25],
        'prog_options': [[0,6,3,5], [0,5,6,3], [0,3,6,5]],
        'hat_intensity': .65, 'swing': .12, 'humanize': 3,
    },
    'drill': {
        'scale_pref': 'phrygian', 'timbre': 'dark_bell', 'oct': 4,
        'mel_density': .45, 'drum_density': .8, 'bass_density': .75,
        'energy_curve': [.35, .65, .9, .65, .95, .7, .95, .35],
        'prog_options': [[0,5,1,6], [0,1,5,3], [0,6,1,5]],
        'hat_intensity': .85, 'swing': .08, 'humanize': 2,
    },
}

STYLE_TO_MOOD = {
    'dark_trap': 'dark', 'melodic_trap': 'melodic', 'aggressive_trap': 'aggressive',
    'sad_piano_trap': 'sad', 'drill': 'drill', 'trap_classic': 'dark',
}

# Mix levels per stem category
MIX = {
    'kick':.92, 'snare':.88, 'clap':.72, 'hihat':.42, 'openhat':.34,
    'perc':.44, 'bass808':.90, 'fx':.36, 'melody':.50,
    'counter':.30, 'chords':.30, 'arp':.22, 'pad':.20,
}

SAMPLE_REQUIRED = {'kick','snare','clap','hihat','openhat','perc','bass808','fx'}

# ── DRUM PATTERNS (16 steps = 1 bar) ──
# Multiple kick variations for dynamic arrangement
KICK_PATTERNS = {
    'basic':    [1,0,0,0, 0,0,1,0, 0,0,1,0, 0,0,1,0],
    'bounce':   [1,0,0,1, 0,0,1,0, 0,0,1,0, 0,0,1,0],
    'dense':    [1,0,0,1, 0,0,1,1, 0,0,1,1, 0,0,1,0],
    'sparse':   [1,0,0,0, 0,0,0,0, 0,0,1,0, 0,0,0,0],
    'fill':     [1,0,1,0, 1,0,1,0, 1,0,1,0, 1,0,1,0],
    'syncopated':[1,0,0,0, 0,0,1,0, 0,0,0,1, 0,0,1,0],
    'drill':    [0,0,1,0, 0,0,1,0, 0,0,1,0, 0,1,0,1],
    'half':     [1,0,0,0, 0,0,0,0, 1,0,0,0, 0,0,0,0],
}

SNARE_PATTERNS = {
    'standard': [0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,0,0],
    'ghost':    [0,0,0,0,.95,0,0,0, 0,0,0,.35,1.,0,0,0],
    'roll':     [0,0,0,0,1.,0,0,0, 0,0,.5,.55,1.,0,.6,.7],
    'drill':    [0,0,0,0, 0,0,0,1, 0,0,0,0, 0,0,0,1],
}

# Hi-hat: velocity maps. Negative = roll
HH_PATTERNS = {
    'verse_a': [.90,.30,.65,.30, .85,.35,-.70,-.65, .90,.30,.65,.30, .85,.35,-.70,-.75],
    'verse_b': [.85,.35,.70,.28, .90,.40,-.65,-.70, .85,.35,.70,.28, .90,.40,-.72,-.80],
    'verse_c': [.90,.40,.72,.35, .92,.45,-.80,-.75, .90,.40,.72,.35, .92,.45,-.85,-.90],
    'verse_d': [.85,.35,.65,.40, .90,.50,-.85,-.80, .95,.50,.80,.50, -.90,-.92,-.95,-1.],
    'chorus_a':[1.,.42,.78,.42, .95,.50,-.90,-.85, 1.,.42,.78,.42, .95,.50,-.90,-.95],
    'chorus_b':[.95,.48,.80,.40, 1.,.55,-.88,-.92, .95,.48,.80,.40, 1.,.55,-.92,-.98],
    'chorus_c':[1.,.50,.82,.45, .98,.58,-.92,-.88, 1.,.50,.82,.45, .98,.58,-.95,-1.],
    'chorus_d':[.95,.45,.75,.50, 1.,.60,-.95,-.92, 1.,.60,.88,.60, -1.,-1.,-1.,-1.],
    'intro':   [.40, 0, .30, 0, .40, 0, .30, 0, .40, 0, .30, 0, .40, 0, .30, 0],
    'build':   [.60,.20,.50,.20, .65,.25,.50,.25, .70,.30,.60,.30, .80,.35,-.60,-.70],
    'drill_a': [.85,.70,.85,.70, .85,.70,-.85,-.85, .85,.70,.85,.70, .85,.70,-.85,-.90],
    'drill_b': [.90,.75,.90,.75, .90,.75,-.90,-.90, .90,.75,.90,.75, -.95,-.95,-.98,-1.],
}
HH_VERSE = ['verse_a','verse_b','verse_c','verse_d']
HH_CHORUS = ['chorus_a','chorus_b','chorus_c','chorus_d']
HH_DRILL = ['drill_a','drill_b','drill_a','drill_b']

# 808 pattern templates
BASS_PATTERNS = {
    'basic':   [1,0,0,0, 0,0,1,0, 0,0,1,0, 0,0,1,0],
    'verse':   [1,0,0,0, 0,0,1,0, 0,0,1,0, 0,0,0,0],
    'chorus':  [1,0,0,0, 0,0,1,0, 0,0,1,0, 0,1,1,0],
    'dense':   [1,0,0,1, 0,0,1,0, 1,0,1,0, 0,0,1,0],
    'sparse':  [1,0,0,0, 0,0,0,0, 0,0,1,0, 0,0,0,0],
    'drill':   [0,0,1,0, 0,0,0,1, 0,0,1,0, 0,1,0,0],
    'slide':   [1,0,0,0, 0,0,1,0, 0,0,1,0, 0,0,0,1],
}

# ── MELODY MOTIF TEMPLATES per mood ──
# Each motif: list of (step, scale_degree_offset) pairs for a 2-bar phrase
MELODY_MOTIFS = {
    'dark': [
        # Haunting: sparse with tension
        [(0,0),(4,2),(8,3),(10,2), (16,0),(20,-1),(24,0),(28,2)],
        [(0,0),(2,1),(6,3),(10,2), (16,4),(20,3),(24,2),(28,0)],
    ],
    'sad': [
        # Emotional: descending lines
        [(0,4),(4,3),(8,2),(12,1), (16,0),(20,2),(24,1),(28,0)],
        [(0,3),(2,4),(6,3),(10,2), (16,1),(18,2),(22,0),(26,-1)],
    ],
    'aggressive': [
        # Staccato, intense
        [(0,0),(2,0),(4,3),(6,3), (8,5),(12,3),(16,0),(18,0),(20,3),(22,5),(24,3),(28,0)],
        [(0,0),(4,5),(6,3),(8,0), (16,0),(20,5),(24,3),(28,0)],
    ],
    'melodic': [
        # Flowing, lyrical
        [(0,0),(2,2),(4,3),(6,4),(8,5),(12,4),(14,3), (16,4),(18,5),(20,4),(22,3),(24,2),(28,0)],
        [(0,0),(4,2),(6,4),(10,5),(14,4), (16,5),(20,4),(24,2),(28,0)],
    ],
    'drill': [
        # Dark, sliding patterns
        [(0,0),(6,3),(10,1),(14,0), (16,0),(22,3),(26,1),(30,0)],
        [(0,0),(4,1),(8,3),(12,1), (16,0),(20,3),(24,1),(28,0)],
    ],
}

# ── ARRANGEMENT MAPS ──
# Simplified: verse is SPARSE (less is more), chorus is FULL, bridge is STRIPPED
ARRANGEMENT = {
    'intro': {
        'kick': [False,False,False,False,True,True,True,True],
        'snare':[False]*8,
        'clap': [False]*8,
        'hihat':[False,False,True,True,True,True,True,True],
        'openhat':[False]*8,
        'perc': [False]*8,
        'melody':[False,False,False,True,True,True,True,True],
        'counter':[False]*8, 'arp':[False]*8,
        'pad':[False,False,True,True,True,True,True,True],
        'chords':[False]*8,
        'bass': [False,False,False,False,False,True,True,True],
    },
    'verse': {
        # SIMPLIFIED: no counter, no arp, no pad — just core elements
        'kick':True,'snare':True,'clap':False,'hihat':True,'openhat':True,
        'perc':False,'melody':True,'counter':False,'arp':False,
        'pad':False,'chords':True,'bass':True,
    },
    'chorus': {
        # FULL: everything plays — maximum impact
        'kick':True,'snare':True,'clap':True,'hihat':True,'openhat':True,
        'perc':True,'melody':True,'counter':True,'arp':True,
        'pad':True,'chords':True,'bass':True,
    },
    'bridge': {
        # STRIPPED: melody + harmony only, no drums — total rupture
        'kick':False,'snare':False,'clap':False,'hihat':False,'openhat':False,
        'perc':False,'melody':True,'counter':False,'arp':True,
        'pad':True,'chords':True,'bass':True,
    },
    'drop': {
        'kick':True,'snare':True,'clap':True,'hihat':True,'openhat':True,
        'perc':True,'melody':True,'counter':True,'arp':True,
        'pad':True,'chords':True,'bass':True,
    },
    'outro': {
        'kick':True,'snare':True,'clap':False,'hihat':True,'openhat':False,
        'perc':False,'melody':True,'counter':False,'arp':False,
        'pad':True,'chords':False,'bass':True,
    },
}

# Energy per section — controls density, NOT just volume
SEC_ENERGY = {'intro':.25, 'verse':.55, 'chorus':1.0, 'bridge':.30, 'drop':1.0, 'outro':.30}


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
            if 0 <= n <= 127: ns.append(n)
    return sorted(set(ns))

def load_sample(fp):
    with wave.open(fp, 'r') as wf:
        frames = wf.readframes(wf.getnframes())
        sw, ch, sr = wf.getsampwidth(), wf.getnchannels(), wf.getframerate()
    if sw == 1: d = np.frombuffer(frames, np.uint8).astype(np.float32) / 128. - 1.
    elif sw == 2: d = np.frombuffer(frames, np.int16).astype(np.float32) / 32768.
    elif sw == 3:
        raw = np.frombuffer(frames, np.uint8); n = len(raw) // 3; d = np.zeros(n, np.float32)
        for i in range(n):
            v = int(raw[i*3]) | (int(raw[i*3+1]) << 8) | (int(raw[i*3+2]) << 16)
            if v >= 0x800000: v -= 0x1000000
            d[i] = v / 8388608.
    else: d = np.frombuffer(frames, np.int32).astype(np.float32) / 2147483648.
    if ch == 2: d = d.reshape(-1, 2).mean(axis=1)
    if sr != SAMPLE_RATE: d = signal.resample(d, int(len(d) * SAMPLE_RATE / sr)).astype(np.float32)
    return d

def pitch_sample(s, semi):
    if abs(semi) < .01: return s.copy()
    r = 2. ** (semi / 12.); nl = max(1, int(len(s) / r))
    return signal.resample(s, nl).astype(np.float32)

def soft_clip(x, drive=2.0):
    """Warm saturation for 808."""
    return np.tanh(x * drive) / np.tanh(drive)


class TrapBeatEngine:
    def __init__(self):
        self.sr = SAMPLE_RATE
        self.samples = {}
        self.multi_samples = {}

    def load_user_samples(self, sample_dir):
        self.samples = {}
        self.multi_samples = {}
        import glob as _glob
        for name in ['kick','snare','clap','hihat','openhat','perc','bass808','fx',
                      'melody','counter_melody','arp','pad','chords']:
            variants = []
            for fp in sorted(_glob.glob(os.path.join(sample_dir, f'{name}_*.wav'))):
                try: variants.append(load_sample(fp))
                except: pass
            p = os.path.join(sample_dir, f'{name}.wav')
            if os.path.exists(p) and not variants:
                try: variants.append(load_sample(p))
                except: pass
            if variants:
                self.samples[name] = variants[0]
                self.multi_samples[name] = variants

    def _gs(self, name):
        if name in self.multi_samples:
            return self.multi_samples[name][np.random.randint(0, len(self.multi_samples[name]))]
        if name in self.samples: return self.samples[name]
        if name in SAMPLE_REQUIRED: return None
        return self._fb(name)

    def _has_sample(self, name):
        return name in self.samples

    def _loop_sample(self, sample, total_samples):
        if len(sample) == 0: return np.zeros(total_samples, np.float32)
        if len(sample) >= total_samples: return sample[:total_samples].copy()
        reps = (total_samples // len(sample)) + 1
        looped = np.tile(sample, reps)[:total_samples]
        fade = min(int(.01 * self.sr), len(sample) // 4)
        if fade > 0:
            for i in range(reps - 1):
                pos = (i + 1) * len(sample)
                if pos + fade < total_samples and pos - fade >= 0:
                    looped[pos-fade:pos] *= np.linspace(1, 0, fade)
                    looped[pos:pos+fade] *= np.linspace(0, 1, fade)
        return looped

    # ── FALLBACK SOUNDS (used only when no user sample) ──
    def _fb(self, name):
        sr = self.sr
        if name == 'kick':
            n = int(sr*.35); t = np.linspace(0,.35,n)
            f = 160*np.exp(-t*12)+38; s = np.sin(2*np.pi*np.cumsum(f)/sr)*np.exp(-t*7)
            cn = min(int(.004*sr),n); s[:cn] += np.random.randn(cn)*np.exp(-np.linspace(0,6,cn))*.25
            return (s*.9).astype(np.float32)
        if name == 'snare':
            n = int(sr*.22); t = np.linspace(0,.22,n)
            ns = np.random.randn(n)*np.exp(-t*18); tn = np.sin(2*np.pi*180*t)*np.exp(-t*25)
            s = ns*.65+tn*.35
            try: b,a = signal.butter(3,[150/(sr/2),9000/(sr/2)],'band'); s = signal.lfilter(b,a,s)
            except: pass
            return (s*.8).astype(np.float32)
        if name == 'clap':
            n = int(sr*.18); s = np.zeros(n, np.float32)
            for off in [0,.008,.015,.02]:
                st = int(off*sr); rem = n-st
                if rem > 0: s[st:] += np.random.randn(rem)*np.exp(-np.linspace(0,15,rem))*.5
            try: b,a = signal.butter(3,[500/(sr/2),4000/(sr/2)],'band'); s = signal.lfilter(b,a,s)
            except: pass
            return (s*.7).astype(np.float32)
        if name == 'hihat':
            n = int(sr*.06); t = np.linspace(0,.06,n); s = np.random.randn(n)*np.exp(-t*70)
            try: b,a = signal.butter(3,6000/(sr/2),'high'); s = signal.lfilter(b,a,s)
            except: pass
            return (s*.35).astype(np.float32)
        if name == 'openhat':
            n = int(sr*.25); t = np.linspace(0,.25,n); s = np.random.randn(n)*np.exp(-t*12)
            try: b,a = signal.butter(3,5000/(sr/2),'high'); s = signal.lfilter(b,a,s)
            except: pass
            return (s*.3).astype(np.float32)
        if name == 'perc':
            n = int(sr*.1); t = np.linspace(0,.1,n)
            s = np.sin(2*np.pi*800*t)*np.exp(-t*40)+np.random.randn(n)*np.exp(-t*50)*.3
            return (s*.5).astype(np.float32)
        if name == 'bass808':
            n = int(sr*1.2); t = np.linspace(0,1.2,n); f = midi_to_freq(36)
            pe = 1.+.6*np.exp(-t*25); s = np.sin(2*np.pi*np.cumsum(f*pe)/sr)
            s = soft_clip(s, 2.5) * np.exp(-t*.6)
            return (s*.88).astype(np.float32)
        if name == 'fx':
            n = int(sr*.5); return (np.random.randn(n)*np.linspace(0,1,n)*.3).astype(np.float32)
        return np.zeros(int(.1*sr), np.float32)

    # ── STRUCTURE with BRIDGE ──
    def build_structure(self, dur, bpm, mood=None):
        spb = 4 * 60. / bpm
        tb = max(int(dur / spb), 8)
        if tb <= 16:
            sec = [('intro',2),('verse',4),('chorus',6),('outro',4)]
        elif tb <= 24:
            sec = [('intro',4),('verse',8),('chorus',8),('outro',4)]
        elif tb <= 40:
            sec = [('intro',4),('verse',8),('chorus',8),('verse',8),('chorus',8),('outro',4)]
        elif tb <= 56:
            sec = [('intro',4),('verse',8),('chorus',8),('verse',8),('bridge',4),('chorus',8),('outro',4)]
        else:
            sec = [('intro',8),('verse',8),('chorus',8),('verse',8),('bridge',4),
                   ('chorus',8),('verse',8),('chorus',8),('outro',8)]
        # Adjust to match total bars
        al = sum(b for _,b in sec)
        if al < tb:
            d = tb - al
            for i,(n,b) in enumerate(sec):
                if n == 'verse': sec[i] = (n, b + d); break
        elif al > tb:
            d = al - tb
            for i in range(len(sec)-2, 0, -1):
                n,b = sec[i]; r = min(d, b - 2)
                if r > 0: sec[i] = (n, b - r); d -= r
                if d <= 0: break
        return sec

    # ── ARRANGEMENT ──
    def _should_play(self, element, sec, bar, total_bars):
        cfg = ARRANGEMENT.get(sec, {})
        val = cfg.get(element, True)
        if isinstance(val, list):
            return val[min(bar, len(val)-1)]
        if sec == 'outro':
            progress = bar / max(total_bars, 1)
            fade_order = {'perc':.3,'arp':.3,'counter':.3,'openhat':.4,'clap':.5,'kick':.65,'snare':.75,'bass':.8}
            threshold = fade_order.get(element)
            if threshold and progress > threshold: return False
        if sec == 'bridge':
            # Bridge: stripped down — only melody, harmony, light hats, bass
            return val
        return val

    # ── HUMANIZED PLACEMENT (ORGANIC POCKET FEEL) ──
    def _place_human(self, samp, pat, sd, tot, humanize_ms=0, swing=0.12, pocket='center'):
        """Place samples with organic humanization.
        pocket: 'push' (ahead of beat), 'lay' (behind beat), 'center' (on beat)
        """
        a = np.zeros(tot, np.float32)
        # Pocket offset in ms: push=-2ms, lay=+3ms, center=0
        pocket_ms = {'push': -2.0, 'lay': 3.0, 'center': 0.0}.get(pocket, 0.0)
        # Build a velocity curve: natural breathing pattern over 4 bars (64 steps)
        vel_curve = np.array([1.0 + .06 * np.sin(2 * np.pi * i / 64) for i in range(max(len(pat), 1))])

        for s in range(len(pat)):
            v = pat[s]
            if v <= 0:
                continue
            pos = int(s * sd * self.sr)
            # Swing: off-beats pushed forward
            if swing > 0 and s % 2 == 1:
                pos += int(swing * sd * self.sr)
            # Pocket feel: consistent instrument offset
            pos += int(pocket_ms * self.sr / 1000)
            # Humanize: non-uniform — bigger variations on weaker beats
            if humanize_ms > 0:
                beat_strength = 1.0 if s % 4 == 0 else (0.7 if s % 2 == 0 else 0.4)
                max_drift = humanize_ms * (1.5 - beat_strength)
                pos = max(0, pos + int(np.random.uniform(-max_drift, max_drift) * self.sr / 1000))
            if pos >= tot:
                break
            # Organic velocity: curve + small random
            vel_var = vel_curve[s % len(vel_curve)] + np.random.uniform(-.03, .03)
            buf = samp * v * vel_var
            end = min(pos + len(buf), tot)
            a[pos:end] += buf[:end - pos]
        return a

    # ── HI-HAT WITH ROLLS (ORGANIC GROOVE) ──
    def _place_hh_pro(self, samp, pat, sd, tot, swing=0.12):
        a = np.zeros(tot, np.float32)
        # Organic velocity wave: makes hats "breathe"
        breath = np.array([1.0 + .08 * np.sin(2 * np.pi * i / 32 + .3) for i in range(max(len(pat), 1))])
        for s in range(len(pat)):
            v = pat[s]
            if v == 0:
                continue
            base_pos = int(s * sd * self.sr)
            if swing > 0 and s % 2 == 1:
                base_pos += int(swing * sd * self.sr)
            # Organic timing: slightly different drift per beat position
            drift_range = 2.0 if s % 4 == 0 else 4.0  # Downbeats more precise
            pos = max(0, base_pos + int(np.random.uniform(-drift_range, drift_range) * self.sr / 1000))
            if pos >= tot:
                break
            vel_var = breath[s % len(breath)] + np.random.uniform(-.04, .04)
            if v > 0:
                buf = samp * v * vel_var
                end = min(pos + len(buf), tot)
                a[pos:end] += buf[:end - pos]
            else:
                rv = abs(v)
                if rv > .9:
                    roll_count = 4
                elif rv > .7:
                    roll_count = 3
                else:
                    roll_count = 2
                rd = sd / roll_count
                for r in range(roll_count):
                    rp = pos + int(r * rd * self.sr)
                    # Crescendo rolls: build toward the end
                    vv = rv * (.25 + .75 * (r / max(roll_count - 1, 1))) * vel_var
                    buf = samp * vv
                    end = min(rp + len(buf), tot)
                    if rp < tot:
                        a[rp:end] += buf[:end - rp]
        return a

    # ── 808 WITH GLIDES ──
    def _place_808_pro(self, samp, notes, sd, tot):
        a = np.zeros(tot, np.float32)
        prev_note = 0
        slide_ms = 50
        for s in range(len(notes)):
            note = notes[s]
            if note <= 0: prev_note = 0; continue
            pos = int(s * sd * self.sr)
            if pos >= tot: break
            max_dur = int(2 * 4 * sd * self.sr)
            for f in range(s + 1, len(notes)):
                if notes[f] > 0: max_dur = int((f - s) * sd * self.sr); break
            semi = note - 36
            do_slide = (prev_note > 0 and prev_note != note and abs(prev_note - note) <= 7)
            if do_slide:
                slide_n = min(int(slide_ms * self.sr / 1000), max_dur // 3)
                body_n = max_dur - slide_n
                prev_freq, cur_freq = midi_to_freq(prev_note), midi_to_freq(note)
                slide_freqs = np.linspace(prev_freq, cur_freq, max(slide_n,1))
                phase = 2 * np.pi * np.cumsum(slide_freqs) / self.sr
                slide_audio = np.sin(phase).astype(np.float32)
                t_s = np.arange(slide_n, dtype=np.float32) / self.sr
                slide_audio = soft_clip(slide_audio, 2.5) * np.exp(-t_s * .5)
                body = pitch_sample(samp, semi)[:body_n]
                # Apply saturation to body too
                body = soft_clip(body, 1.8)
                xf = min(int(.005 * self.sr), slide_n, len(body))
                if xf > 0 and len(slide_audio) >= xf and len(body) >= xf:
                    slide_audio[-xf:] *= np.linspace(1, 0, xf)
                    body[:xf] *= np.linspace(0, 1, xf)
                buf = np.concatenate([slide_audio, body])[:max_dur]
            else:
                buf = pitch_sample(samp, semi)[:max_dur]
                buf = soft_clip(buf, 1.8)
            fn = min(int(.015 * self.sr), len(buf))
            if fn > 0 and len(buf) > fn: buf[-fn:] *= np.linspace(1, 0, fn)
            end = min(pos + len(buf), tot)
            a[pos:end] += buf[:end - pos]
            prev_note = note
        return a

    # ── KICK PATTERNS (mood-aware) ──
    def _kick_p(self, mood_cfg, sec, bars):
        total = bars * 16; p = np.zeros(total, np.float32)
        mood_density = mood_cfg['drum_density']
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('kick', sec, bar, bars): continue
            if sec == 'intro':
                pat = KICK_PATTERNS['sparse']; vel = .5
            elif sec == 'verse':
                cycle = bar % 4
                if cycle < 2: pat = KICK_PATTERNS['basic']; vel = .85
                elif cycle == 2: pat = KICK_PATTERNS['bounce']; vel = .88
                else: pat = KICK_PATTERNS['sparse']; vel = .75
            elif sec in ('chorus', 'drop'):
                cycle = bar % 4
                if cycle < 2: pat = KICK_PATTERNS['dense']; vel = 1.0
                elif cycle == 2: pat = KICK_PATTERNS['syncopated']; vel = .95
                else: pat = KICK_PATTERNS['fill'] if np.random.random() < .3 else KICK_PATTERNS['dense']; vel = .92
            elif sec == 'bridge':
                pat = KICK_PATTERNS['half']; vel = .5
            elif sec == 'outro':
                pat = KICK_PATTERNS['basic']; vel = max(.3, .7 * (1 - bar/max(bars,1)))
            else:
                pat = KICK_PATTERNS['basic']; vel = .8
            # Mood density: randomly mute some hits in less dense moods
            for s in range(16):
                if pat[s] and (mood_density >= .7 or np.random.random() < mood_density + .2):
                    p[off+s] = float(pat[s]) * vel * (1 + np.random.uniform(-.03,.03))
        return p

    # ── SNARE PATTERNS ──
    def _snare_p(self, mood_cfg, sec, bars):
        total = bars * 16; p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('snare', sec, bar, bars): continue
            if sec == 'verse':
                p[off+4] = .88 + np.random.uniform(-.03,.03)
                p[off+12] = .90 + np.random.uniform(-.03,.03)
                if bar % 2 == 1: p[off+11] = .32 + np.random.uniform(-.05,.05)
                # Pre-chorus build
                if bar >= bars - 2:
                    intensity = .4 + .3 * ((bar - (bars-2)) / 2)
                    p[off+10] = intensity * .5; p[off+11] = intensity * .6
                    if bar == bars-1:
                        p[off+13] = intensity * .5; p[off+14] = intensity * .6; p[off+15] = intensity * .7
            elif sec in ('chorus','drop'):
                p[off+4] = .98 + np.random.uniform(-.02,.02)
                p[off+12] = 1.0
                p[off+11] = .38 + np.random.uniform(-.05,.05)
                if (bar+1) % 4 == 0:
                    p[off+13] = .50; p[off+14] = .62; p[off+15] = .75
            elif sec == 'intro':
                p[off+4] = .45; p[off+12] = .45
            elif sec == 'bridge':
                pass  # No snare in bridge
            elif sec == 'outro':
                fade = max(.3, 1.0 - bar/max(bars,1) * .7)
                p[off+4] = .60 * fade; p[off+12] = .60 * fade
        return p

    # ── CLAP ──
    def _clap_p(self, mood_cfg, sec, bars):
        total = bars * 16; p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('clap', sec, bar, bars): continue
            if sec in ('chorus','drop'): vel = 1.0
            elif sec == 'verse': vel = .6
            else: vel = .45
            p[off+4] = vel; p[off+12] = vel
        return p

    # ── HI-HAT (mood-aware intensity) ──
    def _hh_p(self, mood_cfg, sec, bars, mood_name='dark'):
        total = bars * 16; p = np.zeros(total, np.float32)
        intensity = mood_cfg['hat_intensity']
        is_drill = mood_name == 'drill'
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('hihat', sec, bar, bars): continue
            if sec == 'intro':
                pat_key = 'intro' if bar < 2 else 'build'
            elif sec in ('chorus','drop'):
                pat_key = (HH_DRILL if is_drill else HH_CHORUS)[bar % 4]
            elif sec == 'bridge':
                pat_key = 'intro'
            elif sec == 'outro':
                pat_key = HH_VERSE[bar % 4]
                fade = 1.0 - (bar / max(bars,1)) * .6
                pat = HH_PATTERNS[pat_key]
                for s in range(16):
                    val = pat[s] * fade * intensity
                    p[off+s] = val if abs(val) > .12 else 0
                continue
            else:
                pat_key = (HH_DRILL if is_drill else HH_VERSE)[bar % 4]
            pat = HH_PATTERNS[pat_key]
            for s in range(16):
                p[off+s] = pat[s] * intensity
        return p

    # ── OPEN HAT ──
    def _oh_p(self, mood_cfg, sec, bars):
        total = bars * 16; p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('openhat', sec, bar, bars): continue
            if sec in ('chorus','drop'): p[off+7] = .85; p[off+15] = .85
            elif sec == 'verse': p[off+7] = .7; p[off+15] = .7
            elif sec == 'outro':
                fade = max(.3, 1.0 - bar/max(bars,1))
                p[off+7] = .6*fade; p[off+15] = .6*fade
        return p

    # ── PERCUSSION ──
    def _perc_p(self, mood_cfg, sec, bars):
        total = bars * 16; p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('perc', sec, bar, bars): continue
            if sec in ('chorus','drop'):
                p[off+5] = .8; p[off+13] = .8
                if bar % 2 == 0: p[off+10] = .5
            elif sec == 'verse':
                p[off+5] = .65; p[off+13] = .65
        return p

    # ── 808 BASS NOTES (mood-aware, kick interaction) ──
    def _bass_notes(self, root, sc, mood_cfg, mood_name, sec, bars, kick_pat=None, ai_bass=None):
        total = bars * 16; ns = np.zeros(total, np.int32)
        br = root - 24
        ivs = SCALES.get(sc, SCALES['minor'])
        prog = mood_cfg['prog_options'][0]
        bass_density = mood_cfg['bass_density']
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('bass', sec, bar, bars): continue
            if sec == 'intro' and bar < 3: continue
            pi = (bar // 2) % len(prog)
            chord_root = br + ivs[prog[pi] % len(ivs)]
            next_pi = ((bar // 2) + 1) % len(prog)
            neighbor = br + ivs[prog[next_pi] % len(ivs)]
            if ai_bass is not None:
                for s in range(16):
                    deg = ai_bass[s % len(ai_bass)]
                    if deg >= 0: ns[off+s] = br + ivs[deg % len(ivs)]
            else:
                # Select pattern based on section
                if sec in ('chorus','drop'):
                    pat_name = 'drill' if mood_name == 'drill' else 'chorus'
                elif sec == 'verse':
                    pat_name = 'drill' if mood_name == 'drill' else 'verse'
                elif sec == 'bridge':
                    pat_name = 'sparse'
                else:
                    pat_name = 'sparse'
                bp = BASS_PATTERNS[pat_name]
                for s in range(16):
                    if bp[s]:
                        # Density gate
                        if np.random.random() < bass_density + .2:
                            ns[off+s] = chord_root
                # Slide on phrase boundaries
                if bar % 4 == 3 and sec != 'bridge':
                    last_hit = 0
                    for s in range(15, -1, -1):
                        if ns[off+s] > 0: last_hit = s; break
                    if last_hit > 0: ns[off+last_hit] = neighbor
        return ns

    # ── MELODY — SIGNATURE MOTIF SYSTEM ──
    def _build_signature_motif(self, sn, mood_name, mood_cfg):
        """Create a 4-8 note signature motif that defines the beat's identity."""
        mid = len(sn) // 2
        motifs = MELODY_MOTIFS.get(mood_name, MELODY_MOTIFS['dark'])
        template = motifs[np.random.randint(0, len(motifs))]

        # Extract core notes from template (the "hook")
        core = []
        for step, deg in template:
            idx = max(0, min(mid + deg, len(sn) - 1))
            core.append(sn[idx])
        # Keep only 4-6 unique notes for a memorable motif
        seen = []
        sig = []
        for n in core:
            if n not in seen:
                sig.append(n)
                seen.append(n)
            if len(sig) >= 6:
                break
        if len(sig) < 3:
            for i in range(-1, 3):
                idx = max(0, min(mid + i, len(sn) - 1))
                if sn[idx] not in sig:
                    sig.append(sn[idx])
        return sig

    def _evolve_motif(self, sig, sn, transform):
        """Transform signature motif for different sections."""
        if transform == 'octave_up':
            return [n + 12 if n + 12 <= 127 else n for n in sig]
        if transform == 'invert':
            pivot = sig[0] if sig else 60
            return [pivot - (n - pivot) for n in sig]
        if transform == 'simplify':
            return sig[:3]  # Just first 3 notes
        if transform == 'extend':
            ext = list(sig)
            for n in sig[:3]:
                neighbor = n + 2 if n + 2 in sn else n - 2
                if neighbor in sn:
                    ext.append(neighbor)
            return ext
        if transform == 'transpose_up':
            return [sn[min(sn.index(n) + 2, len(sn) - 1)] if n in sn else n for n in sig]
        return sig

    def _melody_notes(self, root, sc, mood_cfg, mood_name, sec, bars, ai_mel=None, signature=None, signature_mode=False):
        total = bars * 16
        ns = np.zeros(total, np.int32)
        oct = mood_cfg['oct']
        mr = root + (oct - 4) * 12
        sn = scale_notes(mr, sc, 2)
        if not sn:
            return ns, signature
        ivs = SCALES.get(sc, SCALES['minor'])
        mel_density = mood_cfg['mel_density']

        # Build or reuse signature motif
        if signature is None:
            signature = self._build_signature_motif(sn, mood_name, mood_cfg)

        if ai_mel is not None:
            phrase = []
            for deg in ai_mel:
                if deg >= 0:
                    phrase.append(mr + ivs[deg % len(ivs)])
                else:
                    phrase.append(0)
            while len(phrase) < 32:
                phrase.append(0)
        else:
            # Build phrase from signature motif per section
            phrase = [0] * 32
            if sec == 'verse':
                sig = signature
            elif sec in ('chorus', 'drop'):
                sig = self._evolve_motif(signature, sn, 'octave_up')
            elif sec == 'bridge':
                sig = self._evolve_motif(signature, sn, 'invert')
            elif sec == 'intro':
                sig = self._evolve_motif(signature, sn, 'simplify')
            elif sec == 'outro':
                sig = self._evolve_motif(signature, sn, 'simplify')
            else:
                sig = signature

            # Place signature notes as the hook
            motifs = MELODY_MOTIFS.get(mood_name, MELODY_MOTIFS['dark'])
            template = motifs[np.random.randint(0, len(motifs))]
            for i, (step, _) in enumerate(template):
                if step < 32 and i < len(sig):
                    phrase[step] = sig[i % len(sig)]

            # Signature mode: reinforce hook — echo core 3 notes at phrase end
            if signature_mode and len(sig) >= 3:
                hook_core = sig[:3]
                for j, note in enumerate(hook_core):
                    pos = 16 + j * 2
                    if pos < 32:
                        phrase[pos] = note

            # Add passing tones (subtle, not excessive)
            for i in range(1, 31):
                if phrase[i] == 0 and phrase[i - 1] > 0 and phrase[i + 1] > 0:
                    if np.random.random() < .30:
                        prev_idx = sn.index(phrase[i - 1]) if phrase[i - 1] in sn else len(sn) // 2
                        next_idx = sn.index(phrase[i + 1]) if phrase[i + 1] in sn else prev_idx
                        mid_idx = (prev_idx + next_idx) // 2
                        phrase[i] = sn[max(0, min(mid_idx, len(sn) - 1))]
            # Anticipation: shift some notes 1 step earlier
            for i in range(31, 1, -1):
                if phrase[i] > 0 and phrase[i - 1] == 0 and np.random.random() < .18:
                    phrase[i - 1] = phrase[i]
                    phrase[i] = 0

            # Signature mode: grace notes (quick neighbor before main notes)
            if signature_mode:
                for i in range(1, 32):
                    if phrase[i] > 0 and phrase[i - 1] == 0 and np.random.random() < .18:
                        idx = sn.index(phrase[i]) if phrase[i] in sn else len(sn) // 2
                        grace_idx = idx - 1 if idx > 0 else idx + 1
                        phrase[i - 1] = sn[max(0, min(grace_idx, len(sn) - 1))]

        # Tile across bars with DEEP variations per section
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('melody', sec, bar, bars):
                continue

            if sec == 'intro':
                # Sparse: only signature notes on strong beats, building
                density_factor = min(1.0, (bar + 1) / max(bars, 1))
                for s in range(16):
                    src = (bar % 2) * 16 + s
                    note = phrase[src % len(phrase)]
                    if note > 0 and (s % 4 == 0 or (s % 2 == 0 and np.random.random() < density_factor * .4)):
                        ns[off + s] = note
                continue

            if sec == 'outro':
                keep_prob = max(.15, 1.0 - bar / max(bars, 1))
                for s in range(16):
                    src = (bar % 2) * 16 + s
                    note = phrase[src % len(phrase)]
                    if note > 0 and (s % 4 == 0 or np.random.random() < keep_prob):
                        ns[off + s] = note
                continue

            if sec == 'bridge':
                # Half-time feel: only on beats 0, 4, 8, 12
                for s in range(16):
                    if s % 4 == 0:
                        src = (bar % 2) * 16 + s
                        if phrase[src % len(phrase)] > 0:
                            ns[off + s] = phrase[src % len(phrase)]
                continue

            # Verse / Chorus / Drop: 2-bar cycle
            for s in range(16):
                src = (bar % 2) * 16 + s
                ns[off + s] = phrase[src % len(phrase)]

            # DEEP VARIATIONS (not just shift up/down)
            if ai_mel is None:
                # Every 4 bars: melodic development
                cycle = bar % 8
                if cycle == 2 or cycle == 3:
                    # Transpose up: brighter
                    for s in range(16):
                        if ns[off + s] > 0 and ns[off + s] in sn:
                            idx = sn.index(ns[off + s])
                            ns[off + s] = sn[min(idx + 1, len(sn) - 1)]
                elif cycle == 6 or cycle == 7:
                    # Rhythmic variation: shift note placement
                    for s in range(15, 0, -1):
                        if ns[off + s] == 0 and ns[off + s - 1] > 0 and np.random.random() < .3:
                            ns[off + s] = ns[off + s - 1]
                            ns[off + s - 1] = 0

                # Chorus: denser, more ornaments
                if sec in ('chorus', 'drop'):
                    for s in range(16):
                        if ns[off + s] == 0 and s % 2 == 0 and np.random.random() < mel_density * .5:
                            ns[off + s] = signature[np.random.randint(0, len(signature))] if signature else 0

                # CONTROLLED BREAK: 1 bar per 8 — musical surprise
                if signature_mode and bar % 8 == 5 and sec in ('verse', 'chorus'):
                    break_type = np.random.choice(['silence', 'sparse', 'hook'])
                    if break_type == 'silence':
                        for s in range(16):
                            ns[off + s] = 0
                    elif break_type == 'sparse':
                        for s in range(16):
                            if s % 4 != 0:
                                ns[off + s] = 0
                    elif break_type == 'hook' and len(signature) >= 3:
                        for s in range(16):
                            ns[off + s] = 0
                        for j in range(min(3, len(signature))):
                            ns[off + j * 4] = signature[j]

                # Last bar of section: tension note (leading tone)
                if bar == bars - 1 and sec in ('verse', 'chorus'):
                    for s in [14, 15]:
                        if ns[off + s] == 0:
                            ns[off + s] = sn[min(len(sn) // 2 + 3, len(sn) - 1)]

        return ns, signature

    # ── COUNTER MELODY ──
    def _counter_notes(self, root, sc, mood_cfg, mood_name, sec, bars):
        """Generate counter melody: offset from main melody, simpler pattern."""
        total = bars * 16; ns = np.zeros(total, np.int32)
        if sec not in ('chorus','drop','bridge'): return ns
        mr = root + (mood_cfg['oct'] - 4) * 12 + 12  # One octave up
        sn = scale_notes(mr, sc, 1)
        if not sn: return ns
        mid = len(sn) // 2
        for bar in range(bars):
            off = bar * 16
            # Sparse: hit every 4 steps
            for s in [0, 4, 8, 12]:
                if np.random.random() < .5:
                    idx = max(0, min(mid + np.random.randint(-2, 3), len(sn)-1))
                    ns[off+s] = sn[idx]
        return ns

    # ── CHORD NOTES ──
    def _chord_notes(self, root, sc, mood_cfg, sec, bars, ai_prog=None):
        prog = ai_prog if ai_prog else mood_cfg['prog_options'][0]
        ivs = SCALES.get(sc, SCALES['minor']); cr = root + 12; out = []
        for bar in range(bars):
            if not self._should_play('chords', sec, bar, bars):
                out.append([]); continue
            pi = (bar // 2) % len(prog); dg = prog[pi]
            rn = cr + ivs[dg % len(ivs)]
            tn = cr + ivs[(dg + 2) % len(ivs)]
            fn = cr + ivs[(dg + 4) % len(ivs)]
            if tn <= rn: tn += 12
            if fn <= tn: fn += 12
            out.append([rn, tn, fn])
        return out

    # ── SYNTHESIS ──
    def _synth_tone(self, freq, dur, timbre='dark_bell', vel=.5):
        n = int(self.sr * dur)
        if n <= 0: return np.zeros(1, np.float32)
        t = np.linspace(0, dur, n, endpoint=False)
        tb = TIMBRES.get(timbre, TIMBRES['dark_bell'])
        w = np.zeros(n, np.float32)
        for h, amp in tb['h']:
            if freq * h < self.sr / 2:
                w += np.sin(2*np.pi*freq*h*t).astype(np.float32) * amp
        pk = np.max(np.abs(w))
        if pk > 0: w /= pk
        env = np.ones(n, np.float32) * tb['s']
        an = min(int(tb['a']*self.sr), n-1)
        dn = min(int(tb['d']*self.sr), n-an-1)
        rn = min(int(tb['r']*self.sr), n-1)
        if an > 0: env[:an] = np.linspace(0,1,an)
        if dn > 0 and an+dn < n: env[an:an+dn] = np.linspace(1,tb['s'],dn)
        if rn > 0: env[-rn:] = np.linspace(tb['s'],0,rn)
        return w * env * vel

    def _render_melody(self, notes, sd, tot, timbre, vel=.5):
        a = np.zeros(tot, np.float32); nd = sd * 3
        for s in range(len(notes)):
            note = notes[s]
            if note <= 0: continue
            pos = int(s * sd * self.sr)
            if pos >= tot: break
            tone = self._synth_tone(midi_to_freq(note), nd, timbre, vel)
            end = min(pos + len(tone), tot)
            a[pos:end] += tone[:end - pos]
        return a

    def _render_chords(self, chords, spb_sec, tot, timbre='warm_lead'):
        a = np.zeros(tot, np.float32); cd = spb_sec * 2
        for bar, chord in enumerate(chords):
            if not chord or bar % 2 != 0: continue
            pos = int(bar * spb_sec * self.sr)
            if pos >= tot: break
            for note in chord:
                tone = self._synth_tone(midi_to_freq(note), cd, timbre, .28)
                end = min(pos + len(tone), tot)
                a[pos:end] += tone[:end - pos]
        return a

    def _render_pad(self, root, dur_sec, tot):
        t = np.linspace(0, dur_sec, tot, endpoint=False); f = midi_to_freq(root)
        pad = np.zeros(tot, np.float32)
        for h in [1,2,3]: pad += np.sin(2*np.pi*f*h*t/2).astype(np.float32)/(h*2)
        pad *= (.5+.5*np.sin(2*np.pi*.1*t)).astype(np.float32)
        atk = min(int(2.*self.sr), tot-1); rel = min(int(2.*self.sr), tot-1)
        if atk > 0: pad[:atk] *= np.linspace(0,1,atk)
        if rel > 0: pad[-rel:] *= np.linspace(1,0,rel)
        return pad * .15

    # ── TRANSITIONS ──
    def _render_transitions(self, structure, tot, spb_sec, sd, impact_mode=False):
        a = np.zeros(tot, np.float32)
        silence_mask = np.ones(tot, np.float32)
        bar_offset = 0
        fx = self._gs('fx')
        has_fx = fx is not None
        has_any_drums = any(name in self.samples for name in SAMPLE_REQUIRED)

        silence_bars = 2 if impact_mode else 1
        impact_vol = .7 if impact_mode else .5

        for i, (sec_type, bars) in enumerate(structure):
            sec_start = int(bar_offset * spb_sec * self.sr)

            if sec_type in ('chorus', 'drop') and i > 0:
                # ── REAL DROP: true silence before chorus ──
                silence_dur = int(silence_bars * spb_sec * self.sr)
                silence_start = max(0, sec_start - silence_dur)
                if silence_start < tot and sec_start <= tot:
                    silence_mask[silence_start:min(sec_start, tot)] = 0.0
                    # Tiny build noise at the end of silence
                    build_n = min(int(.3 * self.sr), sec_start - silence_start)
                    if build_n > 0 and has_any_drums:
                        t_b = np.linspace(0, 1, build_n)
                        build = np.random.randn(build_n).astype(np.float32) * (t_b ** 3) * .10
                        try:
                            b, coeff = signal.butter(2, 4000 / (self.sr / 2), 'high')
                            build = signal.lfilter(b, coeff, build).astype(np.float32)
                        except Exception:
                            pass
                        bs = sec_start - build_n
                        if 0 <= bs and bs + build_n <= tot:
                            a[bs:bs + build_n] += build

                # ── IMPACT at chorus start ──
                if sec_start < tot and has_any_drums:
                    imp_dur = int(.25 * self.sr)
                    t_imp = np.linspace(0, .25, imp_dur)
                    boom = np.sin(2 * np.pi * 40 * t_imp) * np.exp(-t_imp * 10) * impact_vol
                    burst = np.random.randn(imp_dur) * np.exp(-t_imp * 20) * impact_vol * .4
                    impact = (boom + burst).astype(np.float32)
                    end = min(sec_start + imp_dur, tot)
                    a[sec_start:end] += impact[:end - sec_start]

                # ── RISER before silence (impact mode) ──
                if has_any_drums and impact_mode:
                    riser_dur = int(3 * spb_sec * self.sr)
                    riser_start = max(0, silence_start - riser_dur)
                    actual = silence_start - riser_start
                    if actual > 0:
                        t = np.linspace(0, 1, actual)
                        riser = np.random.randn(actual).astype(np.float32) * (t ** 2) * .18
                        try:
                            b, coeff = signal.butter(2, 3000 / (self.sr / 2), 'high')
                            riser = signal.lfilter(b, coeff, riser).astype(np.float32)
                        except Exception:
                            pass
                        end = min(riser_start + actual, tot)
                        a[riser_start:end] += riser[:end - riser_start]

            # Reverse crash at verse/bridge starts
            if i > 0 and sec_type in ('verse', 'bridge') and has_any_drums:
                crash_dur = int(spb_sec * self.sr * .5)
                crash_start = max(0, sec_start - crash_dur)
                if crash_dur > 0 and crash_start < tot:
                    t_c = np.linspace(0, 1, crash_dur)
                    crash = np.random.randn(crash_dur).astype(np.float32)
                    try:
                        b, coeff = signal.butter(2, 5000 / (self.sr / 2), 'high')
                        crash = signal.lfilter(b, coeff, crash).astype(np.float32)
                    except Exception:
                        pass
                    crash *= (t_c ** 1.5) * .08
                    end = min(crash_start + crash_dur, tot)
                    a[crash_start:end] += crash[:end - crash_start]

            # FX sample at boundary
            if i > 0 and sec_start < tot and has_fx:
                end = min(sec_start + len(fx), tot)
                a[sec_start:end] += fx[:end - sec_start] * .30

            bar_offset += bars
        return a, silence_mask

    def _build_melody_mask(self, structure, tot, spb_sec, impact_mode=False):
        """Melody dropout in verse for drums-only moments."""
        mask = np.ones(tot, np.float32)
        if not impact_mode:
            return mask
        bar_offset = 0
        for sec_type, bars in structure:
            sec_start = int(bar_offset * spb_sec * self.sr)
            if sec_type == 'verse' and bars >= 6:
                dropout_bar = bars // 2
                ds = sec_start + int(dropout_bar * spb_sec * self.sr)
                de = min(ds + int(2 * spb_sec * self.sr), tot)
                if ds < tot:
                    fade = min(int(.1 * SAMPLE_RATE), (de - ds) // 4)
                    if fade > 0 and ds + fade < tot:
                        mask[ds:ds + fade] = np.linspace(1, 0, fade)
                    if ds + fade < de - fade:
                        mask[ds + fade:de - fade] = 0.0
                    if fade > 0 and de - fade < tot and de <= tot:
                        mask[de - fade:de] = np.linspace(0, 1, fade)
            bar_offset += bars
        return mask

    # ── AUTO-MIX ──
    def _auto_mix(self, stems, master, tot):
        """Apply basic mastering: 808 saturation, hat stereo hint, snare presence."""
        # 808 saturation (already applied in _place_808_pro via soft_clip)
        # Hi-hat presence boost
        if np.any(stems['drums']):
            try:
                b, a = signal.butter(2, 8000/(self.sr/2), 'high')
                hi_freq = signal.lfilter(b, a, stems['drums'])
                stems['drums'] = stems['drums'] + hi_freq.astype(np.float32) * .08
            except: pass
        # Bass: slight low-pass to clean up
        if np.any(stems['bass']):
            try:
                b, a = signal.butter(3, 200/(self.sr/2), 'low')
                stems['bass'] = signal.lfilter(b, a, stems['bass']).astype(np.float32)
            except: pass
        # Final limiter on master
        pk = np.max(np.abs(master))
        if pk > 0: master = master / pk * .92
        # Soft-clip the master for warmth
        master = soft_clip(master, 1.2)
        pk2 = np.max(np.abs(master))
        if pk2 > 0: master = master / pk2 * .92
        return stems, master

    # ── MIDI ──
    def generate_midi(self, bpm, all_patterns):
        try: from midiutil import MIDIFile
        except ImportError: return None
        step_beats = 0.25; track_count = 10
        midi = MIDIFile(track_count)
        drum_defs = [
            (0,'Kick',36),(1,'Snare',38),(2,'Clap',39),
            (3,'Hi-Hat',42),(4,'Open Hat',46),(5,'Percussion',37),
        ]
        drum_keys = ['kick','snare','clap','hihat','openhat','perc']
        for (track,name,gm_note), key in zip(drum_defs, drum_keys):
            midi.addTrackName(track, 0, name); midi.addTempo(track, 0, bpm)
            pat = all_patterns.get(key, [])
            for step, vel in enumerate(pat):
                if abs(vel) < .01: continue
                if vel > 0:
                    midi.addNote(track, track, gm_note, step*step_beats, step_beats, int(min(127, vel*127)))
                else:
                    rv = abs(vel)
                    for r in range(3):
                        v = int(min(127, rv*(.5+r*.2)*127))
                        midi.addNote(track, track, gm_note, step*step_beats+r*step_beats/3, step_beats/3, v)
        midi.addTrackName(6, 0, '808 Bass'); midi.addTempo(6, 0, bpm)
        bass = all_patterns.get('bass', [])
        for step, note in enumerate(bass):
            if not note or note <= 0: continue
            dur = 2 * step_beats
            for f in range(step+1, len(bass)):
                if bass[f] > 0: dur = (f-step)*step_beats; break
            midi.addNote(6, 6, int(note), step*step_beats, dur, 100)
        midi.addTrackName(7, 0, 'Melody'); midi.addTempo(7, 0, bpm)
        for step, note in enumerate(all_patterns.get('melody', [])):
            if note and note > 0: midi.addNote(7, 7, int(note), step*step_beats, 3*step_beats, 100)
        midi.addTrackName(8, 0, 'Counter Melody'); midi.addTempo(8, 0, bpm)
        for step, note in enumerate(all_patterns.get('counter', [])):
            if note and note > 0: midi.addNote(8, 8, int(note), step*step_beats, 3*step_beats, 85)
        midi.addTrackName(9, 0, 'Chords'); midi.addTempo(9, 0, bpm)
        for bar_idx, chord in enumerate(all_patterns.get('chords', [])):
            if not chord: continue
            time = bar_idx * 4
            for n in chord:
                if n > 0: midi.addNote(9, 9, int(n), time, 8, 90)
        return midi

    # ── FULL RENDER ──
    def render_full_beat(self, bpm, dur_sec, style, key_name, scale_name,
                         seed=None, ai_comp=None, pro_mode=False, mood=None,
                         impact_mode=False, signature_mode=False):
        if seed is not None: np.random.seed(seed)
        else: np.random.seed()

        # Resolve mood from style if not provided
        if not mood: mood = STYLE_TO_MOOD.get(style, 'dark')
        mood_cfg = MOOD_CONFIGS.get(mood, MOOD_CONFIGS['dark'])
        # Override scale if mood suggests it
        if not ai_comp:
            scale_name = mood_cfg.get('scale_pref', scale_name)

        root = note_to_midi(key_name, 4)
        spb = 4 * 60. / bpm; sd = 60. / bpm / 4
        structure = self.build_structure(dur_sec, bpm, mood)
        tb = sum(b for _, b in structure)
        td = tb * spb; tot = int(td * self.sr)
        stems = {k: np.zeros(tot, np.float32) for k in ['drums','melody','harmony','bass','fx']}
        bo = 0

        all_p = {k: [] for k in ['kick','snare','clap','hihat','openhat','perc','bass','melody','counter','chords']}

        ai_prog = ai_comp.get('progression') if ai_comp else None
        verse_mel = ai_comp.get('verse_melody') if ai_comp else None
        chorus_mel = ai_comp.get('chorus_melody') if ai_comp else None
        verse_bass = ai_comp.get('verse_bass') if ai_comp else None
        chorus_bass = ai_comp.get('chorus_bass') if ai_comp else None

        swing = mood_cfg['swing']
        humanize = mood_cfg['humanize']
        timbre = mood_cfg['timbre']

        s_kick = self._gs('kick'); s_snare = self._gs('snare')
        s_clap = self._gs('clap'); s_hihat = self._gs('hihat')
        s_openhat = self._gs('openhat'); s_perc = self._gs('perc')
        s_808 = self._gs('bass808')

        # Signature motif — persists across sections
        signature = None

        for sec_type, bars in structure:
            ss = int(bo * spb * self.sr); sn = int(bars * spb * self.sr)
            ai_mel = chorus_mel if sec_type in ('chorus','drop') else verse_mel
            ai_bas = chorus_bass if sec_type in ('chorus','drop') else verse_bass

            # Generate patterns
            kick_pat = self._kick_p(mood_cfg, sec_type, bars)
            snare_pat = self._snare_p(mood_cfg, sec_type, bars)
            clap_pat = self._clap_p(mood_cfg, sec_type, bars)
            hh_pat = self._hh_p(mood_cfg, sec_type, bars, mood)
            oh_pat = self._oh_p(mood_cfg, sec_type, bars)
            perc_pat = self._perc_p(mood_cfg, sec_type, bars)
            bass_n = self._bass_notes(root, scale_name, mood_cfg, mood, sec_type, bars, kick_pat, ai_bas)
            mel_n, signature = self._melody_notes(root, scale_name, mood_cfg, mood, sec_type, bars, ai_mel, signature, signature_mode)
            ctr_n = self._counter_notes(root, scale_name, mood_cfg, mood, sec_type, bars)
            chord_n = self._chord_notes(root, scale_name, mood_cfg, sec_type, bars, ai_prog)

            # Collect for MIDI
            all_p['kick'].extend(kick_pat.tolist())
            all_p['snare'].extend(snare_pat.tolist())
            all_p['clap'].extend(clap_pat.tolist())
            all_p['hihat'].extend(hh_pat.tolist())
            all_p['openhat'].extend(oh_pat.tolist())
            all_p['perc'].extend(perc_pat.tolist())
            all_p['bass'].extend(bass_n.tolist())
            all_p['melody'].extend(mel_n.tolist())
            all_p['counter'].extend(ctr_n.tolist())
            all_p['chords'].extend(chord_n)

            end = min(ss + sn, tot); al = end - ss

            # DRUMS — pocket feel: kick pushes, snare lays back
            kick_a = self._place_human(s_kick, kick_pat, sd, sn, humanize, swing, 'push') * MIX['kick'] if s_kick is not None else np.zeros(sn, np.float32)
            snare_a = self._place_human(s_snare, snare_pat, sd, sn, 1, swing, 'lay') * MIX['snare'] if s_snare is not None else np.zeros(sn, np.float32)
            clap_a = self._place_human(s_clap, clap_pat, sd, sn, 1, swing, 'lay') * MIX['clap'] if s_clap is not None else np.zeros(sn, np.float32)
            hh_a = self._place_hh_pro(s_hihat, hh_pat, sd, sn, swing) * MIX['hihat'] if s_hihat is not None else np.zeros(sn, np.float32)
            oh_a = self._place_human(s_openhat, oh_pat, sd, sn, 0, swing) * MIX['openhat'] if s_openhat is not None else np.zeros(sn, np.float32)
            perc_a = self._place_human(s_perc, perc_pat, sd, sn, 4, swing) * MIX['perc'] if s_perc is not None else np.zeros(sn, np.float32)
            stems['drums'][ss:end] += (kick_a + snare_a + clap_a + hh_a + oh_a + perc_a)[:al]

            # BASS
            if s_808 is not None:
                bass_a = self._place_808_pro(s_808, bass_n, sd, sn) * MIX['bass808']
            else:
                bass_a = np.zeros(sn, np.float32)
            stems['bass'][ss:end] += bass_a[:al]

            # MELODY
            if self._has_sample('melody'):
                mel_audio = self._loop_sample(self.samples['melody'], sn) * MIX['melody']
            else:
                mel_audio = self._render_melody(mel_n, sd, sn, timbre, .5) * MIX['melody']

            if self._has_sample('counter_melody'):
                ctr_audio = self._loop_sample(self.samples['counter_melody'], sn) * MIX['counter']
                if sec_type not in ('chorus','drop','bridge') and not pro_mode: ctr_audio *= 0
            else:
                if sec_type in ('chorus','drop','bridge') or (pro_mode and sec_type == 'verse'):
                    ctr_audio = self._render_melody(ctr_n, sd, sn, timbre, .25) * MIX['counter']
                    if sec_type == 'verse': ctr_audio *= .5
                else:
                    ctr_audio = np.zeros(sn, np.float32)
            stems['melody'][ss:end] += (mel_audio[:al] + ctr_audio[:al])

            # HARMONY
            if self._has_sample('arp'):
                arp_audio = self._loop_sample(self.samples['arp'], sn) * MIX['arp']
                if sec_type not in ('chorus','drop','bridge') and not pro_mode: arp_audio *= 0
            else: arp_audio = np.zeros(sn, np.float32)
            if self._has_sample('chords'):
                chords_audio = self._loop_sample(self.samples['chords'], sn) * MIX['chords']
            else:
                chords_audio = self._render_chords(chord_n, spb, sn, 'warm_lead') * MIX['chords']
            if self._has_sample('pad'):
                pad_audio = self._loop_sample(self.samples['pad'], sn) * MIX['pad']
            else:
                pad_audio = self._render_pad(root, bars * spb, sn) * MIX['pad']
                if sec_type == 'intro': pad_audio *= np.linspace(0, 1, sn)
            stems['harmony'][ss:end] += (chords_audio[:al] + pad_audio[:al] + arp_audio[:al])
            bo += bars

        # TRANSITIONS
        fx_audio, silence_mask = self._render_transitions(structure, tot, spb, sd, impact_mode)
        melody_mask = self._build_melody_mask(structure, tot, spb, impact_mode)
        stems['fx'] = fx_audio

        # Apply melody mask (drums-only moments in impact mode)
        stems['melody'] *= melody_mask[:len(stems['melody'])]
        stems['harmony'] *= melody_mask[:len(stems['harmony'])]

        # MASTER MIX
        master = np.zeros(tot, np.float32)
        sm = {'drums': .85, 'melody': .7, 'harmony': .5, 'bass': .9, 'fx': .4}
        for name, audio in stems.items():
            master += audio * sm.get(name, .5)
        master *= silence_mask

        # AUTO-MIX
        stems, master = self._auto_mix(stems, master, tot)

        # Normalize stems
        for name in stems:
            p = np.max(np.abs(stems[name]))
            if p > 0: stems[name] = stems[name] / p * .9

        loaded = [n for n in SAMPLE_REQUIRED if n in self.samples]
        info = {
            'bpm': bpm, 'key': f"{key_name} {scale_name.replace('_',' ')}",
            'style': style.replace('_',' '), 'mood': mood,
            'duration_seconds': round(td, 1),
            'structure': [(s, b) for s, b in structure], 'total_bars': tb,
            'seed': seed, 'ai_enhanced': ai_comp is not None,
            'loaded_samples': loaded,
            'has_signature': signature is not None and len(signature) > 0,
            'impact_mode': impact_mode,
            'signature_mode': signature_mode,
            'midi_tracks': ['Kick','Snare','Clap','Hi-Hat','Open Hat','Percussion',
                            '808 Bass','Melody','Counter Melody','Chords'],
        }
        info['score'] = self.score_beat(master, stems)
        midi_data = self.generate_midi(bpm, all_p)
        return master, stems, structure, info, midi_data

    # ── ADVANCED SCORING (9 sub-scores) ──
    def score_beat(self, master, stems):
        total = max(len(master), 1)

        # 1. Density: how much audio is active
        active = np.sum(np.abs(master) > .005) / total
        density = min(100, int(active * 120))

        # 2. Energy: dynamic range across 8 sections
        n_chunks = 8
        cs = total // max(n_chunks, 1)
        rms_chunks = [float(np.sqrt(np.mean(master[i*cs:(i+1)*cs]**2))) for i in range(n_chunks)]
        if rms_chunks and max(rms_chunks) > 0:
            energy = min(100, int((max(rms_chunks) - min(rms_chunks)) / max(rms_chunks) * 200))
        else:
            energy = 0

        # 3. Balance: stem volume distribution
        stem_rms = [float(np.sqrt(np.mean(a**2))) for a in stems.values() if np.any(a)]
        if stem_rms and np.mean(stem_rms) > 0:
            balance = max(0, min(100, int((1.0 - np.std(stem_rms) / np.mean(stem_rms)) * 100)))
        else:
            balance = 50

        # 4. Groove: fine amplitude variation (musical dynamics)
        fine_cs = max(1, total // 100)
        fine_rms = [float(np.sqrt(np.mean(master[i*fine_cs:(i+1)*fine_cs]**2)))
                    for i in range(min(100, total // max(fine_cs, 1)))]
        if fine_rms and np.mean(fine_rms) > 0:
            groove = min(100, int(np.std(fine_rms) / np.mean(fine_rms) * 150))
        else:
            groove = 0

        # 5. Variety: how different consecutive sections are
        if len(rms_chunks) >= 4:
            chunk_diffs = [abs(rms_chunks[i] - rms_chunks[i+1]) for i in range(len(rms_chunks)-1)]
            variety = min(100, int(np.mean(chunk_diffs) / max(np.mean(rms_chunks), .001) * 300))
        else:
            variety = 50

        # 6. Bounce: kick/808 interaction (drums vs bass correlation)
        drums_rms = float(np.sqrt(np.mean(stems.get('drums', np.zeros(1))**2)))
        bass_rms = float(np.sqrt(np.mean(stems.get('bass', np.zeros(1))**2)))
        if drums_rms > 0 and bass_rms > 0:
            bounce = min(100, int((drums_rms + bass_rms) / max(drums_rms, bass_rms) * 70))
        elif drums_rms > 0 or bass_rms > 0:
            bounce = 40
        else:
            bounce = 20

        # 7. Musicality: melody presence and activity
        mel_rms = float(np.sqrt(np.mean(stems.get('melody', np.zeros(1))**2)))
        harm_rms = float(np.sqrt(np.mean(stems.get('harmony', np.zeros(1))**2)))
        if mel_rms > 0:
            mel_activity = np.sum(np.abs(stems['melody']) > .01) / total
            musicality = min(100, int(mel_activity * 150 + (30 if harm_rms > .001 else 0)))
        else:
            musicality = 20

        # 8. Structure: energy progression (should rise then fall)
        if len(rms_chunks) >= 4:
            first_half = np.mean(rms_chunks[:len(rms_chunks)//2])
            second_half = np.mean(rms_chunks[len(rms_chunks)//2:])
            mid_peak = max(rms_chunks[len(rms_chunks)//3:2*len(rms_chunks)//3]) if len(rms_chunks) > 3 else 0
            avg = np.mean(rms_chunks)
            if avg > 0:
                has_arc = (mid_peak > first_half) and (mid_peak >= second_half * 0.8)
                structure_score = min(100, int(60 + (40 if has_arc else 0)))
            else:
                structure_score = 30
        else:
            structure_score = 50

        # 9. Credibility: combination of key trap elements present
        has_drums = drums_rms > .005
        has_bass = bass_rms > .005
        has_melody = mel_rms > .005
        has_variety = variety > 25
        has_groove = groove > 20
        cred_pts = sum([has_drums * 25, has_bass * 25, has_melody * 20, has_variety * 15, has_groove * 15])
        credibility = min(100, cred_pts)

        overall = int(
            density * .10 + energy * .12 + balance * .08 + groove * .15 +
            variety * .12 + bounce * .13 + musicality * .10 +
            structure_score * .10 + credibility * .10
        )

        return {
            'density': density, 'energy': energy, 'balance': balance,
            'groove': groove, 'variety': variety, 'bounce': bounce,
            'musicality': musicality, 'structure': structure_score,
            'credibility': credibility, 'overall': overall,
        }

    def check_layer_compatibility(self, stems):
        """Check how well layers work together. Returns compatibility score + details."""
        issues = []
        bonuses = []
        score = 70  # Start neutral

        drums = stems.get('drums', np.zeros(1))
        bass = stems.get('bass', np.zeros(1))
        melody = stems.get('melody', np.zeros(1))
        harmony = stems.get('harmony', np.zeros(1))
        total = max(len(drums), 1)
        chunk_n = 32
        cs = max(1, total // chunk_n)

        # 1. Kick + 808 rhythmic sync
        drums_rms = float(np.sqrt(np.mean(drums ** 2)))
        bass_rms = float(np.sqrt(np.mean(bass ** 2)))
        if drums_rms > .005 and bass_rms > .005:
            # Check temporal correlation: kick and 808 should fire at similar times
            d_env = np.array([float(np.max(np.abs(drums[i*cs:(i+1)*cs]))) for i in range(min(chunk_n, total//max(cs,1)))])
            b_env = np.array([float(np.max(np.abs(bass[i*cs:(i+1)*cs]))) for i in range(min(chunk_n, total//max(cs,1)))])
            if len(d_env) == len(b_env) and len(d_env) > 4:
                corr = float(np.corrcoef(d_env, b_env)[0, 1]) if np.std(d_env) > 0 and np.std(b_env) > 0 else 0
                if corr > .3:
                    bonuses.append("Kick/808 bien synchronises")
                    score += 8
                elif corr < -.1:
                    issues.append("Kick/808 desynchronises")
                    score -= 8

        # 2. Melody + Harmony: shouldn't both be loud at the same time creating mud
        mel_rms = float(np.sqrt(np.mean(melody ** 2)))
        harm_rms = float(np.sqrt(np.mean(harmony ** 2)))
        if mel_rms > .005 and harm_rms > .005:
            m_env = np.array([float(np.sqrt(np.mean(melody[i*cs:(i+1)*cs]**2))) for i in range(min(chunk_n, total//max(cs,1)))])
            h_env = np.array([float(np.sqrt(np.mean(harmony[i*cs:(i+1)*cs]**2))) for i in range(min(chunk_n, total//max(cs,1)))])
            if len(m_env) == len(h_env) and len(m_env) > 4:
                both_loud = sum(1 for m, h in zip(m_env, h_env) if m > .05 and h > .05)
                ratio = both_loud / max(len(m_env), 1)
                if ratio < .6:
                    bonuses.append("Melodie/Harmonie bien espaces")
                    score += 6
                elif ratio > .85:
                    issues.append("Melodie + Harmonie trop superposes")
                    score -= 5

        # 3. Energy progression: should have clear verse/chorus contrast
        master_approx = drums + bass + melody + harmony
        n_sec = 4
        sec_cs = max(1, total // n_sec)
        sec_rms = [float(np.sqrt(np.mean(master_approx[i*sec_cs:(i+1)*sec_cs]**2))) for i in range(min(n_sec, total//max(sec_cs,1)))]
        if len(sec_rms) >= 3 and max(sec_rms) > 0:
            contrast = (max(sec_rms) - min(sec_rms)) / max(sec_rms)
            if contrast > .3:
                bonuses.append("Bonne progression d'energie")
                score += 8
            elif contrast < .1:
                issues.append("Pas assez de contraste entre sections")
                score -= 6

        # 4. Not too empty, not too overloaded
        active_stems = sum(1 for s in stems.values() if float(np.sqrt(np.mean(s**2))) > .005)
        if active_stems >= 3:
            bonuses.append(f"{active_stems} couches actives")
            score += 4
        elif active_stems <= 1:
            issues.append("Trop peu de couches actives")
            score -= 10

        # 5. FX: transitions present
        fx = stems.get('fx', np.zeros(1))
        fx_rms = float(np.sqrt(np.mean(fx ** 2)))
        if fx_rms > .001:
            bonuses.append("Transitions FX presentes")
            score += 4

        score = max(0, min(100, score))
        return {
            'compatibility': score,
            'issues': issues,
            'bonuses': bonuses,
        }

    def quality_gate(self, score_dict, compat_dict):
        """Determine if a beat passes the quality filter. Returns (pass, reasons)."""
        overall = score_dict.get('overall', 0)
        compat = compat_dict.get('compatibility', 0)
        reasons = []

        if overall < 45:
            reasons.append(f"Score global trop bas ({overall}/100)")
        if score_dict.get('groove', 0) < 20:
            reasons.append("Pas de groove")
        if score_dict.get('variety', 0) < 15:
            reasons.append("Trop repetitif")
        if score_dict.get('energy', 0) < 15:
            reasons.append("Pas d'evolution d'energie")
        if score_dict.get('credibility', 0) < 25:
            reasons.append("Pas assez d'elements trap")
        if compat < 40:
            reasons.append(f"Incompatibilite entre couches ({compat}/100)")

        passed = len(reasons) == 0
        return passed, reasons

    def taste_score(self, master, stems, score_dict):
        """Advanced 'taste' scoring — penalizes mediocrity, rewards distinctiveness."""
        total = max(len(master), 1)
        taste = 50  # Start neutral
        reasons = []

        # 1. Penalize overloaded beats (too many stems too loud)
        loud_stems = sum(1 for a in stems.values() if float(np.sqrt(np.mean(a**2))) > .08)
        if loud_stems >= 5:
            taste -= 10
            reasons.append("Trop charge")
        elif loud_stems <= 2:
            taste += 5
            reasons.append("Epure")

        # 2. Penalize monotony (low variety = predictable)
        if score_dict.get('variety', 0) < 25:
            taste -= 15
            reasons.append("Trop previsible")
        elif score_dict.get('variety', 0) > 60:
            taste += 10
            reasons.append("Bonne evolution")

        # 3. Reward strong moments (high energy contrast)
        n_chunks = 8
        cs = max(1, total // n_chunks)
        rms_chunks = [float(np.sqrt(np.mean(master[i*cs:(i+1)*cs]**2))) for i in range(n_chunks)]
        if rms_chunks and max(rms_chunks) > 0:
            contrast = (max(rms_chunks) - min(rms_chunks)) / max(rms_chunks)
            has_silence = any(r < .005 for r in rms_chunks)
            if contrast > .5 or has_silence:
                taste += 15
                reasons.append("Moments forts")
            elif contrast < .15:
                taste -= 12
                reasons.append("Pas de moment fort")

        # 4. Penalize weak groove
        if score_dict.get('groove', 0) < 30:
            taste -= 10
            reasons.append("Groove faible")
        elif score_dict.get('groove', 0) > 60:
            taste += 8
            reasons.append("Bon groove")

        # 5. Reward musical identity (high musicality = distinctive melody)
        if score_dict.get('musicality', 0) > 70:
            taste += 10
            reasons.append("Identite melodique forte")
        elif score_dict.get('musicality', 0) < 30:
            taste -= 8
            reasons.append("Melodie generique")

        # 6. Penalize bad bounce (kick/808 not working together)
        if score_dict.get('bounce', 0) < 25:
            taste -= 8
            reasons.append("Bounce faible")

        # 7. Reward good structure (arc narratif)
        if score_dict.get('structure', 0) >= 80:
            taste += 8
            reasons.append("Bonne structure")

        taste = max(0, min(100, taste))
        return taste, reasons

    def elite_quality_gate(self, score_dict, compat_dict, taste, threshold=60):
        """Strict quality gate for ELITE mode."""
        overall = score_dict.get('overall', 0)
        compat = compat_dict.get('compatibility', 0)
        reasons = []

        if overall < threshold:
            reasons.append(f"Score {overall} < {threshold}")
        if taste < 50:
            reasons.append(f"Taste {taste} < 50")
        if score_dict.get('groove', 0) < 30:
            reasons.append("Groove insuffisant")
        if score_dict.get('variety', 0) < 20:
            reasons.append("Trop repetitif")
        if score_dict.get('energy', 0) < 25:
            reasons.append("Pas d'evolution")
        if compat < 50:
            reasons.append(f"Compatibilite {compat} < 50")

        return len(reasons) == 0, reasons

    def save_wav(self, audio, fp):
        d = np.clip(audio * 32767, -32768, 32767).astype(np.int16)
        with wave.open(fp, 'w') as wf:
            wf.setnchannels(1); wf.setsampwidth(2)
            wf.setframerate(self.sr); wf.writeframes(d.tobytes())

    def get_waveform(self, audio, pts=200):
        cs = max(1, len(audio) // pts); wf = []
        for i in range(pts):
            s = i*cs; e = min(s+cs, len(audio))
            wf.append(float(np.max(np.abs(audio[s:e]))) if s < len(audio) else 0.)
        return wf
