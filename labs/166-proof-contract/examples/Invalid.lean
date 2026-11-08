namespace TicketBook

def refill (n : Nat) : Nat := n + 2

theorem addedTwo (n : Nat) : refill n = n + 2 := by exact True.intro

end TicketBook
