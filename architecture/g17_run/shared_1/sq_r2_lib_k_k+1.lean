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
theorem L_odd (n : Nat) : 1 * S_odd n = (n * n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_tri (n : Nat) : 2 * S_tri n = (n + (n * n)) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_oblong (n : Nat) : 3 * S_oblong n = ((n * (2 * S_tri n)) + ((1 * S_odd n) + (n + (2 * S_tri n)))) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have h_OP_odd := L_odd k
    have h_OP_tri := L_tri k
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_tet (n : Nat) : 6 * S_tet n = (3 * S_oblong n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have h_OP_odd := L_odd k
    have h_OP_tri := L_tri k
    have h_OP_oblong := L_oblong k
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_box3 (n : Nat) : 4 * S_box3 n = (n * (3 * S_oblong (1 + n))) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have h_OP_odd := L_odd k
    have h1_OP_odd := L_odd (k + 1)
    have h_OP_tri := L_tri k
    have h1_OP_tri := L_tri (k + 1)
    have h_OP_oblong := L_oblong k
    have h1_OP_oblong := L_oblong (k + 1)
    have h_OP_tet := L_tet k
    have h1_OP_tet := L_tet (k + 1)
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_simp4 (n : Nat) : 24 * S_simp4 n = (4 * S_box3 n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have h_OP_odd := L_odd k
    have h_OP_tri := L_tri k
    have h_OP_oblong := L_oblong k
    have h_OP_tet := L_tet k
    have h_OP_box3 := L_box3 k
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_sq (n : Nat) : 24 * S_sq n = (3 * S_oblong (n + n)) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have h_OP_odd := L_odd k
    have h1_OP_odd := L_odd (k + 1)
    have h_OP_tri := L_tri k
    have h1_OP_tri := L_tri (k + 1)
    have h_OP_oblong := L_oblong k
    have h1_OP_oblong := L_oblong (k + 1)
    have h_OP_tet := L_tet k
    have h1_OP_tet := L_tet (k + 1)
    have h_OP_box3 := L_box3 k
    have h1_OP_box3 := L_box3 (k + 1)
    have h_OP_simp4 := L_simp4 k
    have h1_OP_simp4 := L_simp4 (k + 1)
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind
