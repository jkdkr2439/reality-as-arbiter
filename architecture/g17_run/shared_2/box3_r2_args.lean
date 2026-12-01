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

theorem L_tri (n : Nat) : 2 * S_tri n = ((1 * S_odd n) + n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_oblong (n : Nat) : 3 * S_oblong n = ((2 * S_tri (n + (1 * 1))) * n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have h_OP_odd := L_odd k
    have h1_OP_odd := L_odd (k + 1)
    have h_OP_tri := L_tri k
    have h1_OP_tri := L_tri (k + 1)
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_cube (n : Nat) : 4 * S_cube n = (1 * S_odd (2 * S_tri n)) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have a0 := L_odd (2 * S_tri k)
    have a1 := L_tri (2 * S_tri k)
    have a2 := L_oblong (2 * S_tri k)
    have a3 := L_odd (2 * S_tri (k + 1))
    have a4 := L_tri (2 * S_tri (k + 1))
    have a5 := L_oblong (2 * S_tri (k + 1))
    have a6 := L_odd k
    have a7 := L_tri k
    have a8 := L_oblong k
    have a9 := L_odd (k + 1)
    have a10 := L_tri (k + 1)
    have a11 := L_oblong (k + 1)
    simp only [S_cube]
    grind

theorem L_tet (n : Nat) : 6 * S_tet n = (3 * S_oblong n) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have h_OP_odd := L_odd k
    have h_OP_tri := L_tri k
    have h_OP_oblong := L_oblong k
    have h_OP_cube := L_cube k
    simp only [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
    grind

theorem L_box3 (n : Nat) : 4 * S_box3 n = (n * (6 * S_tet ((1 * 1) * (1 + n)))) := by
  induction n with
  | zero => first | decide | simp [S_odd, S_tri, S_sq, S_oblong, S_cube, S_tet, S_box3, S_simp4, S_pent, S_quart, S_geom, S_oddcube]
  | succ k ih =>
    have a0 := L_odd ((1 * 1) * (1 + k))
    have a1 := L_tri ((1 * 1) * (1 + k))
    have a2 := L_oblong ((1 * 1) * (1 + k))
    have a3 := L_cube ((1 * 1) * (1 + k))
    have a4 := L_tet ((1 * 1) * (1 + k))
    have a5 := L_odd ((1 * 1) * (1 + (k + 1)))
    have a6 := L_tri ((1 * 1) * (1 + (k + 1)))
    have a7 := L_oblong ((1 * 1) * (1 + (k + 1)))
    have a8 := L_cube ((1 * 1) * (1 + (k + 1)))
    have a9 := L_tet ((1 * 1) * (1 + (k + 1)))
    have a10 := L_odd k
    have a11 := L_odd (k + 1)
    have a12 := L_tri k
    have a13 := L_tri (k + 1)
    have a14 := L_oblong k
    have a15 := L_oblong (k + 1)
    have a16 := L_cube k
    have a17 := L_cube (k + 1)
    have a18 := L_tet k
    have a19 := L_tet (k + 1)
    simp only [S_box3]
    grind
