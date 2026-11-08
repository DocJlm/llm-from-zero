namespace TicketBook

def refill (n : Nat) : Nat := n + 2

theorem claim : ¬ (∀ n : Nat, refill n = n + 1) := by
  intro h
  have impossible : (2 : Nat) = 1 := h 0
  exact (by decide : (2 : Nat) ≠ 1) impossible

end TicketBook
