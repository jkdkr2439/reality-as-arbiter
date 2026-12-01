"""G16 frozen benchmark: premises only. Each problem is a stack of layers; layer k (k >= 1) is a set of points that
the substrate COUNTS. The organism must find c * (total points of the first n layers) as an expression in its own
grammar; no closed form appears anywhere in this lab. `lean` is the same premise written for the kernel: the layer
added at step n -> n + 1 (i.e. layer k = n + 1). `deps`: premise definitions this premise refers to.
"""

def points_line(k): return [(i,) for i in range(k)]
def points_L(k): return [(i, 0) for i in range(k)] + [(0, j) for j in range(1, k)]            # odd gnomon
def points_square(k): return [(i, j) for i in range(k) for j in range(k)]
def points_rect(a, b): return [(i, j) for i in range(a) for j in range(b)]
def points_cube(k): return [(i, j, l) for i in range(k) for j in range(k) for l in range(k)]
def points_triangle(k): return [(i, j) for i in range(k) for j in range(i + 1)]
def points_tetra(k): return [(i, j, l) for i in range(k) for j in range(i + 1) for l in range(j + 1)]
def points_box3(k): return [(i, j, l) for i in range(k) for j in range(k + 1) for l in range(k + 2)]
def points_pent_gnomon(k): return [(i, s) for s in range(3) for i in range(k - 1 if s else k)][: 3 * k - 2]
def points_hyper4(k): return [(i, j, l) for i in range(k) for j in range(k) for l in range(k * k)]
def points_doubling(k): return [(i,) for i in range(2 ** (k - 1))]
def points_odd_cube(k): m = 2 * k - 1; return [(i, j, l) for i in range(m) for j in range(m) for l in range(m)]

PROBLEMS = {                       # name: (layer point set, lean layer term at k = n + 1, deps)
    'odd':    (points_L,                lambda: '(2 * n + 1)', []),
    'tri':    (points_line,             lambda: '(n + 1)', []),
    'sq':     (points_square,           lambda: '((n + 1) * (n + 1))', []),
    'oblong': (lambda k: points_rect(k, k + 1), lambda: '((n + 1) * (n + 2))', []),
    'cube':   (points_cube,             lambda: '((n + 1) * (n + 1) * (n + 1))', []),
    'tet':    (points_triangle,         lambda: '(S_tri (n + 1))', ['tri']),
    'box3':   (points_box3,             lambda: '((n + 1) * (n + 2) * (n + 3))', []),
    'simp4':  (points_tetra,            lambda: '(S_tet (n + 1))', ['tet']),
    'pent':   (points_pent_gnomon,      lambda: '(3 * n + 1)', []),
    'quart':  (points_hyper4,           lambda: '((n + 1) * (n + 1) * ((n + 1) * (n + 1)))', []),
    'geom':   (points_doubling,         lambda: '(2 ^ n)', []),
    'oddcube': (points_odd_cube,        lambda: '((2 * n + 1) * (2 * n + 1) * (2 * n + 1))', []),
}
ORDER = list(PROBLEMS)             # definition order (deps first)


def count(name, n):
    """substrate: count the points of layers 1..n."""
    return sum(len(PROBLEMS[name][0](k)) for k in range(1, n + 1))
