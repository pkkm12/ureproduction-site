import numpy as np
from scipy import signal
import wave
import struct
import os

SAMPLE_RATE = 44100


def midi_to_freq(midi_note):
    return 440.0 * (2.0 ** ((midi_note - 69) / 12.0))


class TrapBeatEngine:

    def generate_kick(self, velocity=1.0):
        duration = 0.35
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        freq_start = 160
        freq_end = 38
        freq = freq_start * np.exp(-t * 12) + freq_end
        phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
        kick = np.sin(phase)
        envelope = np.exp(-t * 7)
        kick = kick * envelope
        click_n = int(0.004 * SAMPLE_RATE)
        if click_n > 0:
            click = np.random.randn(click_n) * np.exp(-np.linspace(0, 6, click_n))
            kick[:click_n] += click * 0.25
        return kick * 0.9 * velocity

    def generate_snare(self, velocity=1.0):
        duration = 0.22
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        noise = np.random.randn(n)
        noise_env = np.exp(-t * 18)
        noise = noise * noise_env
        tone = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 25)
        snare = noise * 0.65 + tone * 0.35
        try:
            b, a = signal.butter(3, [150 / (SAMPLE_RATE / 2), 9000 / (SAMPLE_RATE / 2)], btype='band')
            snare = signal.lfilter(b, a, snare)
        except Exception:
            pass
        return snare * 0.8 * velocity

    def generate_hihat_closed(self, velocity=1.0):
        duration = 0.06
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        noise = np.random.randn(n)
        envelope = np.exp(-t * 70)
        hihat = noise * envelope
        try:
            b, a = signal.butter(3, 6000 / (SAMPLE_RATE / 2), btype='high')
            hihat = signal.lfilter(b, a, hihat)
        except Exception:
            pass
        return hihat * 0.35 * velocity

    def generate_hihat_open(self, velocity=1.0):
        duration = 0.25
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        noise = np.random.randn(n)
        envelope = np.exp(-t * 12)
        hihat = noise * envelope
        try:
            b, a = signal.butter(3, 5000 / (SAMPLE_RATE / 2), btype='high')
            hihat = signal.lfilter(b, a, hihat)
        except Exception:
            pass
        return hihat * 0.3 * velocity

    def generate_hihat_roll(self, step_duration, velocity=1.0):
        single_dur = step_duration / 3
        roll = np.array([], dtype=np.float64)
        for _ in range(3):
            n = int(SAMPLE_RATE * single_dur)
            t = np.linspace(0, single_dur, n, endpoint=False)
            noise = np.random.randn(n)
            envelope = np.exp(-t * 80)
            hh = noise * envelope
            try:
                b, a = signal.butter(3, 6000 / (SAMPLE_RATE / 2), btype='high')
                hh = signal.lfilter(b, a, hh)
            except Exception:
                pass
            roll = np.concatenate([roll, hh * 0.3 * velocity])
        return roll

    def generate_808(self, midi_note, duration, velocity=1.0):
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        freq = midi_to_freq(midi_note)
        pitch_env = 1.0 + 0.6 * np.exp(-t * 25)
        phase = 2 * np.pi * np.cumsum(freq * pitch_env) / SAMPLE_RATE
        bass = np.sin(phase)
        bass = np.tanh(bass * 1.8) / np.tanh(1.8)
        envelope = np.exp(-t * 0.8)
        bass = bass * envelope
        return bass * 0.85 * velocity

    def generate_melody_note(self, midi_note, duration, velocity=1.0):
        n = int(SAMPLE_RATE * duration)
        t = np.linspace(0, duration, n, endpoint=False)
        freq = midi_to_freq(midi_note)
        w = np.zeros(n, dtype=np.float64)
        for h in range(1, 5):
            w += np.sin(2 * np.pi * freq * h * t) / (h * 1.2)
        if np.max(np.abs(w)) > 0:
            w = w / np.max(np.abs(w))
        attack_n = int(0.01 * SAMPLE_RATE)
        release_n = int(0.08 * SAMPLE_RATE)
        sustain_level = 0.55
        envelope = np.ones(n) * sustain_level
        if attack_n > 0 and attack_n < n:
            envelope[:attack_n] = np.linspace(0, 1, attack_n)
        decay_n = int(0.03 * SAMPLE_RATE)
        if attack_n + decay_n < n:
            envelope[attack_n:attack_n + decay_n] = np.linspace(1, sustain_level, decay_n)
        if release_n > 0 and release_n < n:
            envelope[-release_n:] = np.linspace(sustain_level, 0, release_n)
        w = w * envelope
        return w * 0.25 * velocity

    def generate_fallback_composition(self, bpm, duration_seconds, mood):
        steps_per_beat = 4
        beats_per_bar = 4
        steps_per_bar = steps_per_beat * beats_per_bar
        step_duration = 60.0 / bpm / steps_per_beat
        total_steps = int(duration_seconds / step_duration)
        total_steps = max((total_steps // steps_per_bar) * steps_per_bar, steps_per_bar)
        num_bars = total_steps // steps_per_bar

        kick_base = [1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0]
        snare_base = [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0]
        hihat_base = [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 2]

        mood_configs = {
            "dark": {"key": "C minor", "bass_root": 36, "scale": [0, 3, 5, 7, 10]},
            "melodic": {"key": "A minor", "bass_root": 33, "scale": [0, 3, 5, 7, 10]},
            "hard": {"key": "D minor", "bass_root": 38, "scale": [0, 3, 5, 7, 10]},
            "chill": {"key": "E minor", "bass_root": 40, "scale": [0, 3, 5, 7, 10]},
            "aggressive": {"key": "F minor", "bass_root": 41, "scale": [0, 3, 5, 6, 10]},
        }
        config = mood_configs.get(mood, mood_configs["dark"])

        kick_pattern = []
        snare_pattern = []
        hihat_pattern = []
        bass_notes = []
        melody_notes = []

        for bar in range(num_bars):
            for step in range(steps_per_bar):
                kick_pattern.append(kick_base[step % len(kick_base)])
                snare_pattern.append(snare_base[step % len(snare_base)])
                hh = hihat_base[step % len(hihat_base)]
                if bar % 2 == 1 and step >= 12:
                    hh = 3
                hihat_pattern.append(hh)

                if kick_base[step % len(kick_base)] == 1:
                    bass_notes.append(config["bass_root"])
                elif np.random.random() < 0.15:
                    offset = np.random.choice(config["scale"])
                    bass_notes.append(config["bass_root"] + offset)
                else:
                    bass_notes.append(0)

                if step % 4 == 0 and np.random.random() < 0.4:
                    offset = np.random.choice(config["scale"])
                    melody_notes.append(60 + offset)
                elif step % 2 == 0 and np.random.random() < 0.2:
                    offset = np.random.choice(config["scale"])
                    melody_notes.append(60 + offset)
                else:
                    melody_notes.append(0)

        return {
            "kick_pattern": kick_pattern,
            "snare_pattern": snare_pattern,
            "hihat_pattern": hihat_pattern,
            "bass_notes": bass_notes,
            "melody_notes": melody_notes,
            "key": config["key"],
            "total_steps": total_steps,
            "num_bars": num_bars,
        }

    def synthesize_beat(self, composition, bpm):
        steps_per_beat = 4
        step_duration = 60.0 / bpm / steps_per_beat
        total_steps = composition.get("total_steps", len(composition.get("kick_pattern", [])))
        total_duration = total_steps * step_duration
        total_samples = int(total_duration * SAMPLE_RATE)

        kick_pattern = composition.get("kick_pattern", [])
        snare_pattern = composition.get("snare_pattern", [])
        hihat_pattern = composition.get("hihat_pattern", [])
        bass_notes = composition.get("bass_notes", [])
        melody_notes = composition.get("melody_notes", [])

        mix = np.zeros(total_samples, dtype=np.float64)

        for step in range(total_steps):
            pos = int(step * step_duration * SAMPLE_RATE)

            if step < len(kick_pattern) and kick_pattern[step]:
                sample = self.generate_kick()
                end = min(pos + len(sample), total_samples)
                mix[pos:end] += sample[: end - pos]

            if step < len(snare_pattern) and snare_pattern[step]:
                sample = self.generate_snare()
                end = min(pos + len(sample), total_samples)
                mix[pos:end] += sample[: end - pos]

            if step < len(hihat_pattern):
                hh_val = hihat_pattern[step]
                if hh_val == 1:
                    sample = self.generate_hihat_closed()
                    end = min(pos + len(sample), total_samples)
                    mix[pos:end] += sample[: end - pos]
                elif hh_val == 2:
                    sample = self.generate_hihat_open()
                    end = min(pos + len(sample), total_samples)
                    mix[pos:end] += sample[: end - pos]
                elif hh_val == 3:
                    sample = self.generate_hihat_roll(step_duration)
                    end = min(pos + len(sample), total_samples)
                    mix[pos:end] += sample[: end - pos]

            if step < len(bass_notes) and bass_notes[step] and bass_notes[step] > 0:
                note_dur = step_duration * 2
                sample = self.generate_808(bass_notes[step], note_dur)
                end = min(pos + len(sample), total_samples)
                mix[pos:end] += sample[: end - pos]

            if step < len(melody_notes) and melody_notes[step] and melody_notes[step] > 0:
                note_dur = step_duration * 1.5
                sample = self.generate_melody_note(melody_notes[step], note_dur)
                end = min(pos + len(sample), total_samples)
                mix[pos:end] += sample[: end - pos]

        peak = np.max(np.abs(mix))
        if peak > 0:
            mix = mix / peak * 0.85

        return mix

    def save_wav(self, samples, filepath):
        n = len(samples)
        int_samples = np.clip(samples * 32767, -32768, 32767).astype(np.int16)
        with wave.open(filepath, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(int_samples.tobytes())

    def get_waveform_data(self, samples, num_points=200):
        chunk_size = max(1, len(samples) // num_points)
        waveform = []
        for i in range(num_points):
            start = i * chunk_size
            end = min(start + chunk_size, len(samples))
            if start >= len(samples):
                waveform.append(0.0)
            else:
                chunk = samples[start:end]
                waveform.append(float(np.max(np.abs(chunk))))
        return waveform
