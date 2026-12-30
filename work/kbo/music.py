"""KAMOLON — BIR LAGAN BESH OLAM: deterministik musiqa to'shagi (120 BPM, D frigiy)."""
import numpy as np, subprocess
SR = 48000; DUR = 60.0; BPM = 120; B = 60 / BPM
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)

def put(x, t, g=1.0, pan=0.0):
    i = int(t * SR); x = x[:max(0, N - i)]
    if i < 0 or len(x) == 0: return
    L[i:i+len(x)] += x * g * (1 - max(0, pan)); R[i:i+len(x)] += x * g * (1 + min(0, pan))

def tt(d): return np.arange(int(d * SR)) / SR
def hz(n): return 440 * 2 ** ((n - 69) / 12)

def kick():
    t = tt(.45); f = 45 + 110 * np.exp(-t / .03)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t/.16)
def dum():   # doira markazi
    t = tt(.35); f = 90 + 60*np.exp(-t/.02)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.12)*.8
def tek(bright=1.0):  # doira cheti
    t = tt(.12); z = rng.standard_normal(len(t))
    z = np.diff(np.concatenate([[0], z]))  # high-pass
    return (z*.5 + np.sin(2*np.pi*1800*t)*.4) * np.exp(-t/(.018*bright))
def clap():
    t = tt(.25); z = rng.standard_normal(len(t))
    env = sum(np.exp(-np.clip(t-d, 0, None)/.012)*(t >= d) for d in (0, .011, .022)) + .5*np.exp(-t/.08)
    return np.diff(np.concatenate([[0], z]))*env*.5
def hat():
    t = tt(.05); z = np.diff(np.concatenate([[0], rng.standard_normal(len(t))]))
    return z*np.exp(-t/.01)*.35
def bass(n, d):
    t = tt(d); f = hz(n)
    x = np.tanh(2.5*(np.sin(2*np.pi*f*t) + .5*np.sin(2*np.pi*2*f*t)))
    return x*np.minimum(1, t/.005)*np.exp(-t/(d*.8))*np.minimum(1, (d-t)/.02)
def pluck(n, d=.4):
    t = tt(d); f = hz(n)
    x = sum(np.sin(2*np.pi*f*k*t)/k*np.exp(-t*k*6) for k in range(1, 6))
    return x*np.minimum(1, t/.002)*np.exp(-t/.25)
def pad(notes, d):
    t = tt(d); x = 0
    for n in notes:
        for det in (-0.08, 0, 0.08):
            f = hz(n + det); x = x + np.sin(2*np.pi*f*t + 2*np.sin(2*np.pi*.3*t))
    env = np.minimum(1, t/1.2)*np.minimum(1, (d-t)/1.0)
    return x/(len(notes)*3)*env

# D frigiy: D Eb F G A Bb C
BASSLINE = [38, 38, 41, 38, 43, 41, 39, 38]   # yarim beatlar bo'yicha 1 takt (2 s) = 8 x 0.25? -> 8 sakkizlik
MOTIF = [62, 63, 65, 62, 69, 67, 65, 63, 62, 65, 67, 70, 69, 67, 65, 63]

def groove(t0, t1, full=True, alt=False):
    t = t0
    while t < t1 - 1e-6:
        beat = round((t - t0) / B)
        # dum-tek: dum 1-chi va 3-chi, tek oraliqda (doira usuli)
        if beat % 2 == 0: put(kick(), t, .9); put(dum(), t, .35)
        else: put(clap(), t, .45, .1)
        put(tek(), t + B/2, .35, -.3); put(tek(.6), t + B*.75, .2, .3)
        if full: put(hat(), t + B/4, .25, .4); put(hat(), t + B*.75, .25, -.4)
        bi = beat % 4
        for k in range(2):
            n = BASSLINE[(bi*2 + k) % 8] + (2 if alt and bi == 3 else 0)
            put(bass(n, B/2*.95), t + k*B/2, .32)
        if full:
            m = MOTIF[(beat*2) % 16]; put(pluck(m), t, .14, .25)
            put(pluck(MOTIF[(beat*2+1) % 16] + 12), t + B/2, .09, -.25)
        t += B

# 0-0.55 sukut; hook: past drone + siyrak tek
put(pad([26, 38], 4.8), 0.3, .55)
for i in range(8): put(tek(.7), 1.0 + i*B/2, .25*(i % 2 + 1)*.6, (-1)**i*.3)
put(kick(), 3.0, .7); put(kick(), 4.0, .7); put(kick(), 4.5, .8); put(kick(), 4.75, .8)
groove(5.0, 12.0, full=False)
groove(12.0, 32.0, full=True)
groove(32.0, 42.0, full=True, alt=True)
# emotsional: pad + yurak urishi
put(pad([50, 53, 57, 62], 8.2), 41.8, .9)
for k in range(8):
    tb = 42.0 + k*1.0
    put(kick(), tb, .45); put(kick(), tb + .22, .3)
for i in range(16): put(pluck(MOTIF[i % 16] + 12, .6), 42.0 + i*.5, .07, (-1)**i*.3)
# final
groove(50.0, 59.3, full=True)
put(pad([50, 57, 62, 65], 9.6), 50.0, .5)
put(kick(), 59.3, 1.0); put(dum(), 59.3, .6)

mix = np.stack([L, R], 1)
mix /= np.max(np.abs(mix)) + 1e-9; mix *= .85
# oxirgi so'nish
fo = int(.6*SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', 'music.wav'],
               input=mix.astype(np.float32).tobytes(), check=True)
print('music.wav ok')
