set_option linter.unusedSimpArgs false

def S_odd : Nat → Nat
  | 0 => 0
  | n + 1 => S_odd n + (2 * n + 1)

def S_tri : Nat → Nat
  | 0 => 0
  | n + 1 => S_tri n + (n + 1)

def S_sq : Nat → Nat
  | 0 => 0
  | n + 1 => S_sq n + ((n + 1) * (n + 1))

def S_oblong : Nat → Nat
  | 0 => 0
  | n + 1 => S_oblong n + ((n + 1) * (n + 2))

def S_cube : Nat → Nat
  | 0 => 0
  | n + 1 => S_cube n + ((n + 1) * (n + 1) * (n + 1))

def S_tet : Nat → Nat
  | 0 => 0
  | n + 1 => S_tet n + (S_tri (n + 1))

def S_box3 : Nat → Nat
  | 0 => 0
  | n + 1 => S_box3 n + ((n + 1) * (n + 2) * (n + 3))

def S_simp4 : Nat → Nat
  | 0 => 0
  | n + 1 => S_simp4 n + (S_tet (n + 1))

def S_pent : Nat → Nat
  | 0 => 0
  | n + 1 => S_pent n + (3 * n + 1)

def S_quart : Nat → Nat
  | 0 => 0
  | n + 1 => S_quart n + ((n + 1) * (n + 1) * ((n + 1) * (n + 1)))

def S_geom : Nat → Nat
  | 0 => 0
  | n + 1 => S_geom n + (2 ^ n)

def S_oddcube : Nat → Nat
  | 0 => 0
  | n + 1 => S_oddcube n + ((2 * n + 1) * (2 * n + 1) * (2 * n + 1))

example : S_odd 6 = 36 := by decide
example : S_tri 6 = 21 := by decide
example : S_sq 6 = 91 := by decide
example : S_oblong 6 = 112 := by decide
example : S_cube 6 = 441 := by decide
example : S_tet 6 = 56 := by decide
example : S_box3 6 = 756 := by decide
example : S_simp4 6 = 126 := by decide
example : S_pent 6 = 51 := by decide
example : S_quart 6 = 2275 := by decide
example : S_geom 6 = 63 := by decide
example : S_oddcube 6 = 2556 := by decide
theorem E_odd (n : Nat) : 1 * S_odd n = (n * n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_odd, Nat.pow_succ]
    grind

theorem L_odd (n : Nat) : 1 * S_odd n = (n * n) := by
  have h0 := E_odd n
  grind

theorem E_tri (n : Nat) : 2 * S_tri n = (n + (n * n)) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_tri, Nat.pow_succ]
    grind

theorem L_tri (n : Nat) : 2 * S_tri n = (n + (n * n)) := by
  have h0 := E_tri n
  grind

theorem E_sq (n : Nat) : 6 * S_sq n = (n + (((n + ((n * 1) + ((n * 1) * (n * 1)))) + (n + (n * n))) * n)) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_sq, Nat.pow_succ]
    grind

theorem L_sq (n : Nat) : 6 * S_sq n = (n + (((n + (2 * S_tri (n * 1))) + (2 * S_tri n)) * n)) := by
  have h0 := E_sq n
  have h1 := E_tri (n * 1)
  have h2 := E_tri n
  grind

theorem E_cube (n : Nat) : 4 * S_cube n = ((n + (n * n)) * (n + (n * n))) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_cube, Nat.pow_succ]
    grind

theorem L_cube (n : Nat) : 4 * S_cube n = ((2 * S_tri n) * (2 * S_tri n)) := by
  have h0 := E_cube n
  have h1 := E_tri n
  grind

theorem E_oblong (n : Nat) : 12 * S_oblong n = (n + ((n + n) + (((n + n) + (((n * n) * ((1 * 1) + ((((1 * 1) + (((1 * 1) * 1) + (((1 * 1) * 1) * ((1 * 1) * 1)))) + ((1 * 1) + ((1 * 1) * (1 * 1)))) * (1 * 1)))) + ((n + (((n + ((n * 1) + ((n * 1) * (n * 1)))) + (n + (n * n))) * n)) + (1 * n)))) + (n + (((n + ((n * 1) + ((n * 1) * (n * 1)))) + (n + (n * n))) * n))))) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_oblong, Nat.pow_succ]
    grind

theorem L_oblong (n : Nat) : 12 * S_oblong n = (n + ((n + n) + (((n + n) + (((n * n) * (6 * S_sq (1 * 1))) + ((6 * S_sq n) + (1 * n)))) + (6 * S_sq n)))) := by
  have h0 := E_oblong n
  have h1 := E_sq (1 * 1)
  have h2 := E_sq n
  have h3 := E_sq n
  grind

