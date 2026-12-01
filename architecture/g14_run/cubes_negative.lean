def trisum : Nat → Nat
  | 0 => 0
  | n + 1 => trisum n + (n + 1)

def cubesum : Nat → Nat
  | 0 => 0
  | n + 1 => cubesum n + (n + 1) * (n + 1) * (n + 1)

-- lemma from population A (staircases)
theorem tri_lemma (n : Nat) : 2 * trisum n = ((n * n) + n) := by
  induction n with
  | zero => simp [trisum]
  | succ k ih => simp only [trisum]; grind

-- lemma from population B (cubes), stated with A's operator; its proof needs tri_lemma
theorem cube_lemma (n : Nat) : 4 * cubesum n = ((2 * trisum n) * (2 * trisum n)) := by
  induction n with
  | zero => simp [cubesum, trisum]
  | succ k ih =>
    have t := tri_lemma k
    simp only [cubesum, trisum]
    grind

theorem target (n : Nat) : 4 * cubesum n = (n * (n + 1)) * (n * (n + 1)) + 1 := by
  have h1 := cube_lemma n
  have h2 := tri_lemma n
  grind
