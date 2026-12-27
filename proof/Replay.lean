import Approval

/-! Emit decisions for short traces. The wire format uses chronological order. -/
open J7

def events : List (String × Event) :=
  [("withdraw", .withdraw), ("renew", .renew), ("revision", .revision),
   ("remove", .remove), ("roster", .roster), ("block", .block), ("policy", .policy),
   ("gap", .gap), ("reconcile", .reconcile), ("unrelated", .unrelated),
   ("expiry", .expiry), ("tick", .tick)]

def emit (trace : List (String × Event)) : IO Unit := do
  let names := String.intercalate "," (trace.map Prod.fst)
  let steps := trace.map Prod.snd
  let last := steps.reverse
  for cut in [0:steps.length + 1] do
    let prior := (steps.take cut).reverse
    let recent := (steps.drop cut).reverse
    IO.println <| String.intercalate "\t" [
      names, toString cut, toString (valid (state prior)), toString (valid (state last)),
      toString (scalar prior), toString (scalar last),
      toString (scopedKey last), toString (conventional last),
      toString (allows scalar prior recent)]

def main : IO Unit := do
  emit []
  for a in events do
    emit [a]
    for b in events do
      if !(a.2 == .expiry && b.2 == .tick) then
        emit [a, b]
