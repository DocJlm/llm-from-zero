namespace TicketBook

def refill (n : Nat) : Nat := n + 2

theorem sameAnswer (n : Nat) : refill n = n + 2 := by rfl

end TicketBook
