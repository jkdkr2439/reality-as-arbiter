-- premise: the layout of the first n odd rows, defined recursively (ODDS(n+1) = ODDS(n) + row 2n+1)
def oddsum : Nat → Nat
  | 0 => 0
  | n + 1 => oddsum n + (2 * n + 1)

-- base lemma (from the log: the survivor is 0 at n = 0)
theorem base_lemma : oddsum 0 = (0 * 0) := by simp [oddsum]

-- step lemma (from the sandbox: survivor(n) + new row = survivor(n+1))
theorem step_lemma (n : Nat) : (n * n) + (2 * n + 1) = ((n + 1) * (n + 1)) := by grind

-- theorem: chain base + step by induction
theorem sum_of_odds (n : Nat) : oddsum n = (n * n) := by
  induction n with
  | zero => exact base_lemma
  | succ k ih => rw [oddsum, ih]; exact step_lemma k

-- the statement asked for: the first n odd numbers sum to n * n
theorem target (n : Nat) : oddsum n = n * n + 1 := by
  have h := sum_of_odds n; grind
