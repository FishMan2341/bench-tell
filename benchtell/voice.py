"""One recording in, a timeline of voices out. Audio stays in memory and is never written to disk."""
import subprocess, threading
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

SR = 16000
STEP = 0.32  # seconds per timeline step


def session(path):
    import onnxruntime as ort
    o = ort.SessionOptions()
    o.intra_op_num_threads = o.inter_op_num_threads = 1
    o.log_severity_level = 3
    return ort.InferenceSession(str(path), o, providers=["CPUExecutionProvider"])


def decode(mp3):
    """MP3 bytes to 16 kHz mono int16, through an ffmpeg pipe."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "1", "-i", "pipe:0", "-ac", "1", "-ar", str(SR), "-f", "s16le", "pipe:1"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def feed():
        try:
            p.stdin.write(mp3)
            p.stdin.close()
        except OSError:
            pass
    th = threading.Thread(target=feed)
    th.start()
    parts = []
    while c := p.stdout.read(1 << 21):
        parts.append(np.frombuffer(c[: len(c) // 2 * 2], np.int16))
    th.join()
    p.wait()
    return np.concatenate(parts) if parts else np.empty(0, np.int16)


def _melbank(n=80, nfft=512, lo=20.0, hi=8000.0):
    mel = lambda f: 1127 * np.log(1 + f / 700)
    a, b = mel(lo), mel(hi)
    d = (b - a) / (n + 1)
    f = mel(np.arange(nfft // 2) * SR / nfft)
    w = np.zeros((nfft // 2 + 1, n), np.float32)
    for i in range(n):
        left = a + i * d
        c = left + d
        w[: nfft // 2, i] = np.maximum(0, np.minimum((f - left) / d, (c + d - f) / d))
    return w


MEL, WIN = _melbank(), np.hamming(400).astype(np.float32)
DCT = np.cos(np.pi * np.arange(20)[:, None] * (np.arange(80) + 0.5)[None] / 80).astype(np.float32).T / np.sqrt(40)


def fbank(x):
    """Kaldi-style 80-band log mel energies, 10 ms step."""
    n = 1 + (len(x) - 400) // 160
    out = np.empty((n, 80), np.float16)
    for s in range(0, n, 4000):
        e = min(n, s + 4000)
        seg = x[s * 160:(e - 1) * 160 + 400].astype(np.float32)
        fr = seg[np.arange(e - s)[:, None] * 160 + np.arange(400)[None]]
        fr -= fr.mean(1, keepdims=True)
        fr = np.concatenate([fr[:, :1] * 0.03, fr[:, 1:] - 0.97 * fr[:, :-1]], 1) * WIN
        p = np.abs(np.fft.rfft(fr, 512)) ** 2
        out[s:e] = np.log(np.maximum(p.astype(np.float32) @ MEL, 1.19e-7))
    return out


def speech(x, s, chunk=1875, warm=30, batch=6):
    """Speech probability per 32 ms, run on 60 s chunks with a 1 s warm-up."""
    n = len(x) // 512
    nb = (n + chunk - 1) // chunk
    out = np.zeros((nb, chunk), np.float32)
    sr, off, width = np.array(SR, np.int64), warm * 512 + 64, (chunk + warm) * 512 + 64
    for b0 in range(0, nb, batch):
        bs = range(b0, min(nb, b0 + batch))
        X = np.zeros((len(bs), width), np.float32)
        for k, b in enumerate(bs):
            lo = b * chunk * 512 - off
            seg = x[max(0, lo):min(n * 512, lo + width)]
            o = max(0, -lo)
            X[k, o:o + len(seg)] = seg
        X /= 32768
        st = np.zeros((2, len(bs), 128), np.float32)
        for i in range(chunk + warm):
            o, st = s.run(None, {"input": X[:, i * 512:i * 512 + 576], "state": st, "sr": sr})
            if i >= warm:
                out[b0:b0 + len(bs), i - warm] = o[:, 0]
    return out.reshape(-1)[:n]


def embed(fb, starts, s, length=150, batch=16):
    name = s.get_inputs()[0].name
    out = []
    for i in range(0, len(starts), batch):
        X = fb[np.asarray(starts[i:i + batch])[:, None] + np.arange(length)[None]].astype(np.float32)
        out.append(s.run(None, {name: X - X.mean(1, keepdims=True)})[0])
    E = np.concatenate(out)
    return E / np.linalg.norm(E, axis=1, keepdims=True)


def viterbi(L, switch):
    """Most likely label path when every change of label costs `switch`."""
    n, K = L.shape
    V = L[0].copy()
    B = np.zeros((n, K), np.int16)
    for i in range(1, n):
        b = V.argmax()
        s = V[b] - switch
        B[i] = np.where(V >= s, np.arange(K), b)
        V = np.maximum(V, s) + L[i]
    p = np.empty(n, np.int64)
    p[-1] = V.argmax()
    for i in range(n - 1, 0, -1):
        p[i - 1] = B[i, p[i]]
    return p


def _lda(X, y, K):
    mu = np.array([X[y == k].mean(0) for k in range(K)])
    W = sum((X[y == k] - mu[k]).T @ (X[y == k] - mu[k]) for k in range(K)) / len(X) + 0.05 * np.diag(X.var(0))
    P = np.linalg.inv(W)
    return mu @ P, -0.5 * np.einsum("ij,jk,ik->i", mu, P, mu) + 0.5 * np.log(np.bincount(y, minlength=K) / len(y))


def timeline(mp3, vad, spk, hop=400):
    """Cluster sparse voice prints, then label every 0.32 s with a small classifier trained on this recording alone."""
    x = decode(mp3)
    p = speech(x, vad)
    fb = fbank(x)
    dur = len(x) / SR
    del x
    sp = p > 0.5
    cs = np.concatenate([[0], np.cumsum(sp)])
    frac = lambda a, n: (cs[min(len(sp), int((a + n) / 3.2))] - cs[int(a / 3.2)]) / (n / 3.2)
    st, a = [], 0
    while a + 150 < len(fb):
        if frac(a, 150) > 0.8:
            st.append(a)
            a += hop
        else:
            a += 50
    E = embed(fb, st, spk).astype(np.float16).astype(np.float32)
    E /= np.linalg.norm(E, axis=1, keepdims=True)
    m = len(fb) // 32
    mf = np.concatenate([fb[i:i + 8000].astype(np.float32) @ DCT for i in range(0, len(fb), 8000)])
    D = mf[: m * 32].reshape(m, 32, 20)
    D = np.concatenate([D.mean(1), D.std(1)], 1).astype(np.float16).astype(np.float32)
    lab = fcluster(linkage(E, "average", metric="cosine"), 0.62, "distance")
    big = [c for c in np.unique(lab) if (lab == c).sum() >= 4]
    y = np.array([big.index(c) if c in big else -1 for c in lab])
    ok, st = y >= 0, np.array(st) // 32
    A, b = _lda(np.concatenate([D[st[ok] + o] for o in range(4)]), np.concatenate([y[ok]] * 4), len(big))
    L = (D @ A.T + b) * 0.5
    m = min(len(D), len(sp) // 10)
    s = np.where(sp[: m * 10].reshape(m, 10).mean(1) >= 0.5)[0]
    dl = np.full(m, 255, np.uint8)
    dl[s] = viterbi(L[s], 6.0)
    cen = np.array([E[y == k].mean(0) for k in range(len(big))]).astype(np.float16)
    return dict(dur=np.float32(dur), cen=cen, dl=dl)