theorem E_tet (n : Nat) : 24 * S_tet n = (n + ((n + n) + (((n + n) + (((n * n) * ((1 * 1) + ((((1 * 1) + (((1 * 1) * 1) + (((1 * 1) * 1) * ((1 * 1) * 1)))) + ((1 * 1) + ((1 * 1) * (1 * 1)))) * (1 * 1)))) + ((n + (((n + ((n * 1) + ((n * 1) * (n * 1)))) + (n + (n * n))) * n)) + (1 * n)))) + (n + (((n + ((n * 1) + ((n * 1) * (n * 1)))) + (n + (n * n))) * n))))) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have e_odd0 := E_odd k
    have e_odd1 := E_odd (k + 1)
    have e_tri0 := E_tri k
    have e_tri1 := E_tri (k + 1)
    have e_sq0 := E_sq k
    have e_sq1 := E_sq (k + 1)
    have e_cube0 := E_cube k
    have e_cube1 := E_cube (k + 1)
    have e_oblong0 := E_oblong k
    have e_oblong1 := E_oblong (k + 1)
    simp only [S_tet, Nat.pow_succ]
    grind

theorem L_tet (n : Nat) : 24 * S_tet n = (12 * S_oblong n) := by
  have h0 := E_tet n
  have h1 := E_oblong n
  grind

theorem E_box3 (n : Nat) : 16 * S_box3 n = (((n + 1) + (((n + 1) + (n + 1)) + ((((n + 1) + (n + 1)) + ((((n + 1) * (n + 1)) * ((1 * 1) + ((((1 * 1) + (((1 * 1) * 1) + (((1 * 1) * 1) * ((1 * 1) * 1)))) + ((1 * 1) + ((1 * 1) * (1 * 1)))) * (1 * 1)))) + (((n + 1) + ((((n + 1) + (((n + 1) * 1) + (((n + 1) * 1) * ((n + 1) * 1)))) + ((n + 1) + ((n + 1) * (n + 1)))) * (n + 1))) + (1 * (n + 1))))) + ((n + 1) + ((((n + 1) + (((n + 1) * 1) + (((n + 1) * 1) * ((n + 1) * 1)))) + ((n + 1) + ((n + 1) * (n + 1)))) * (n + 1)))))) * n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_box3, Nat.pow_succ]
    grind

theorem L_box3 (n : Nat) : 16 * S_box3 n = ((24 * S_tet (n + 1)) * n) := by
  have h0 := E_box3 n
  have h1 := E_tet (n + 1)
  grind

theorem E_oddcube (n : Nat) : 2 * S_oddcube n + (2 * n * n) = (4 * n * n * n * n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_oddcube, Nat.pow_succ]
    grind

theorem L_oddcube (n : Nat) : 2 * S_oddcube n = ((((12 * S_oblong (n - 1)) * n) + (n * n)) + (n * n)) := by
  cases n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ m =>
    have h0 := E_oddcube (m + 1)
    have h1 := E_oblong ((m + 1) - 1)
    try simp only [Nat.add_sub_cancel] at *
    grind

theorem E_pent (n : Nat) : 2 * S_pent n + (1 * n) = (3 * n * n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_pent, Nat.pow_succ]
    grind

theorem L_pent (n : Nat) : 2 * S_pent n = (((2 * S_oddcube 1) * (1 * S_odd n)) + (2 * S_tri (n - 1))) := by
  cases n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ m =>
    have h0 := E_pent (m + 1)
    have h1 := E_oddcube 1
    have h2 := E_odd (m + 1)
    have h3 := E_tri ((m + 1) - 1)
    try simp only [Nat.add_sub_cancel] at *
    grind

theorem E_simp4 (n : Nat) : 1 * S_simp4 n = (((((n + 1) + (((n + 1) + (n + 1)) + ((((n + 1) + (n + 1)) + ((((n + 1) * (n + 1)) * ((1 * 1) + ((((1 * 1) + (((1 * 1) * 1) + (((1 * 1) * 1) * ((1 * 1) * 1)))) + ((1 * 1) + ((1 * 1) * (1 * 1)))) * (1 * 1)))) + (((n + 1) + ((((n + 1) + (((n + 1) * 1) + (((n + 1) * 1) * ((n + 1) * 1)))) + ((n + 1) + ((n + 1) * (n + 1)))) * (n + 1))) + (1 * (n + 1))))) + ((n + 1) + ((((n + 1) + (((n + 1) * 1) + (((n + 1) * 1) * ((n + 1) * 1)))) + ((n + 1) + ((n + 1) * (n + 1)))) * (n + 1)))))) * n) / (((1 + 1) + (((1 + 1) + (1 + 1)) + ((((1 + 1) + (1 + 1)) + ((((1 + 1) * (1 + 1)) * ((1 * 1) + ((((1 * 1) + (((1 * 1) * 1) + (((1 * 1) * 1) * ((1 * 1) * 1)))) + ((1 * 1) + ((1 * 1) * (1 * 1)))) * (1 * 1)))) + (((1 + 1) + ((((1 + 1) + (((1 + 1) * 1) + (((1 + 1) * 1) * ((1 + 1) * 1)))) + ((1 + 1) + ((1 + 1) * (1 + 1)))) * (1 + 1))) + (1 * (1 + 1))))) + ((1 + 1) + ((((1 + 1) + (((1 + 1) * 1) + (((1 + 1) * 1) * ((1 + 1) * 1)))) + ((1 + 1) + ((1 + 1) * (1 + 1)))) * (1 + 1)))))) * 1)) - (n - n)) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have e_odd0 := E_odd k
    have e_odd1 := E_odd (k + 1)
    have e_tri0 := E_tri k
    have e_tri1 := E_tri (k + 1)
    have e_sq0 := E_sq k
    have e_sq1 := E_sq (k + 1)
    have e_cube0 := E_cube k
    have e_cube1 := E_cube (k + 1)
    have e_oblong0 := E_oblong k
    have e_oblong1 := E_oblong (k + 1)
    have e_tet0 := E_tet k
    have e_tet1 := E_tet (k + 1)
    have e_box30 := E_box3 k
    have e_box31 := E_box3 (k + 1)
    have e_oddcube0 := E_oddcube k
    have e_oddcube1 := E_oddcube (k + 1)
    have e_pent0 := E_pent k
    have e_pent1 := E_pent (k + 1)
    simp only [S_simp4, Nat.pow_succ]
    grind

theorem L_simp4 (n : Nat) : 1 * S_simp4 n = (((16 * S_box3 n) / (16 * S_box3 1)) - (n - n)) := by
  have h0 := E_simp4 n
  have h1 := E_box3 n
  have h2 := E_box3 1
  grind

theorem E_quart (n : Nat) : 30 * S_quart n = ((((((((1 - 1) + (((1 - 1) + (1 - 1)) + ((((1 - 1) + (1 - 1)) + ((((1 - 1) * (1 - 1)) * ((1 * 1) + ((((1 * 1) + (((1 * 1) * 1) + (((1 * 1) * 1) * ((1 * 1) * 1)))) + ((1 * 1) + ((1 * 1) * (1 * 1)))) * (1 * 1)))) + (((1 - 1) + ((((1 - 1) + (((1 - 1) * 1) + (((1 - 1) * 1) * ((1 - 1) * 1)))) + ((1 - 1) + ((1 - 1) * (1 - 1)))) * (1 - 1))) + (1 * (1 - 1))))) + ((1 - 1) + ((((1 - 1) + (((1 - 1) * 1) + (((1 - 1) * 1) * ((1 - 1) * 1)))) + ((1 - 1) + ((1 - 1) * (1 - 1)))) * (1 - 1)))))) * 1) + (1 * 1)) + (1 * 1)) * ((n + (n * n)) * (n + (n * n)))) + (((n + (n * n)) - 1) + (((n + (n * n)) - 1) * ((n + (n * n)) - 1)))) * (1 + (n + n))) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have e_odd0 := E_odd k
    have e_odd1 := E_odd (k + 1)
    have e_tri0 := E_tri k
    have e_tri1 := E_tri (k + 1)
    have e_sq0 := E_sq k
    have e_sq1 := E_sq (k + 1)
    have e_cube0 := E_cube k
    have e_cube1 := E_cube (k + 1)
    have e_oblong0 := E_oblong k
    have e_oblong1 := E_oblong (k + 1)
    have e_tet0 := E_tet k
    have e_tet1 := E_tet (k + 1)
    have e_box30 := E_box3 k
    have e_box31 := E_box3 (k + 1)
    have e_oddcube0 := E_oddcube k
    have e_oddcube1 := E_oddcube (k + 1)
    have e_pent0 := E_pent k
    have e_pent1 := E_pent (k + 1)
    have e_simp40 := E_simp4 k
    have e_simp41 := E_simp4 (k + 1)
    simp only [S_quart, Nat.pow_succ]
    grind
