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
    'dark_trap': {'timbre': 'dark_bell', 'oct': 5, 'prog': [0, 5, 3, 6], 'hh_int': .8, 'mel_density': .5},
    'melodic_trap': {'timbre': 'warm_lead', 'oct': 5, 'prog': [0, 6, 3, 5], 'hh_int': .6, 'mel_density': .7},
    'aggressive_trap': {'timbre': 'harsh_lead', 'oct': 4, 'prog': [0, 3, 5, 6], 'hh_int': 1., 'mel_density': .4},
    'sad_piano_trap': {'timbre': 'piano', 'oct': 5, 'prog': [0, 5, 3, 6], 'hh_int': .5, 'mel_density': .65},
    'drill': {'timbre': 'dark_bell', 'oct': 4, 'prog': [0, 5, 1, 6], 'hh_int': .9, 'mel_density': .45},
}

MIX = {
    'kick': .9, 'snare': .82, 'clap': .65, 'hihat': .38, 'openhat': .32,
    'perc': .4, 'bass808': .85, 'fx': .35, 'melody': .45,
    'counter': .28, 'chords': .28, 'pad': .18,
}

ENERGY = {'intro': .35, 'verse': .8, 'chorus': 1., 'outro': .45}


def midi_to_freq(m):
    return 440. * (2. ** ((m - 69) / 12.))


def note_to_midi(name, octave=4):
    return (octave + 1) * 12 + NOTE_NAMES.index(name)


def scale_notes(root, scale_name, octaves=3):
    ivs = SCALES.get(scale_name, SCALES['minor'])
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
    ratio = 2. ** (semi / 12.)
    nl = max(1, int(len(s) / ratio))
    return signal.resample(s, nl).astype(np.float32)


