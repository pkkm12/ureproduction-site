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
    'dark_bell':  {'h': [(1,.7),(2,.3),(3,.15),(5,.05)], 'a':.005,'d':.3,'s':.3,'r':.2},
    'piano':      {'h': [(1,.6),(2,.3),(3,.2),(4,.1),(5,.08),(6,.05)], 'a':.01,'d':.2,'s':.5,'r':.3},
    'warm_lead':  {'h': [(1,.8),(2,.15),(3,.05)], 'a':.02,'d':.1,'s':.6,'r':.15},
    'harsh_lead': {'h': [(1,.5),(3,.3),(5,.15),(7,.05)], 'a':.002,'d':.1,'s':.4,'r':.1},
}
STYLE_CONFIGS = {
    'dark_trap':       {'timbre':'dark_bell', 'oct':5,'prog':[0,5,3,6]},
    'melodic_trap':    {'timbre':'warm_lead', 'oct':5,'prog':[0,6,3,5]},
    'aggressive_trap': {'timbre':'harsh_lead','oct':4,'prog':[0,3,5,6]},
    'sad_piano_trap':  {'timbre':'piano',     'oct':5,'prog':[0,5,3,6]},
    'drill':           {'timbre':'dark_bell', 'oct':4,'prog':[0,5,1,6]},
    'trap_classic':    {'timbre':'warm_lead', 'oct':5,'prog':[0,3,5,6]},
}
MIX = {
    'kick':.92,'snare':.88,'clap':.72,'hihat':.44,'openhat':.36,
    'perc':.46,'bass808':.90,'fx':.38,'melody':.52,
    'counter':.32,'chords':.32,'arp':.24,'pad':.22,
}

# Tracks that require user samples — NO auto-generated sound
SAMPLE_REQUIRED = {'kick','snare','clap','hihat','openhat','perc','bass808','fx'}

# ── FIXED PATTERNS (16 steps = 1 bar) ──
# Kick: core 0,6,10,14 + variations
KICK_A = [1,0,0,0, 0,0,1,0, 0,0,1,0, 0,0,1,0]      # base
KICK_B = [1,0,0,1, 0,0,1,0, 0,0,1,0, 0,0,1,0]      # +3
KICK_C = [1,0,0,0, 0,0,1,1, 0,0,1,0, 0,0,1,0]      # +7
KICK_D = [1,0,0,1, 0,0,1,1, 0,0,1,1, 0,0,1,0]      # chorus dense
KICK_FILL = [1,0,1,0, 1,0,1,0, 1,0,1,0, 1,0,1,0]   # fill
KICK_REST = [1,0,0,0, 0,0,0,0, 0,0,1,0, 0,0,0,0]   # breathing bar

# Snare: 4 and 12 always
SNARE_STD  = [0,0,0,0, 1,0,0,0, 0,0,0,0, 1,0,0,0]
SNARE_VEL  = [0,0,0,0,.95,0,0,0, 0,0,0,0,.95,0,0,0]
SNARE_GHOST= [0,0,0,0,.95,0,0,0, 0,0,0,.35,1.,0,0,0]  # ghost on 11
SNARE_ROLL = [0,0,0,0,1.,0,0,0, 0,0,.5,.55,1.,0,.6,.7] # fill

# Hi-hat velocity maps: 4 BAR PHRASE (each bar different)
# positive=hit at velocity, negative=roll at velocity
HH_V1 = [.92,.30,.65,.30, .85,.35,-.70,-.65, .90,.30,.65,.30, .85,.35,-.70,-.75]
HH_V2 = [.85,.35,.70,.28, .90,.40,-.65,-.70, .85,.35,.70,.28, .90,.40,-.72,-.80]
HH_V3 = [.90,.40,.72,.35, .92,.45,-.80,-.75, .90,.40,.72,.35, .92,.45,-.85,-.90]
HH_V4 = [.85,.35,.65,.40, .90,.50,-.85,-.80, .95,.50,.80,.50, -.90,-.92,-.95,-1.]
HH_VERSE_PHRASE = [HH_V1, HH_V2, HH_V3, HH_V4]

HH_C1 = [1.,.42,.78,.42, .95,.50,-.90,-.85, 1.,.42,.78,.42, .95,.50,-.90,-.95]
HH_C2 = [.95,.48,.80,.40, 1.,.55,-.88,-.92, .95,.48,.80,.40, 1.,.55,-.92,-.98]
HH_C3 = [1.,.50,.82,.45, .98,.58,-.92,-.88, 1.,.50,.82,.45, .98,.58,-.95,-1.]
HH_C4 = [.95,.45,.75,.50, 1.,.60,-.95,-.92, 1.,.60,.88,.60, -1.,-1.,-1.,-1.]
HH_CHORUS_PHRASE = [HH_C1, HH_C2, HH_C3, HH_C4]

HH_INTRO = [.40, 0, .30, 0, .40, 0, .30, 0, .40, 0, .30, 0, .40, 0, .30, 0]
HH_BUILD = [.60,.20,.50,.20, .65,.25,.50,.25, .70,.30,.60,.30, .80,.35,-.60,-.70]

# Open hat: 7 and 15
OH_STD = [0,0,0,0, 0,0,0,.75, 0,0,0,0, 0,0,0,.75]

# Perc: 5 and 13
PERC_STD = [0,0,0,0, 0,.65,0,0, 0,0,0,0, 0,.65,0,0]
PERC_CHR = [0,0,0,0, 0,.8,0,0,  0,0,.5,0, 0,.8,0,0]

