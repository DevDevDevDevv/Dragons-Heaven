"""Measures what dh_sound_test.py recorded of the running game: loudness by the second, peaks, how much is bass, and how far every shot stands out."""
import glob
import os
import wave
import numpy as np

for f in sorted(glob.glob('Saved/Team/agent5/sound/heard/*.wav')):
    w = wave.open(f)
    c, r = w.getnchannels(), w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, c).astype(float).mean(1) / 32768
    if len(x) < r // 4:
        print(os.path.basename(f), 'too short')
        continue
    n = r // 20
    e = 20 * np.log10(np.sqrt(np.add.reduceat(x * x, np.arange(0, len(x) - n + 1, n)) / n) + 1e-6)
    S, q = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / r)
    p = [100 * S[(q >= a) & (q < b)].sum() / S.sum() for a, b in ((20, 150), (150, 600), (600, 2500), (2500, 20000))]
    hits = [i for i in range(2, len(e)) if e[i] - e[i - 2] > 8 and e[i] > -45]
    print('%-14s %4.1f s peak %.2f  quiet %4.0f  middle %4.0f  loud %4.0f dB  bass/low/mid/high %s  strikes %d  over 0.98: %d' % (
        os.path.basename(f)[:-4], len(x) / r, np.abs(x).max(), *np.percentile(e, (10, 50, 98)), '/'.join('%.0f' % v for v in p), len(hits), (np.abs(x) > .98).sum()))
    print('   ', ' '.join('%.0f' % v for v in e[::4]))