class TrapBeatEngine:
    def __init__(self):
        self.sr = SAMPLE_RATE
        self.samples = {}

    def load_user_samples(self, sample_dir):
        self.samples = {}
        for name in ['kick', 'snare', 'clap', 'hihat', 'openhat', 'perc', 'bass808', 'fx']:
            p = os.path.join(sample_dir, f'{name}.wav')
            if os.path.exists(p):
                try:
                    self.samples[name] = load_sample(p)
                except Exception:
                    pass

    def _gs(self, name):
        if name in self.samples:
            return self.samples[name]
        return self._fallback(name)

    def _fallback(self, name):
        sr = self.sr
        if name == 'kick':
            n = int(sr * .35); t = np.linspace(0, .35, n)
            f = 160 * np.exp(-t * 12) + 38
            s = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 7)
            cn = min(int(.004 * sr), n)
            s[:cn] += np.random.randn(cn) * np.exp(-np.linspace(0, 6, cn)) * .25
            return (s * .9).astype(np.float32)
        if name == 'snare':
            n = int(sr * .22); t = np.linspace(0, .22, n)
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
            n = int(sr * .18); t = np.linspace(0, .18, n)
            s = np.zeros(n, np.float32)
            for off in [0, .008, .015, .02]:
                st = int(off * sr); rem = n - st
                if rem > 0:
                    s[st:] += np.random.randn(rem) * np.exp(-np.linspace(0, 15, rem)) * .5
            try:
                b, a = signal.butter(3, [500 / (sr / 2), 4000 / (sr / 2)], 'band')
                s = signal.lfilter(b, a, s)
            except Exception:
                pass
            return (s * .7).astype(np.float32)
        if name == 'hihat':
            n = int(sr * .06); t = np.linspace(0, .06, n)
            s = np.random.randn(n) * np.exp(-t * 70)
            try:
                b, a = signal.butter(3, 6000 / (sr / 2), 'high')
                s = signal.lfilter(b, a, s)
            except Exception:
                pass
            return (s * .35).astype(np.float32)
        if name == 'openhat':
            n = int(sr * .25); t = np.linspace(0, .25, n)
            s = np.random.randn(n) * np.exp(-t * 12)
            try:
                b, a = signal.butter(3, 5000 / (sr / 2), 'high')
                s = signal.lfilter(b, a, s)
            except Exception:
                pass
            return (s * .3).astype(np.float32)
        if name == 'perc':
            n = int(sr * .1); t = np.linspace(0, .1, n)
            s = np.sin(2 * np.pi * 800 * t) * np.exp(-t * 40)
            s += np.random.randn(n) * np.exp(-t * 50) * .3
            return (s * .5).astype(np.float32)
        if name == 'bass808':
            n = int(sr * 1.); t = np.linspace(0, 1., n)
            f = midi_to_freq(36)
            pe = 1. + .6 * np.exp(-t * 25)
            s = np.sin(2 * np.pi * np.cumsum(f * pe) / sr)
            s = np.tanh(s * 1.8) / np.tanh(1.8) * np.exp(-t * .8)
            return (s * .85).astype(np.float32)
        if name == 'fx':
            n = int(sr * .5)
            s = np.random.randn(n) * np.linspace(0, 1, n) * .3
            return s.astype(np.float32)
        return np.zeros(int(.1 * sr), np.float32)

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
            i_b = 8; o_b = 8; body = tb - i_b - o_b
            vb = body // 4; cb = body // 4
            sec = [('intro', i_b), ('verse', vb + body - 4 * (body // 4)), ('chorus', cb),
                   ('verse', vb), ('chorus', cb), ('outro', o_b)]
        al = sum(b for _, b in sec)
        if al < tb:
            d = tb - al
            for i, (n, b) in enumerate(sec):
                if n == 'verse':
                    sec[i] = (n, b + d); break
        elif al > tb:
            d = al - tb
            for i in range(len(sec) - 2, 0, -1):
                n, b = sec[i]
                r = min(d, b - 2)
                if r > 0:
                    sec[i] = (n, b - r); d -= r
                if d <= 0:
                    break
        return sec

    def _kick_p(self, style, sec, bars):
        spb = 16; tot = bars * spb
        p = np.zeros(tot, np.float32)
        if style in ['dark_trap', 'sad_piano_trap']:
            bases = [[1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0],
                     [1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0]]
        elif style == 'aggressive_trap':
            bases = [[1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0],
                     [1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]]
        elif style == 'drill':
            bases = [[1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
                     [1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0]]
        else:
            bases = [[1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0],
                     [1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0]]
        e = ENERGY.get(sec, .7)
        for bar in range(bars):
            b = bases[bar % len(bases)]
            for s in range(spb):
                idx = bar * spb + s
                if sec == 'intro' and bar < 2:
                    continue
                if b[s]:
                    p[idx] = b[s] * e
                if (bar + 1) % 4 == 0 and s >= 14 and np.random.random() < .4:
                    p[idx] = max(p[idx], .7 * e)
        return p

    def _snare_p(self, style, sec, bars):
        spb = 16; tot = bars * spb
        p = np.zeros(tot, np.float32)
        if style == 'drill':
            b = [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0]
        else:
            b = [0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0]
        e = ENERGY.get(sec, .7)
        for bar in range(bars):
            for s in range(spb):
                idx = bar * spb + s
                if sec == 'intro' and bar < 3:
                    continue
                if b[s]:
                    p[idx] = e
                if sec in ['verse', 'chorus'] and s == 14 and np.random.random() < .3:
                    p[idx] = .4 * e
                if (bar + 1) % 8 == 0 and s >= 12:
                    p[idx] = max(p[idx], .6 * e)
        return p

    def _clap_p(self, style, sec, bars):
        spb = 16; tot = bars * spb
        p = np.zeros(tot, np.float32)
        e = ENERGY.get(sec, .7)
        for bar in range(bars):
            if sec == 'intro' and bar < 3:
                continue
            if style == 'drill':
                p[bar * spb + 4] = .6 * e
                p[bar * spb + 12] = .6 * e
            else:
                p[bar * spb + 8] = .7 * e
        return p

    def _hh_p(self, style, sec, bars):
        spb = 16; tot = bars * spb
        p = np.zeros(tot, np.float32)
        hi = STYLE_CONFIGS.get(style, {}).get('hh_int', .7)
        e = ENERGY.get(sec, .7)
        for bar in range(bars):
            if sec == 'intro' and bar < 1:
                continue
            for s in range(spb):
                idx = bar * spb + s
                if s % 4 == 0:
                    p[idx] = .9 * hi * e
                elif s % 2 == 0:
                    p[idx] = .6 * hi * e
                else:
                    p[idx] = .35 * hi * e
                if sec == 'intro' and np.random.random() < .3:
                    p[idx] = 0
                if sec == 'outro' and np.random.random() < bar / max(bars, 1) * .5:
                    p[idx] = 0
            pe = (bar + 1) % 4 == 0
            he = (bar + 1) % 2 == 0
            if sec == 'chorus' and he:
                for s in range(13, 16):
                    p[bar * spb + s] = -(.5 + (s - 13) * .15) * hi * e
            elif pe:
                for s in range(14, 16):
                    p[bar * spb + s] = -(.5 + (s - 14) * .2) * hi * e
        return p

    def _oh_p(self, style, sec, bars):
        spb = 16; tot = bars * spb
        p = np.zeros(tot, np.float32)
        e = ENERGY.get(sec, .7)
        if sec == 'intro':
            return p
        for bar in range(bars):
            if sec == 'chorus':
                p[bar * spb + 4] = .7 * e
                if bar % 2 == 1:
                    p[bar * spb + 12] = .5 * e
            else:
                if bar % 2 == 0:
                    p[bar * spb + 4] = .6 * e
        return p

    def _perc_p(self, style, sec, bars):
        spb = 16; tot = bars * spb
        p = np.zeros(tot, np.float32)
        e = ENERGY.get(sec, .7)
        if sec in ['intro', 'outro']:
            return p
        for bar in range(bars):
            if np.random.random() < .5:
                p[bar * spb + 6] = .5 * e
            if np.random.random() < .3:
                p[bar * spb + 10] = .4 * e
            if sec == 'chorus' and np.random.random() < .4:
                p[bar * spb + 2] = .35 * e
        return p

    def _bass_notes(self, root, sc, style, sec, bars):
        spb = 16; tot = bars * spb
        ns = np.zeros(tot, np.int32)
        br = root - 24
        ivs = SCALES.get(sc, SCALES['minor'])
        prog = STYLE_CONFIGS.get(style, {}).get('prog', [0, 5, 3, 6])
        kick = self._kick_p(style, sec, bars)
        cn = br
        for bar in range(bars):
            if sec == 'intro' and bar < 2:
                continue
            if bar % 2 == 0:
                pi = (bar // 2) % len(prog)
                dg = prog[pi]
                cn = br + ivs[dg % len(ivs)]
            for s in range(spb):
                idx = bar * spb + s
                if kick[idx] > 0:
                    ns[idx] = cn
                elif s == 0:
                    ns[idx] = cn
            if sec == 'outro':
                for s in range(spb):
                    if s > 0 and s != 8:
                        ns[bar * spb + s] = 0
        return ns

    def _melody_notes(self, root, sc, style, sec, bars):
        spb = 16; tot = bars * spb
        ns = np.zeros(tot, np.int32)
        cfg = STYLE_CONFIGS.get(style, STYLE_CONFIGS['dark_trap'])
        mr = root + (cfg['oct'] - 4) * 12
        sn = scale_notes(mr, sc, 2)
        if not sn:
            return ns
        density = cfg['mel_density']
        plen = 32
        phrase = np.zeros(plen, np.int32)
        mid = len(sn) // 2
        ci = mid
        for step in range(plen):
            bs = step % 16
            hit = False
            if bs % 4 == 0 and np.random.random() < density + .2:
                hit = True
            elif bs % 2 == 0 and np.random.random() < density * .6:
                hit = True
            elif np.random.random() < density * .2:
                hit = True
            if hit:
                r = np.random.random()
                if r < .4:
                    ci = min(ci + 1, len(sn) - 1)
                elif r < .7:
                    ci = max(ci - 1, 0)
                elif r < .85:
                    ci = np.random.randint(max(0, mid - 3), min(len(sn), mid + 4))
                phrase[step] = sn[ci]
        for bar in range(bars):
            if sec == 'intro' and bar < 2:
                continue
            if sec == 'outro' and bar > bars // 2:
                continue
            for s in range(spb):
                src = (bar % 2) * 16 + s
                ns[bar * spb + s] = phrase[src % plen]
                if sec == 'chorus' and ns[bar * spb + s] > 0 and np.random.random() < .2:
                    idx = sn.index(ns[bar * spb + s]) if ns[bar * spb + s] in sn else mid
                    ns[bar * spb + s] = sn[min(idx + 2, len(sn) - 1)]
                if bar % 4 >= 2 and ns[bar * spb + s] > 0 and np.random.random() < .15:
                    idx = sn.index(ns[bar * spb + s]) if ns[bar * spb + s] in sn else mid
                    ns[bar * spb + s] = sn[(idx + np.random.choice([-1, 1])) % len(sn)]
        return ns

    def _chord_notes(self, root, sc, style, sec, bars):
        prog = STYLE_CONFIGS.get(style, {}).get('prog', [0, 5, 3, 6])
        ivs = SCALES.get(sc, SCALES['minor'])
        cr = root + 12
        out = []
        for bar in range(bars):
            if (sec == 'intro' and bar < 2) or (sec == 'outro' and bar >= bars - 2):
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
                rv = abs(v)
                rd = sd / 3
                for r in range(3):
                    rp = pos + int(r * rd * self.sr)
                    vv = rv * (.6 + r * .15)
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
            semi = note - 36
            ps = pitch_sample(samp, semi)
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

    def render_full_beat(self, bpm, dur_sec, style, key_name, scale_name):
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

        for sec_type, bars in structure:
            ss = int(bo * spb * self.sr)
            sn = int(bars * spb * self.sr)
            if bo > 0:
                boundaries.append(bo)

            kick = self._place(self._gs('kick'), self._kick_p(style, sec_type, bars), sd, sn)
            snare = self._place(self._gs('snare'), self._snare_p(style, sec_type, bars), sd, sn)
            clap = self._place(self._gs('clap'), self._clap_p(style, sec_type, bars), sd, sn)
            hh = self._place_hh(self._gs('hihat'), self._hh_p(style, sec_type, bars), sd, sn)
            oh = self._place(self._gs('openhat'), self._oh_p(style, sec_type, bars), sd, sn)
            perc = self._place(self._gs('perc'), self._perc_p(style, sec_type, bars), sd, sn)

            drums = (kick * MIX['kick'] + snare * MIX['snare'] + clap * MIX['clap'] +
                     hh * MIX['hihat'] + oh * MIX['openhat'] + perc * MIX['perc'])

            end = min(ss + sn, tot); al = end - ss
            stems['drums'][ss:end] += drums[:al]

            bass_n = self._bass_notes(root, scale_name, style, sec_type, bars)
            bass_a = self._place_808(self._gs('bass808'), bass_n, sd, sn)
            stems['bass'][ss:end] += bass_a[:al] * MIX['bass808']

            mel = self._render_melody(self._melody_notes(root, scale_name, style, sec_type, bars),
                                      sd, sn, cfg['timbre'], .5)
            ctr = self._render_melody(self._melody_notes(root, scale_name, style, sec_type, bars),
                                      sd, sn, cfg['timbre'], .3)
            stems['melody'][ss:end] += (mel[:al] * MIX['melody'] + ctr[:al] * MIX['counter'])

            chords = self._render_chords(self._chord_notes(root, scale_name, style, sec_type, bars),
                                         spb, sn, 'warm_lead')
            pad = self._render_pad(root, bars * spb, sn)
            stems['harmony'][ss:end] += (chords[:al] * MIX['chords'] + pad[:al] * MIX['pad'])

            bo += bars

        stems['fx'] = self._render_fx(boundaries, tot, spb)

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
        }
        return master, stems, structure, info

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
            s = i * cs; e = min(s + cs, len(audio))
            wf.append(float(np.max(np.abs(audio[s:e]))) if s < len(audio) else 0.)
        return wf