# 808: 0,6,10,14
BASS_A = [1,0,0,0, 0,0,1,0, 0,0,1,0, 0,0,1,0]
BASS_B = [1,0,0,0, 0,0,1,0, 0,0,1,0, 0,0,0,1]  # variation last note

# ── ARRANGEMENT: which elements play per section ──
# True = plays, False = silent
ARRANGEMENT = {
    'intro': {
        'kick': [False,False,False,True,True,True,True,True],
        'snare':[False,False,False,False,True,True,True,True],
        'clap': [False,False,False,False,False,True,True,True],
        'hihat':[False,True,True,True,True,True,True,True],
        'openhat':[False,False,False,False,False,False,True,True],
        'perc': [False,False,False,False,False,False,True,True],
        'melody':[False,False,True,True,True,True,True,True],
        'counter':[False]*8, 'arp':[False]*8, 'pad':[False,True,True,True,True,True,True,True],
        'chords':[False,False,True,True,True,True,True,True],
    },
    'verse': {'kick':True,'snare':True,'clap':True,'hihat':True,'openhat':True,
              'perc':True,'melody':True,'counter':False,'arp':False,
              'pad':True,'chords':True},
    'chorus':{'kick':True,'snare':True,'clap':True,'hihat':True,'openhat':True,
              'perc':True,'melody':True,'counter':True,'arp':True,
              'pad':True,'chords':True},
    'outro': {'kick':True,'snare':True,'clap':True,'hihat':True,'openhat':True,
              'perc':True,'melody':True,'counter':False,'arp':False,
              'pad':True,'chords':True},
}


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


