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
}
MIX = {
    'kick':.92,'snare':.88,'clap':.72,'hihat':.44,'openhat':.36,
    'perc':.46,'bass808':.90,'fx':.38,'melody':.52,
    'counter':.32,'chords':.32,'arp':.24,'pad':.22,
}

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

# Hi-hat velocity maps (positive=hit, negative=roll)
# Rolls: value encodes (roll_type * sign), abs = velocity
# -v = triplet roll, we'll handle roll types in placement
HH_VERSE = [.9,.35,.65,.35, .85,.4,-.7,-.65, .9,.35,.65,.35, .85,.4,-.7,-.75]
HH_CHORUS= [1.,.45,.75,.45, .95,.5,-.9,-.85, 1.,.45,.75,.45, .95,.5,-.9,-.95]
HH_INTRO = [.4, 0, .3, 0,  .4, 0, .3, 0,   .4, 0, .3, 0,  .4, 0, .3, 0]
HH_BUILD = [.6,.2,.5,.2, .6,.25,.5,.25, .7,.3,.6,.3, .8,.35,-.6,-.7]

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
        for name in ['kick','snare','clap','hihat','openhat','perc','bass808','fx',
                      'melody','counter_melody','arp','pad','chords']:
            p = os.path.join(sample_dir, f'{name}.wav')
            if os.path.exists(p):
                try: self.samples[name] = load_sample(p)
                except: pass

    def _gs(self, name):
        return self.samples[name] if name in self.samples else self._fb(name)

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

    # ── HUMANIZED PLACEMENT ──
    def _place_human(self, samp, pat, sd, tot, humanize_ms=0):
        """Place sample with velocity from pattern and optional timing humanization."""
        a = np.zeros(tot, np.float32)
        for s in range(len(pat)):
            v = pat[s]
            if v <= 0: continue
            pos = int(s * sd * self.sr)
            if humanize_ms > 0:
                offset = int(np.random.uniform(-humanize_ms, humanize_ms) * self.sr / 1000)
                pos = max(0, pos + offset)
            if pos >= tot: break
            buf = samp * v
            end = min(pos + len(buf), tot)
            a[pos:end] += buf[:end - pos]
        return a

    # ── HI-HAT WITH VARIED ROLLS ──
    def _place_hh_pro(self, samp, pat, sd, tot):
        """Place hi-hat: positive=hit at velocity, negative=roll at velocity."""
        a = np.zeros(tot, np.float32)
        for s in range(len(pat)):
            v = pat[s]
            if v == 0: continue
            base_pos = int(s * sd * self.sr)
            # Humanize hihats: +/- 3ms
            offset = int(np.random.uniform(-3, 3) * self.sr / 1000)
            pos = max(0, base_pos + offset)
            if pos >= tot: break

            if v > 0:
                buf = samp * v
                end = min(pos + len(buf), tot)
                a[pos:end] += buf[:end - pos]
            else:
                # Roll: pick random roll type (2, 3, or 4 hits)
                rv = abs(v)
                roll_count = np.random.choice([2, 3, 4], p=[.2, .5, .3])
                rd = sd / roll_count
                for r in range(roll_count):
                    rp = pos + int(r * rd * self.sr)
                    # Crescendo velocity through the roll
                    vv = rv * (.4 + .6 * (r / max(roll_count - 1, 1)))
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

    # ── SNARE PATTERN ──
    def _snare_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('snare', sec, bar, bars):
                continue

            if sec == 'verse':
                pat = SNARE_GHOST if bar % 2 == 1 else SNARE_VEL
                for s in range(16):
                    p[off + s] = pat[s] * .9
            elif sec == 'chorus':
                # Ghost every bar + roll at phrase end
                if (bar + 1) % 4 == 0:
                    pat = SNARE_ROLL
                else:
                    pat = SNARE_GHOST
                for s in range(16):
                    p[off + s] = pat[s] * 1.0
            elif sec == 'intro':
                pat = SNARE_STD
                for s in range(16):
                    p[off + s] = pat[s] * .5
            elif sec == 'outro':
                pat = SNARE_STD
                fade = 1.0 - (bar / max(bars, 1)) * .5
                for s in range(16):
                    p[off + s] = pat[s] * fade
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

    # ── HI-HAT PATTERN ──
    def _hh_p(self, style, sec, bars):
        total = bars * 16
        p = np.zeros(total, np.float32)
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('hihat', sec, bar, bars):
                continue

            if sec == 'intro':
                # Build up: start sparse, get denser
                if bar < 2:
                    pat = HH_INTRO
                else:
                    pat = HH_BUILD
            elif sec == 'chorus':
                pat = HH_CHORUS
            elif sec == 'outro':
                pat = HH_VERSE
                # Thin out progressively
                fade = 1.0 - (bar / max(bars, 1)) * .6
                for s in range(16):
                    val = pat[s] * fade
                    p[off + s] = val if abs(val) > .15 else 0
                continue
            else:
                pat = HH_VERSE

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

        # Build 2-bar phrase (32 steps)
        if ai_mel is not None:
            phrase = []
            for deg in ai_mel:
                if deg >= 0:
                    phrase.append(mr + ivs[deg % len(ivs)])
                else:
                    phrase.append(0)
            while len(phrase) < 16: phrase.append(0)
        else:
            mid = len(sn) // 2
            # Create a musical 4-note motif: stepwise ascending then descending
            motif = [sn[mid], sn[min(mid+1,len(sn)-1)],
                     sn[min(mid+2,len(sn)-1)], sn[min(mid+1,len(sn)-1)]]

            # Verse rhythm: sparser, more breathing
            verse_rhythm = [1,0,0,0, 1,0,1,0, 0,0,1,0, 1,0,0,0]
            # Chorus rhythm: denser, more active
            chorus_rhythm= [1,0,1,0, 1,0,1,0, 1,0,1,0, 1,0,1,0]

            rhythm = chorus_rhythm if sec == 'chorus' else verse_rhythm
            phrase = [0] * 16
            ni = 0
            for s in range(16):
                if rhythm[s]:
                    phrase[s] = motif[ni % len(motif)]
                    ni += 1

        # Tile across bars with arrangement and variation
        for bar in range(bars):
            off = bar * 16
            if not self._should_play('melody', sec, bar, bars):
                continue

            if sec == 'intro':
                # Only play on beat 1 positions for sparse intro melody
                for s in range(16):
                    if s % 8 == 0 and phrase[s % len(phrase)] > 0:
                        ns[off + s] = phrase[s % len(phrase)]
                continue

            if sec == 'outro':
                # Fade: fewer notes as bars progress
                keep_prob = max(.2, 1.0 - bar / max(bars, 1))
                for s in range(16):
                    note = phrase[s % len(phrase)]
                    if note > 0 and (s % 4 == 0 or np.random.random() < keep_prob):
                        ns[off + s] = note
                continue

            # Verse / Chorus: full phrase
            for s in range(16):
                ns[off + s] = phrase[s % len(phrase)]

            # Variation every 4 bars: shift motif up by 1 scale degree
            if bar % 4 >= 2 and ai_mel is None:
                for s in range(16):
                    if ns[off + s] > 0 and ns[off + s] in sn:
                        idx = sn.index(ns[off + s])
                        ns[off + s] = sn[min(idx + 1, len(sn) - 1)]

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
            if i > 0 and sec_start < tot:
                end = min(sec_start + len(fx), tot)
                a[sec_start:end] += fx[:end - sec_start] * .35

            bar_offset += bars

        return a, silence_mask

    # ── MIDI ──
    def generate_midi(self, bpm, all_melody, all_bass, all_chords):
        try:
            from midiutil import MIDIFile
        except ImportError:
            return None
        midi = MIDIFile(3); step_beats = 0.25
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
                                midi.addNote(track,0,int(n),step*step_beats*4,4*step_beats,100)
            else:
                for step, note in enumerate(notes):
                    if note and note > 0:
                        midi.addNote(track,0,int(note),step*step_beats,2*step_beats,100)
        return midi

    # ── FULL RENDER ──
    def render_full_beat(self, bpm, dur_sec, style, key_name, scale_name, seed=None, ai_comp=None):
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
        all_melody_notes = []; all_bass_notes = []; all_chord_notes = []

        ai_prog = ai_comp.get('progression') if ai_comp else None
        verse_mel = ai_comp.get('verse_melody') if ai_comp else None
        chorus_mel = ai_comp.get('chorus_melody') if ai_comp else None
        verse_bass = ai_comp.get('verse_bass') if ai_comp else None
        chorus_bass = ai_comp.get('chorus_bass') if ai_comp else None

        for sec_type, bars in structure:
            ss = int(bo * spb * self.sr); sn = int(bars * spb * self.sr)
            ai_mel = chorus_mel if sec_type == 'chorus' else verse_mel
            ai_bas = chorus_bass if sec_type == 'chorus' else verse_bass

            # ── DRUMS (humanized) ──
            kick = self._place_human(self._gs('kick'), self._kick_p(style, sec_type, bars), sd, sn, humanize_ms=2)
            snare = self._place_human(self._gs('snare'), self._snare_p(style, sec_type, bars), sd, sn, humanize_ms=0)
            clap = self._place_human(self._gs('clap'), self._clap_p(style, sec_type, bars), sd, sn, humanize_ms=1)
            hh = self._place_hh_pro(self._gs('hihat'), self._hh_p(style, sec_type, bars), sd, sn)
            oh = self._place_human(self._gs('openhat'), self._oh_p(style, sec_type, bars), sd, sn, humanize_ms=0)
            perc = self._place_human(self._gs('perc'), self._perc_p(style, sec_type, bars), sd, sn, humanize_ms=4)

            drums = (kick*MIX['kick'] + snare*MIX['snare'] + clap*MIX['clap'] +
                     hh*MIX['hihat'] + oh*MIX['openhat'] + perc*MIX['perc'])
            end = min(ss+sn, tot); al = end - ss
            stems['drums'][ss:end] += drums[:al]

            # ── BASS (with slides) ──
            bass_n = self._bass_notes(root, scale_name, style, sec_type, bars, ai_bas)
            all_bass_notes.extend(bass_n.tolist())
            bass_a = self._place_808_pro(self._gs('bass808'), bass_n, sd, sn)
            stems['bass'][ss:end] += bass_a[:al] * MIX['bass808']

            # ── MELODY ──
            if self._has_sample('melody'):
                mel_audio = self._loop_sample(self.samples['melody'], sn) * MIX['melody']
            else:
                mel_n = self._melody_notes(root, scale_name, style, sec_type, bars, ai_mel)
                all_melody_notes.extend(mel_n.tolist())
                mel_audio = self._render_melody(mel_n, sd, sn, cfg['timbre'], .5) * MIX['melody']

            # Counter melody: only in chorus (arrangement)
            if self._has_sample('counter_melody'):
                ctr_audio = self._loop_sample(self.samples['counter_melody'], sn) * MIX['counter']
                if sec_type not in ['chorus']:
                    ctr_audio *= 0  # silent in non-chorus
            else:
                if sec_type == 'chorus':
                    ctr_n = self._melody_notes(root, scale_name, style, sec_type, bars)
                    ctr_audio = self._render_melody(ctr_n, sd, sn, cfg['timbre'], .25) * MIX['counter']
                else:
                    ctr_audio = np.zeros(sn, np.float32)

            stems['melody'][ss:end] += (mel_audio[:al] + ctr_audio[:al])

            # ── HARMONY ──
            if self._has_sample('arp'):
                arp_audio = self._loop_sample(self.samples['arp'], sn) * MIX['arp']
                if sec_type not in ['chorus']:
                    arp_audio *= 0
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
                pad_audio = self._render_pad(root, bars*spb, sn) * MIX['pad']
                if sec_type == 'intro':
                    # Fade pad in during intro
                    fade_in = np.linspace(0, 1, sn)
                    pad_audio *= fade_in

            stems['harmony'][ss:end] += (chords_audio[:al] + pad_audio[:al] + arp_audio[:al])
            bo += bars

        # ── TRANSITIONS (risers, impacts, silences) ──
        fx_audio, silence_mask = self._render_transitions(structure, tot, spb, sd)
        stems['fx'] = fx_audio

        # ── MASTER MIX ──
        master = np.zeros(tot, np.float32)
        sm = {'drums':.85, 'melody':.7, 'harmony':.5, 'bass':.9, 'fx':.4}
        for name, audio in stems.items():
            master += audio * sm.get(name, .5)

        # Apply silence mask (pre-drop silences)
        master *= silence_mask

        pk = np.max(np.abs(master))
        if pk > 0: master = master / pk * .92

        for name in stems:
            p = np.max(np.abs(stems[name]))
            if p > 0: stems[name] = stems[name] / p * .9

        info = {
            'bpm': bpm, 'key': f"{key_name} {scale_name.replace('_',' ')}",
            'style': style.replace('_',' '), 'duration_seconds': round(td, 1),
            'structure': [(s,b) for s,b in structure], 'total_bars': tb,
            'seed': seed, 'ai_enhanced': ai_comp is not None,
        }
        midi_data = self.generate_midi(bpm, all_melody_notes, all_bass_notes, all_chord_notes)
        return master, stems, structure, info, midi_data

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
