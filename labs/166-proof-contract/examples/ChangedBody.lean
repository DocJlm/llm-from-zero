namespace TicketBook

def refill (n : Nat) : Nat := 2 + n

theorem addedTwo (n : Nat) : refill n = n + 2 := by exact Nat.add_comm 2 n

end TicketBook
