namespace TicketBook

def refill (n : Nat) : Nat := n + 2

theorem refill_eq (n : Nat) : refill n = n + 2 := by rfl

theorem addedTwo (n : Nat) : refill n = n + 2 := by exact refill_eq n

end TicketBook
