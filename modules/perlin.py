# fBm (fractional Brownian motion) built on 2D Perlin noise

import math
import random
import numpy as np

# -----------------------------
# Core math helpers
# -----------------------------

def fade(t):
    """
    Quintic 'S-curve' used by Perlin to ease interpolation.
    6t^5 - 15t^4 + 10t^3
    """
    return t*t*t*(t*(t*6 - 15) + 10)

def lerp(a, b, t):
    """Linear interpolation between a and b at fraction t."""
    return a + t * (b - a)

# -----------------------------
# Perlin noise (2D, vectorized)
# -----------------------------

def _make_permutation(seed=None):
    """
    Create a 512-length permutation table (256 repeated twice).
    This is the hash that picks gradient directions per grid corner.
    """
    rng = random.Random(seed)
    perm = list(range(256))
    rng.shuffle(perm)
    return np.array(perm + perm, dtype=int)

# 8 gradient directions for 2D (unit vectors)
_GRADS = np.array([
    [ 1,  0],
    [-1,  0],
    [ 0,  1],
    [ 0, -1],
    [ 1,  1],
    [ 1, -1],
    [-1,  1],
    [-1, -1]
], dtype=float)
_GRADS[4:] /= math.sqrt(2.0)  # normalize diagonals to unit length

def perlin2d(x, y, p):
    """
    Vectorized 2D Perlin noise for arrays x, y of same shape.
    Returns values roughly in [-1, 1].
    """
    # Lattice cell coordinates (integers) and local offsets in cell (floats)
    xi = np.floor(x).astype(int) & 255
    yi = np.floor(y).astype(int) & 255
    xf = x - np.floor(x)
    yf = y - np.floor(y)

    xi1 = (xi + 1) & 255
    yi1 = (yi + 1) & 255

    # Hash the 4 corners to gradient indices
    p_xi  = p[xi]
    p_xi1 = p[xi1]

    aa = p[p_xi  + yi ] % len(_GRADS)  # (i,   j)
    ab = p[p_xi  + yi1] % len(_GRADS)  # (i,   j+1)
    ba = p[p_xi1 + yi ] % len(_GRADS)  # (i+1, j)
    bb = p[p_xi1 + yi1] % len(_GRADS)  # (i+1, j+1)

    # Pick gradient vectors for each corner
    gaa = _GRADS[aa]
    gab = _GRADS[ab]
    gba = _GRADS[ba]
    gbb = _GRADS[bb]

    # Corner-to-point vectors & their dot products with the gradients
    n00 = gaa[..., 0]*xf      + gaa[..., 1]*yf
    n10 = gba[..., 0]*(xf-1)  + gba[..., 1]*yf
    n01 = gab[..., 0]*xf      + gab[..., 1]*(yf-1)
    n11 = gbb[..., 0]*(xf-1)  + gbb[..., 1]*(yf-1)

    # Smooth interpolation inside the cell
    u = fade(xf)
    v = fade(yf)

    x1 = lerp(n00, n10, u)
    x2 = lerp(n01, n11, u)
    n  = lerp(x1,  x2,  v)
    return n

# -----------------------------
# fBm (fractional Brownian motion) on top of Perlin
# -----------------------------

def perlin(size=512, scale=128.0, octaves=6, lacunarity=2.0, gain=0.5, seed=None):
    """
    Generate 2D fBm (sum of multiple Perlin 'octaves').
      shape: (height, width) of output
      scale: larger -> smoother base frequency (pixels per Perlin cell)
      octaves: number of layers to sum
      lacunarity: frequency multiplier per octave (usually ~2.0)
      gain: amplitude multiplier per octave (usually ~0.5)
      seed: RNG seed for reproducibility
    Returns a float array roughly in [-1, 1]; you can rescale to [0, 1] for display.
    """
    p = _make_permutation(seed)

    # Base coordinate grid; dividing by 'scale' sets the base frequency
    xs = np.arange(size, dtype=float) / scale
    X, Y = np.meshgrid(xs, xs)

    total = np.zeros((size, size), dtype=float)
    amp = 1.0
    freq = 1.0
    amp_sum = 0.0

    for _ in range(octaves):
        total += perlin2d(X * freq, Y * freq, p) * amp
        amp_sum += amp
        amp *= gain          # decrease amplitude
        freq *= lacunarity   # increase frequency

    return total / amp_sum  # normalize by total amplitude so output stays in a stable range

