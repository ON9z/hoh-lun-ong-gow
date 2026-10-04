# The value you measured must be the value you wrote — ⛔ never **predict** two separately-computed numbers will agree

判据： **before I believe "the number the guard measured = the number that landed on disk" —— are those two the output of the *same function*?**

```
y = f(x)              # ✅ construction: measure and write share this one output ⇒ equality is by definition
assert g(x) == h(x)   # ⛔ prediction: compute in two places, then assert they happen to agree
```

⚠ **Between those two places an intermediary always sits** (newline translation · encoding · compression ·
serialisation · rounding · truncation). ⇒ ⭐ **the difference is exactly what the intermediary did**, and
**it has no symptom at all** ✓

---

## Why

⭐ **The guard and the write it guards stand on the *opposite sides* of an intermediary.**
The guard measures **upstream** (the object is still the string in memory); the write lands **downstream**
(the object has already been rewritten by the intermediary). ⇒ ⚠ **the measuring instrument and the writing
instrument are not measuring the same thing** — and **both numbers get printed, and both look real** ✓

⚠ **The worst property of this family**: **the guard will *silently pass* an object larger than the limit it
announces.** Its number comes out **too small**, and **too small** is **always the passing direction** for a
`≤ limit` criterion ✓ ⇒ ⛔ no alert, no failure, **it looks like it is working every single time** ✓

⚠ And it is usually added **out of good intentions**: ⭐ a hand-added "no more than N bytes" cap,
⚠ with the **measuring convention** and the **writing convention** written out **twice** ⇒
⭐ **two things that were supposed to corroborate each other each computed a different number** ✓

⭐⭐ **⇒ The correct conclusion**: ⭐ **it is not "fix the guard's number"; it is "make measure and write share
one output."** Change the number ⇒ the next time the intermediary shifts a little, you are wrong again;
⭐ **share the output ⇒ the difference does not exist by construction** ✓

**Instance (a single-user, single-machine long-running automation system, 2026-10-05)**:

A cross-session handoff mechanism gave itself an **O(1) guarantee**: **no block over 4096 bytes**.
- ⭐ The **guard** measured `len(text.encode("utf-8"))` —— i.e. the **LF byte count of the string in memory**;
- ⚠ The **write** went through the platform file write (on this machine = Windows), which
  **turns every newline into CRLF**;
- ⚠ And the **`bytes` field registered into the index** used **the guard's number** again.

⇒ ⭐ **three places, two conventions.** Measured consequence:
- the on-disk bytes exceed the guard's number by **exactly [the number of lines]** ⇒ the limit guard
  **silently passes over-limit blocks**;
- measured: **32 of 477 real blocks (6.7%) were over the limit on disk**, exceeding by **3–35** bytes;
- and the **index's `bytes` could never reconcile with the on-disk `stat().st_size`** ⇒ that reconciliation
  stopped being trusted altogether ✓

⚠ **It had been running this way for a long time** — ⛔ not broken by this change; **it was built in this
shape**.

**⇒ The fix (the shape given by external review)**: add **one** function that produces **the byte string
about to be written to disk**:

```
blob = _disk_bytes(text)   # normalise newlines -> encode -> expand to the on-disk shape
guard measures len(blob)   # ⭐ measures this
write writes blob          # ⭐ writes this
index registers len(blob)  # ⭐ registers this
```

⭐ **Equality is no longer asserted — it is constructed** —— "measure == write" is guaranteed by **one
function** ✓

**⇒ Verification (put the guard back to the old convention and see if it goes red)**:
reverting to the LF convention ⇒ **exactly 1 of 5 tests went red** (⛔ not all red ⇒ not a syntax-level
break), reporting `lf=4046 passes · disk=4114 is the real one` ⇒ ⭐ **this assertion has discriminating power** ✓

---

## Criterion (for the next person)

⭐ For any "**guard / limit / quota / checksum / size**", ask three questions:

1. **Where did the value it measures come from?**
2. **Does the write action it guards write the same thing?**
3. ⭐ **Were those two numbers produced by one function, or computed separately in two places?**

⚠ If #3 answers "computed separately" ⇒ **you already have a silent difference**, it just has not fired yet
(⭐ find the intermediary: newline · encoding · compression · serialisation · rounding · truncation · units).

⭐ **There are only two fixes**, ordered by cost:
- ✅ **① Make the write action consume the very thing the guard measured** (construction — preferred; the
  difference does not exist by construction);
- ✅ **② After writing, read the value back off the object that landed on disk** (a direct measure, ⛔ not a
  prediction). ⚠ ② costs a little more, but **it is still "measure", not "predict"**.

⚠ ⛔ **Do not** "tune the guard's formula until the numbers line up" —— that only lines up **this one time** ✓

⚠ **Kindred**: `#16` (a proxy anchor can be wrong in both directions: prefer a direct measure) —— ⭐ **#16
says "do not use a proxy"; this one says "even a direct measure must come from the same output"**;
⚠ `#28` (an intermediary rewrites your text) —— ⭐ **#28 says "the text you wrote gets rewritten"; this one
says "the guard and the object it guards sit on opposite sides of the intermediary"** ——
⚠ and the difference bites even with **no** intermediary at all (e.g. a `hash(json.dumps(x))` guard versus a
writer that emits `indent=2`: the "intermediary" is a **format argument**, not a shell) ✓;
⚠ `#09` (wired is not seen) —— ⭐ **#09 asks "did it really appear in the output"; this one asks "is it the
same number as the thing it guards"** ✓
