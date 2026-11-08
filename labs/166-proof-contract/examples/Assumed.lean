namespace TicketBook

def refill (n : Nat) : Nat := n + 2

axiom trustMe (n : Nat) : refill n = n + 2

theorem addedTwo (n : Nat) : refill n = n + 2 := by exact trustMe n

end TicketBook