class TrapBeatEngine:
    def __init__(self):
        self.sr = SAMPLE_RATE
        self.samples = {}

    def load_user_samples(self, sample_dir):
        self.samples = {}
        self.multi_samples = {}  # name -> [sample_array, ...]
        for name in ['kick','snare','clap','hihat','openhat','perc','bass808','fx',
                      'melody','counter_melody','arp','pad','chords']:
            # Load all numbered variants
            variants = []
            import glob as _glob
            for fp in sorted(_glob.glob(os.path.join(sample_dir, f'{name}_*.wav'))):
                try: variants.append(load_sample(fp))
                except: pass
            # Also check single file
            p = os.path.join(sample_dir, f'{name}.wav')
            if os.path.exists(p) and not variants:
                try: variants.append(load_sample(p))
                except: pass
            if variants:
                self.samples[name] = variants[0]  # primary
                self.multi_samples[name] = variants

    def _gs(self, name):
        """Get user sample. Returns None for drum/bass if not imported.
        For multi-samples, randomly picks one variant."""
        if name in self.multi_samples:
            variants = self.multi_samples[name]
            return variants[np.random.randint(0, len(variants))]
        if name in self.samples:
            return self.samples[name]
        if name in SAMPLE_REQUIRED:
            return None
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

    # ── FALLBACK SOUNDS ──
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
            s = np.tanh(s*2.)/np.tanh(2.)*np.exp(-t*.6)
            return (s*.88).astype(np.float32)
        if name == 'fx':
            n = int(sr*.5); return (np.random.randn(n)*np.linspace(0,1,n)*.3).astype(np.float32)
        return np.zeros(int(.1*sr), np.float32)

    # ── STRUCTURE ──
    def build_structure(self, dur, bpm):
        spb = 4*60./bpm; tb = max(int(dur/spb), 8)
        if tb <= 16: sec = [('intro',2),('verse',5),('chorus',5),('outro',4)]
        elif tb <= 32: sec = [('intro',4),('verse',8),('chorus',8),('verse',8),('outro',4)]
        elif tb <= 64: sec = [('intro',4),('verse',12),('chorus',8),('verse',12),('chorus',8),('outro',4)]
        else:
            i_b,o_b = 8,8; body = tb-i_b-o_b; vb = body//4; cb = body//4
            sec = [('intro',i_b),('verse',vb+body-4*(body//4)),('chorus',cb),
                   ('verse',vb),('chorus',cb),('outro',o_b)]
        al = sum(b for _,b in sec)
        if al < tb:
            d = tb-al
            for i,(n,b) in enumerate(sec):
                if n == 'verse': sec[i] = (n,b+d); break
        elif al > tb:
            d = al-tb
            for i in range(len(sec)-2,0,-1):
                n,b = sec[i]; r = min(d,b-2)
                if r > 0: sec[i] = (n,b-r); d -= r
                if d <= 0: break
        return sec

    # ── ARRANGEMENT CHECK ──
    def _should_play(self, element, sec, bar, total_bars):
        cfg = ARRANGEMENT.get(sec, {})
        val = cfg.get(element, True)
        if isinstance(val, list):
            idx = min(bar, len(val)-1)
            return val[idx]
        if sec == 'outro':
            # Progressive removal in outro
            progress = bar / max(total_bars, 1)
            if element == 'perc' and progress > .4: return False
            if element == 'openhat' and progress > .5: return False
            if element == 'clap' and progress > .6: return False
            if element == 'kick' and progress > .7: return False
            if element == 'snare' and progress > .8: return False
            if element in ['counter','arp'] and progress > .3: return False
        return val

    # ── HUMANIZED PLACEMENT WITH SWING ──
    def _place_human(self, samp, pat, sd, tot, humanize_ms=0, swing=0.12):
        """Place sample with velocity, timing humanization, and swing groove.
        swing: 0.0-0.3, delays odd-numbered 1/16th steps for groove feel."""
        a = np.zeros(tot, np.float32)
        for s in range(len(pat)):
            v = pat[s]
            if v <= 0: continue
            pos = int(s * sd * self.sr)
            # Swing: consistently delay off-beat steps
            if swing > 0 and s % 2 == 1:
                pos += int(swing * sd * self.sr)
            # Humanize: small random timing offset
            if humanize_ms > 0:
                offset = int(np.random.uniform(-humanize_ms, humanize_ms) * self.sr / 1000)
                pos = max(0, pos + offset)
            if pos >= tot: break
            # Velocity micro-variation: ±5% for human feel
            vel_var = 1.0 + np.random.uniform(-.05, .05)
            buf = samp * v * vel_var
            end = min(pos + len(buf), tot)
            a[pos:end] += buf[:end - pos]
        return a

    # ── HI-HAT WITH VARIED ROLLS + SWING ──
    def _place_hh_pro(self, samp, pat, sd, tot, swing=0.12):
        """Place hi-hat with swing, varied roll types, and velocity micro-variation."""
        a = np.zeros(tot, np.float32)
        for s in range(len(pat)):
            v = pat[s]
            if v == 0: continue
            base_pos = int(s * sd * self.sr)
            # Swing on off-beats
            if swing > 0 and s % 2 == 1:
                base_pos += int(swing * sd * self.sr)
            # Humanize: +/- 3ms
            offset = int(np.random.uniform(-3, 3) * self.sr / 1000)
            pos = max(0, base_pos + offset)
            if pos >= tot: break
            # Velocity micro-variation
            vel_var = 1.0 + np.random.uniform(-.06, .06)

            if v > 0:
                buf = samp * v * vel_var
                end = min(pos + len(buf), tot)
                a[pos:end] += buf[:end - pos]
            else:
                # Roll: pick roll type based on velocity intensity
                rv = abs(v)
                if rv > .9:
                    roll_count = 4   # fast roll for high intensity
                elif rv > .7:
                    roll_count = 3   # triplet
                else:
                    roll_count = 2   # double
                rd = sd / roll_count
                for r in range(roll_count):
                    rp = pos + int(r * rd * self.sr)
                    # Crescendo through the roll
                    vv = rv * (.35 + .65 * (r / max(roll_count - 1, 1))) * vel_var
                    buf = samp * vv
                    end = min(rp + len(buf), tot)
                    if rp < tot:
                        a[rp:end] += buf[:end - rp]
        return a

    # ── 808 WITH SLIDES ──
    def _place_808_pro(self, samp, notes, sd, tot):
        """Place 808 with pitch slides between consecutive different notes."""
        a = np.zeros(tot, np.float32)
        prev_note = 0
        slide_ms = 40  # 40ms slide

        for s in range(len(notes)):
            note = notes[s]
            if note <= 0:
                prev_note = 0
                continue
            pos = int(s * sd * self.sr)
            if pos >= tot: break

            # Duration until next note
            max_dur = int(2 * 4 * sd * self.sr)
            for f in range(s + 1, len(notes)):
                if notes[f] > 0:
                    max_dur = int((f - s) * sd * self.sr)
                    break

            semi = note - 36

            # Check if we should slide from previous note
            do_slide = (prev_note > 0 and prev_note != note and abs(prev_note - note) <= 5)

            if do_slide:
                slide_n = min(int(slide_ms * self.sr / 1000), max_dur // 3)
                body_n = max_dur - slide_n

                # Slide: continuous phase with pitch interpolation
                prev_freq = midi_to_freq(prev_note)
                cur_freq = midi_to_freq(note)
                slide_freqs = np.linspace(prev_freq, cur_freq, slide_n)
                t_s = np.arange(slide_n, dtype=np.float32) / self.sr
                phase = 2 * np.pi * np.cumsum(slide_freqs) / self.sr
                slide_audio = np.sin(phase).astype(np.float32)
                slide_audio = np.tanh(slide_audio * 2.) / np.tanh(2.) * .88
                slide_audio *= np.exp(-t_s * .6)

                # Body: pitched sample
                body = pitch_sample(samp, semi)[:body_n]
                # Crossfade join
                xf = min(int(.005 * self.sr), slide_n, len(body))
                if xf > 0 and len(slide_audio) >= xf and len(body) >= xf:
                    slide_audio[-xf:] *= np.linspace(1, 0, xf)
                    body[:xf] *= np.linspace(0, 1, xf)
                buf = np.concatenate([slide_audio, body])[:max_dur]
            else:
                buf = pitch_sample(samp, semi)[:max_dur]

            # Fade out end
            fn = min(int(.015 * self.sr), len(buf))
            if fn > 0 and len(buf) > fn:
                buf[-fn:] *= np.linspace(1, 0, fn)

            end = min(pos + len(buf), tot)
            a[pos:end] += buf[:end - pos]
            prev_note = note
        return a

    # ── KICK PATTERN ──
    def _kick_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('kick', sec, bar, bars):
                continue

            if sec == 'intro':
                pat = KICK_A; vel = .55
            elif sec == 'verse':
                # 4-bar cycle: A, A, B, REST (breathing bar)
                cycle = bar % 4
                if cycle < 2: pat = KICK_A; vel = .85
                elif cycle == 2: pat = KICK_B; vel = .88
                else: pat = KICK_REST; vel = .75  # breathing
            elif sec == 'chorus':
                cycle = bar % 4
                if cycle < 2: pat = KICK_D; vel = 1.0
                elif cycle == 2: pat = KICK_C; vel = .95
                else: pat = KICK_FILL; vel = .9
            elif sec == 'outro':
                pat = KICK_A; vel = .6 * (1 - bar / max(bars, 1) * .5)
            else:
                pat = KICK_A; vel = .8

            for s in range(16):
                if pat[s]:
                    p[off + s] = float(pat[s]) * vel
        return p

    # ── SNARE PATTERN (with pre-chorus build) ──
    def _snare_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('snare', sec, bar, bars):
                continue

            if sec == 'verse':
                # Standard snare on 4,12 + ghost on 11 every other bar
                p[off + 4] = .88 + np.random.uniform(-.03, .03)
                p[off + 12] = .90 + np.random.uniform(-.03, .03)
                if bar % 2 == 1:
                    p[off + 11] = .32 + np.random.uniform(-.05, .05)
                # Pre-chorus build: last 2 bars of verse get snare rolls
                if bar >= bars - 2:
                    intensity = .4 + .3 * ((bar - (bars - 2)) / 2)
                    p[off + 10] = intensity * .5
                    p[off + 11] = intensity * .6
                    if bar == bars - 1:
                        p[off + 13] = intensity * .5
                        p[off + 14] = intensity * .6
                        p[off + 15] = intensity * .7
            elif sec == 'chorus':
                # Full snare + ghost every bar + varied velocity
                p[off + 4] = .98 + np.random.uniform(-.02, .02)
                p[off + 12] = 1.0
                p[off + 11] = .38 + np.random.uniform(-.05, .05)
                # Roll at phrase end
                if (bar + 1) % 4 == 0:
                    p[off + 13] = .50
                    p[off + 14] = .62
                    p[off + 15] = .75
            elif sec == 'intro':
                p[off + 4] = .48
                p[off + 12] = .48
            elif sec == 'outro':
                fade = max(.3, 1.0 - bar / max(bars, 1) * .7)
                p[off + 4] = .60 * fade
                p[off + 12] = .60 * fade
        return p

    # ── CLAP PATTERN ──
    def _clap_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('clap', sec, bar, bars):
                continue
            vel = 1.0 if sec == 'chorus' else .65
            p[off + 4] = vel
            p[off + 12] = vel
        return p

    # ── HI-HAT PATTERN (4-bar phrase cycling) ──
    def _hh_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('hihat', sec, bar, bars):
                continue

            if sec == 'intro':
                if bar < 2:
                    pat = HH_INTRO
                else:
                    pat = HH_BUILD
            elif sec == 'chorus':
                pat = HH_CHORUS_PHRASE[bar % 4]
            elif sec == 'outro':
                pat = HH_VERSE_PHRASE[bar % 4]
                fade = 1.0 - (bar / max(bars, 1)) * .6
                for s in range(16):
                    val = pat[s] * fade
                    p[off + s] = val if abs(val) > .15 else 0
                continue
            else:
                pat = HH_VERSE_PHRASE[bar % 4]

            for s in range(16):
                p[off + s] = pat[s]
        return p

    # ── OPEN HAT ──
    def _oh_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('openhat', sec, bar, bars):
                continue
            if sec == 'chorus':
                p[off + 7] = .85; p[off + 15] = .85
            elif sec == 'verse':
                p[off + 7] = .7; p[off + 15] = .7
            elif sec == 'outro':
                fade = max(.3, 1.0 - bar / max(bars, 1))
                p[off + 7] = .6 * fade; p[off + 15] = .6 * fade
        return p

    # ── PERCUSSION ──
    def _perc_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('perc', sec, bar, bars):
                continue
            if sec == 'chorus':
                pat = PERC_CHR
                for s in range(16): p[off + s] = pat[s]
            elif sec == 'verse':
                pat = PERC_STD
                for s in range(16): p[off + s] = pat[s]
        return p

    # ── 808 BASS ──
    def _bass_notes(self, root, sc, style, sec, bars, ai_bass=None):
        total = bars * 16
        ns = np.zeros(total, np.int32)
        br = root - 24
        ivs = SCALES.get(sc, SCALES['minor'])
        prog = STYLE_CONFIGS.get(style, {}).get('prog', [0, 5, 3, 6])

        for bar in range(bars):
            off = bar * 16
            if sec == 'intro' and bar < 3:
                # Minimal bass in intro
                if bar >= 2:
                    pi = (bar // 2) % len(prog)
                    ns[off] = br + ivs[prog[pi] % len(ivs)]
                continue

            if not self._should_play('kick', sec, bar, bars):
                continue

            pi = (bar // 2) % len(prog)
            chord_root = br + ivs[prog[pi] % len(ivs)]
            # Neighbor note for slides
            next_pi = ((bar // 2) + 1) % len(prog)
            neighbor = br + ivs[prog[next_pi] % len(ivs)]

            if ai_bass is not None:
                for s in range(16):
                    deg = ai_bass[s % len(ai_bass)]
                    if deg >= 0:
                        ns[off + s] = br + ivs[deg % len(ivs)]
            else:
                if sec == 'chorus':
                    # Denser + variation
                    ns[off + 0] = chord_root
                    ns[off + 6] = chord_root
                    ns[off + 10] = chord_root
                    # Slide to neighbor on bar 3 of 4-bar phrase
                    if bar % 4 == 3:
                        ns[off + 14] = neighbor  # will trigger slide
                    else:
                        ns[off + 14] = chord_root
                    # Extra hit in dense bars
                    if bar % 4 >= 2:
                        ns[off + 3] = chord_root
                elif sec == 'verse':
                    ns[off + 0] = chord_root
                    ns[off + 6] = chord_root
                    ns[off + 10] = chord_root
                    ns[off + 14] = chord_root
                    # Breathing: every 4th bar lighter
                    if bar % 4 == 3:
                        ns[off + 6] = 0  # remove one hit
                        ns[off + 14] = neighbor  # slide variation
                elif sec == 'outro':
                    fade_bars = max(1, bars - 2)
                    if bar < fade_bars:
                        ns[off + 0] = chord_root
                        ns[off + 10] = chord_root
                else:
                    ns[off + 0] = chord_root
                    ns[off + 10] = chord_root
        return ns

    # ── MELODY (MOTIF-BASED) ──
    def _melody_notes(self, root, sc, style, sec, bars, ai_mel=None):
        total = bars * 16
        ns = np.zeros(total, np.int32)
        cfg = STYLE_CONFIGS.get(style, STYLE_CONFIGS['dark_trap'])
        mr = root + (cfg['oct'] - 4) * 12
        sn = scale_notes(mr, sc, 2)
        if not sn: return ns
        ivs = SCALES.get(sc, SCALES['minor'])

        # Build 2-bar phrase (32 steps) — CALL & RESPONSE
        if ai_mel is not None:
            phrase = []
            for deg in ai_mel:
                if deg >= 0:
                    phrase.append(mr + ivs[deg % len(ivs)])
                else:
                    phrase.append(0)
            while len(phrase) < 32: phrase.append(0)
        else:
            mid = len(sn) // 2
            # CALL phrase (bar 1): ascending motif
            call_notes = [sn[mid], sn[min(mid+1,len(sn)-1)],
                          sn[min(mid+2,len(sn)-1)], sn[min(mid+1,len(sn)-1)],
                          sn[min(mid+3,len(sn)-1)]]
            # RESPONSE phrase (bar 2): descending, resolves to root area
            resp_notes = [sn[min(mid+2,len(sn)-1)], sn[min(mid+1,len(sn)-1)],
                          sn[mid], sn[max(mid-1,0)], sn[mid]]

            # Verse rhythm: breathing, space
            verse_call  = [1,0,0,0, 1,0,1,0, 0,0,1,0, 0,0,0,0]
            verse_resp  = [0,0,1,0, 0,0,1,0, 1,0,0,0, 1,0,0,0]
            # Chorus rhythm: denser, more energy
            chorus_call = [1,0,1,0, 1,0,1,0, 0,0,1,0, 1,0,0,0]
            chorus_resp = [1,0,1,0, 0,0,1,0, 1,0,1,0, 1,0,0,0]

            if sec == 'chorus':
                r1, r2 = chorus_call, chorus_resp
            else:
                r1, r2 = verse_call, verse_resp

            phrase = [0] * 32
            ni = 0
            for s in range(16):
                if r1[s]:
                    phrase[s] = call_notes[ni % len(call_notes)]
                    ni += 1
            ni = 0
            for s in range(16):
                if r2[s]:
                    phrase[16 + s] = resp_notes[ni % len(resp_notes)]
                    ni += 1

        # Tile 2-bar phrase across bars with variation
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('melody', sec, bar, bars):
                continue

            if sec == 'intro':
                for s in range(16):
                    if s % 8 == 0:
                        src = (bar % 2) * 16 + s
                        if phrase[src % len(phrase)] > 0:
                            ns[off + s] = phrase[src % len(phrase)]
                continue

            if sec == 'outro':
                keep_prob = max(.2, 1.0 - bar / max(bars, 1))
                for s in range(16):
                    src = (bar % 2) * 16 + s
                    note = phrase[src % len(phrase)]
                    if note > 0 and (s % 4 == 0 or np.random.random() < keep_prob):
                        ns[off + s] = note
                continue

            # Verse / Chorus: 2-bar call-response phrase
            for s in range(16):
                src = (bar % 2) * 16 + s
                ns[off + s] = phrase[src % len(phrase)]

            # Variation every 4 bars: shift up 1 scale degree
            if bar % 4 >= 2 and ai_mel is None:
                for s in range(16):
                    if ns[off + s] > 0 and ns[off + s] in sn:
                        idx = sn.index(ns[off + s])
                        ns[off + s] = sn[min(idx + 1, len(sn) - 1)]

            # Every 8 bars: shift down 1 for contrast
            if bar % 8 >= 6 and ai_mel is None:
                for s in range(16):
                    if ns[off + s] > 0 and ns[off + s] in sn:
                        idx = sn.index(ns[off + s])
                        ns[off + s] = sn[max(idx - 1, 0)]

        return ns

    # ── CHORD NOTES ──
    def _chord_notes(self, root, sc, style, sec, bars, ai_prog=None):
        prog = ai_prog if ai_prog else STYLE_CONFIGS.get(style, {}).get('prog', [0,5,3,6])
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
                tone = self._synth_tone(midi_to_freq(note), cd, timbre, .3)
                end = min(pos + len(tone), tot)
                a[pos:end] += tone[:end - pos]
        return a

    def _render_pad(self, root, dur_sec, tot):
        t = np.linspace(0, dur_sec, tot, endpoint=False); f = midi_to_freq(root)
        pad = np.zeros(tot, np.float32)
        for h in [1,2,3]:
            pad += np.sin(2*np.pi*f*h*t/2).astype(np.float32)/(h*2)
        pad *= (.5+.5*np.sin(2*np.pi*.1*t)).astype(np.float32)
        atk = min(int(2.*self.sr), tot-1); rel = min(int(2.*self.sr), tot-1)
        if atk > 0: pad[:atk] *= np.linspace(0,1,atk)
        if rel > 0: pad[-rel:] *= np.linspace(1,0,rel)
        return pad * .15

    # ── PRO TRANSITIONS ──
    def _render_transitions(self, structure, tot, spb_sec, sd):
        """Generate risers, impacts, reverse crashes, pre-drop silences."""
        a = np.zeros(tot, np.float32)
        silence_mask = np.ones(tot, np.float32)  # 1=sound, 0=silence
        bar_offset = 0
        fx = self._gs('fx')
        has_fx = fx is not None

        for i, (sec_type, bars) in enumerate(structure):
            sec_start = int(bar_offset * spb_sec * self.sr)

            # RISER: 2 bars before every chorus
            if sec_type == 'chorus':
                riser_dur = int(2 * spb_sec * self.sr)
                riser_start = max(0, sec_start - riser_dur)
                actual_dur = sec_start - riser_start
                if actual_dur > 0:
                    t = np.linspace(0, 1, actual_dur)
                    # White noise riser with crescendo
                    riser = np.random.randn(actual_dur).astype(np.float32) * (t ** 2.5) * .22
                    # Rising filter effect
                    try:
                        b, coeff = signal.butter(2, 3000/(self.sr/2), 'high')
                        riser = signal.lfilter(b, coeff, riser)
                    except: pass
                    end = min(riser_start + actual_dur, tot)
                    a[riser_start:end] += riser[:end - riser_start]

                # PRE-DROP SILENCE: last 1/16 note before chorus = silence
                silence_start = max(0, sec_start - int(sd * self.sr))
                silence_end = sec_start
                if silence_start < tot and silence_end <= tot:
                    silence_mask[silence_start:silence_end] = 0

                # IMPACT at chorus start: low boom + noise burst
                if sec_start < tot:
                    impact_dur = int(.15 * self.sr)
                    t_imp = np.linspace(0, .15, impact_dur)
                    boom = np.sin(2*np.pi*50*t_imp) * np.exp(-t_imp * 15) * .4
                    burst = np.random.randn(impact_dur) * np.exp(-t_imp * 30) * .15
                    impact = (boom + burst).astype(np.float32)
                    end = min(sec_start + impact_dur, tot)
                    a[sec_start:end] += impact[:end - sec_start]

            # REVERSE CRASH at section boundaries (except first)
            if i > 0 and sec_type in ['chorus', 'verse']:
                crash_dur = int(spb_sec * self.sr)  # 1 bar
                crash_start = max(0, sec_start - crash_dur)
                if crash_dur > 0 and crash_start < tot:
                    t_c = np.linspace(0, 1, crash_dur)
                    crash = np.random.randn(crash_dur).astype(np.float32)
                    try:
                        b, coeff = signal.butter(2, 4000/(self.sr/2), 'high')
                        crash = signal.lfilter(b, coeff, crash)
                    except: pass
                    crash *= (t_c ** 1.5) * .12  # crescendo = reverse crash
                    end = min(crash_start + crash_dur, tot)
                    a[crash_start:end] += crash[:end - crash_start]

            # FX sample at boundary
            if i > 0 and sec_start < tot and has_fx:
                end = min(sec_start + len(fx), tot)
                a[sec_start:end] += fx[:end - sec_start] * .35

            bar_offset += bars

        return a, silence_mask

    # ── MIDI MULTI-TRACK (FL Studio compatible) ──
    def generate_midi(self, bpm, all_patterns):
        """Generate multi-track MIDI: 1 track per instrument."""
        try:
            from midiutil import MIDIFile
        except ImportError:
            return None

        step_beats = 0.25  # 1/16th note
        track_count = 10
        midi = MIDIFile(track_count)

        # Drums: each on own track+channel, GM note numbers
        drum_defs = [
            (0, 'Kick', 36), (1, 'Snare', 38), (2, 'Clap', 39),
            (3, 'Hi-Hat', 42), (4, 'Open Hat', 46), (5, 'Percussion', 37),
        ]
        drum_keys = ['kick', 'snare', 'clap', 'hihat', 'openhat', 'perc']

        for (track, name, gm_note), key in zip(drum_defs, drum_keys):
            midi.addTrackName(track, 0, name)
            midi.addTempo(track, 0, bpm)
            pat = all_patterns.get(key, [])
            for step, vel in enumerate(pat):
                if abs(vel) < .01:
                    continue
                if vel > 0:
                    velocity = int(min(127, vel * 127))
                    midi.addNote(track, track, gm_note, step * step_beats, step_beats, velocity)
                else:
                    # Roll → 3 hits
                    rv = abs(vel)
                    for r in range(3):
                        v = int(min(127, rv * (.5 + r * .2) * 127))
                        t = step * step_beats + r * step_beats / 3
                        midi.addNote(track, track, gm_note, t, step_beats / 3, v)

        # 808 Bass (track 6)
        midi.addTrackName(6, 0, '808 Bass')
        midi.addTempo(6, 0, bpm)
        bass = all_patterns.get('bass', [])
        for step, note in enumerate(bass):
            if not note or note <= 0:
                continue
            dur = 2 * step_beats
            for f in range(step + 1, len(bass)):
                if bass[f] > 0:
                    dur = (f - step) * step_beats
                    break
            midi.addNote(6, 6, int(note), step * step_beats, dur, 100)

        # Melody (track 7)
        midi.addTrackName(7, 0, 'Melody')
        midi.addTempo(7, 0, bpm)
        for step, note in enumerate(all_patterns.get('melody', [])):
            if note and note > 0:
                midi.addNote(7, 7, int(note), step * step_beats, 3 * step_beats, 100)

        # Counter Melody (track 8)
        midi.addTrackName(8, 0, 'Counter Melody')
        midi.addTempo(8, 0, bpm)
        for step, note in enumerate(all_patterns.get('counter', [])):
            if note and note > 0:
                midi.addNote(8, 8, int(note), step * step_beats, 3 * step_beats, 85)

        # Chords (track 9)
        midi.addTrackName(9, 0, 'Chords')
        midi.addTempo(9, 0, bpm)
        chords = all_patterns.get('chords', [])
        for bar_idx, chord in enumerate(chords):
            if not chord:
                continue
            time = bar_idx * 4  # 1 bar = 4 beats
            for n in chord:
                if n > 0:
                    midi.addNote(9, 9, int(n), time, 8, 90)  # 2-bar sustain

        return midi

    # ── FULL RENDER ──
    def render_full_beat(self, bpm, dur_sec, style, key_name, scale_name, seed=None, ai_comp=None, pro_mode=False):
        if seed is not None: np.random.seed(seed)
        else: np.random.seed()

        root = note_to_midi(key_name, 4)
        spb = 4 * 60. / bpm; sd = 60. / bpm / 4
        structure = self.build_structure(dur_sec, bpm)
        tb = sum(b for _, b in structure)
        td = tb * spb; tot = int(td * self.sr)
        stems = {k: np.zeros(tot, np.float32) for k in ['drums','melody','harmony','bass','fx']}
        cfg = STYLE_CONFIGS.get(style, STYLE_CONFIGS['dark_trap'])
        bo = 0

        # Collect ALL patterns for multi-track MIDI export
        all_p = {k: [] for k in ['kick','snare','clap','hihat','openhat','perc',
                                  'bass','melody','counter','chords']}

        ai_prog = ai_comp.get('progression') if ai_comp else None
        verse_mel = ai_comp.get('verse_melody') if ai_comp else None
        chorus_mel = ai_comp.get('chorus_melody') if ai_comp else None
        verse_bass = ai_comp.get('verse_bass') if ai_comp else None
        chorus_bass = ai_comp.get('chorus_bass') if ai_comp else None

        # Pre-fetch user samples (None = not imported → silence for drums)
        s_kick = self._gs('kick')
        s_snare = self._gs('snare')
        s_clap = self._gs('clap')
        s_hihat = self._gs('hihat')
        s_openhat = self._gs('openhat')
        s_perc = self._gs('perc')
        s_808 = self._gs('bass808')

        for sec_type, bars in structure:
            ss = int(bo * spb * self.sr); sn = int(bars * spb * self.sr)
            ai_mel = chorus_mel if sec_type == 'chorus' else verse_mel
            ai_bas = chorus_bass if sec_type == 'chorus' else verse_bass

            # ── Generate ALL patterns (always – needed for MIDI) ──
            kick_pat = self._kick_p(style, sec_type, bars)
            snare_pat = self._snare_p(style, sec_type, bars)
            clap_pat = self._clap_p(style, sec_type, bars)
            hh_pat = self._hh_p(style, sec_type, bars)
            oh_pat = self._oh_p(style, sec_type, bars)
            perc_pat = self._perc_p(style, sec_type, bars)
            bass_n = self._bass_notes(root, scale_name, style, sec_type, bars, ai_bas)
            mel_n = self._melody_notes(root, scale_name, style, sec_type, bars, ai_mel)
            ctr_n = self._melody_notes(root, scale_name, style, sec_type, bars) if sec_type == 'chorus' else np.zeros(bars * 16, np.int32)
            chord_n = self._chord_notes(root, scale_name, style, sec_type, bars, ai_prog)

            # Collect for MIDI
            all_p['kick'].extend(kick_pat.tolist())
            all_p['snare'].extend(snare_pat.tolist())
            all_p['clap'].extend(clap_pat.tolist())
            all_p['hihat'].extend(hh_pat.tolist())
            all_p['openhat'].extend(oh_pat.tolist())
            all_p['perc'].extend(perc_pat.tolist())
            all_p['bass'].extend(bass_n.tolist())
            all_p['melody'].extend(mel_n.tolist())
            all_p['counter'].extend(ctr_n.tolist() if hasattr(ctr_n, 'tolist') else list(ctr_n))
            all_p['chords'].extend(chord_n)

            end = min(ss + sn, tot); al = end - ss

            # ── DRUMS: audio ONLY if user sample exists, else silence ──
            kick_a = self._place_human(s_kick, kick_pat, sd, sn, 2) * MIX['kick'] if s_kick is not None else np.zeros(sn, np.float32)
            snare_a = self._place_human(s_snare, snare_pat, sd, sn, 0) * MIX['snare'] if s_snare is not None else np.zeros(sn, np.float32)
            clap_a = self._place_human(s_clap, clap_pat, sd, sn, 1) * MIX['clap'] if s_clap is not None else np.zeros(sn, np.float32)
            hh_a = self._place_hh_pro(s_hihat, hh_pat, sd, sn) * MIX['hihat'] if s_hihat is not None else np.zeros(sn, np.float32)
            oh_a = self._place_human(s_openhat, oh_pat, sd, sn, 0) * MIX['openhat'] if s_openhat is not None else np.zeros(sn, np.float32)
            perc_a = self._place_human(s_perc, perc_pat, sd, sn, 4) * MIX['perc'] if s_perc is not None else np.zeros(sn, np.float32)

            stems['drums'][ss:end] += (kick_a + snare_a + clap_a + hh_a + oh_a + perc_a)[:al]

            # ── BASS: audio only if user 808 exists ──
            if s_808 is not None:
                bass_a = self._place_808_pro(s_808, bass_n, sd, sn) * MIX['bass808']
            else:
                bass_a = np.zeros(sn, np.float32)
            stems['bass'][ss:end] += bass_a[:al]

            # ── MELODY (synth fallback kept for melodic tracks) ──
            if self._has_sample('melody'):
                mel_audio = self._loop_sample(self.samples['melody'], sn) * MIX['melody']
            else:
                mel_audio = self._render_melody(mel_n, sd, sn, cfg['timbre'], .5) * MIX['melody']

            if self._has_sample('counter_melody'):
                ctr_audio = self._loop_sample(self.samples['counter_melody'], sn) * MIX['counter']
                if sec_type not in ['chorus'] and not pro_mode: ctr_audio *= 0
            else:
                if sec_type == 'chorus' or (pro_mode and sec_type == 'verse'):
                    ctr_audio = self._render_melody(ctr_n, sd, sn, cfg['timbre'], .25) * MIX['counter']
                    if sec_type == 'verse': ctr_audio *= .6
                else:
                    ctr_audio = np.zeros(sn, np.float32)

            stems['melody'][ss:end] += (mel_audio[:al] + ctr_audio[:al])

            # ── HARMONY ──
            if self._has_sample('arp'):
                arp_audio = self._loop_sample(self.samples['arp'], sn) * MIX['arp']
                if sec_type not in ['chorus'] and not pro_mode: arp_audio *= 0
            else:
                arp_audio = np.zeros(sn, np.float32)

            if self._has_sample('chords'):
                chords_audio = self._loop_sample(self.samples['chords'], sn) * MIX['chords']
            else:
                chords_audio = self._render_chords(chord_n, spb, sn, 'warm_lead') * MIX['chords']

            if self._has_sample('pad'):
                pad_audio = self._loop_sample(self.samples['pad'], sn) * MIX['pad']
            else:
                pad_audio = self._render_pad(root, bars * spb, sn) * MIX['pad']
                if sec_type == 'intro':
                    pad_audio *= np.linspace(0, 1, sn)

            stems['harmony'][ss:end] += (chords_audio[:al] + pad_audio[:al] + arp_audio[:al])
            bo += bars

        # ── TRANSITIONS ──
        fx_audio, silence_mask = self._render_transitions(structure, tot, spb, sd)
        stems['fx'] = fx_audio

        # ── MASTER MIX ──
        master = np.zeros(tot, np.float32)
        sm = {'drums': .85, 'melody': .7, 'harmony': .5, 'bass': .9, 'fx': .4}
        for name, audio in stems.items():
            master += audio * sm.get(name, .5)
        master *= silence_mask
        pk = np.max(np.abs(master))
        if pk > 0: master = master / pk * .92
        for name in stems:
            p = np.max(np.abs(stems[name]))
            if p > 0: stems[name] = stems[name] / p * .9

        loaded = [n for n in SAMPLE_REQUIRED if n in self.samples]
        info = {
            'bpm': bpm, 'key': f"{key_name} {scale_name.replace('_',' ')}",
            'style': style.replace('_',' '), 'duration_seconds': round(td, 1),
            'structure': [(s, b) for s, b in structure], 'total_bars': tb,
            'seed': seed, 'ai_enhanced': ai_comp is not None,
            'loaded_samples': loaded,
            'midi_tracks': ['Kick','Snare','Clap','Hi-Hat','Open Hat','Percussion',
                            '808 Bass','Melody','Counter Melody','Chords'],
        }
        # Score the beat
        info['score'] = self.score_beat(master, stems)
        midi_data = self.generate_midi(bpm, all_p)
        return master, stems, structure, info, midi_data

    # ── BEAT SCORING ──
    def score_beat(self, master, stems):
        """Score beat quality: density, energy, balance, groove (0-100 each)."""
        total = max(len(master), 1)

        # Density: how much audio is active
        active = np.sum(np.abs(master) > .005) / total
        density = min(100, int(active * 120))

        # Energy: RMS variation across 8 chunks (dynamic range)
        n_chunks = 8
        cs = total // n_chunks
        rms_chunks = []
        for i in range(n_chunks):
            chunk = master[i*cs:(i+1)*cs]
            rms_chunks.append(float(np.sqrt(np.mean(chunk**2))))
        if rms_chunks and max(rms_chunks) > 0:
            energy_var = (max(rms_chunks) - min(rms_chunks)) / max(rms_chunks)
            energy = min(100, int(energy_var * 200))
        else:
            energy = 0

        # Balance: how evenly distributed are stem volumes
        stem_rms = [float(np.sqrt(np.mean(a**2))) for a in stems.values() if np.any(a)]
        if stem_rms and np.mean(stem_rms) > 0:
            balance = max(0, min(100, int((1.0 - np.std(stem_rms) / np.mean(stem_rms)) * 100)))
        else:
            balance = 50

        # Groove: amplitude variation over fine chunks (musical dynamics)
        fine_cs = max(1, total // 100)
        fine_rms = [float(np.sqrt(np.mean(master[i*fine_cs:(i+1)*fine_cs]**2))) for i in range(min(100, total // max(fine_cs, 1)))]
        if fine_rms and np.mean(fine_rms) > 0:
            groove = min(100, int(np.std(fine_rms) / np.mean(fine_rms) * 150))
        else:
            groove = 0

        overall = int(density * .3 + energy * .25 + balance * .2 + groove * .25)

        return {'density': density, 'energy': energy, 'balance': balance,
                'groove': groove, 'overall': overall}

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
