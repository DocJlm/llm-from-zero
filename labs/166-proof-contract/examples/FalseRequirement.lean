namespace TicketBook

def refill (n : Nat) : Nat := n + 2

theorem claim : ∀ n : Nat, refill n = n + 1 := by sorry

end TicketBook
