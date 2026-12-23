# Related problems and possible transformations (23 Dec)

Goal: find known problems that have the same shape as the Elf Calculator. A known problem could give a transformation
into something cheaper to compute, or bring known heuristics. Read PLAN.md first: many obvious ideas are already measured
there, and this note refers to them by experiment number.

## 1. Where things stand (short)

* Score = total instructions over 1,000 puzzles. 850 "big" puzzles (28–32 targets of 47–50 bits, 1–6 starts of about
  10 bits) hold 96 % of it. LB #1 is about 119.4k; our bank, a merge of all public programs, is 124.1k.
* Public methods: merging the best program per puzzle, plateau walks on value sets (triwalk), slow-cooling "grand
  canonical" annealing (fleongg `gcg.cpp`, the best public engine), GPU exact local repair (depth 3–5 MITM), and
  backward beam constructors (far off at 169k).
* Our results so far: repairing existing programs locally or exactly gains nothing (exp 1, 3, 4, 15, 16). The early
  "dictionary" of small numbers is tuned to its targets (exp 22, 22c). Programs are designed backwards (exp 21).
  Number-theory shortcuts are real but too expensive to use (exp 18–20). The leaders probably run a much stronger
  offline annealer.

## 2. What the best programs actually compute (new measurement)

Over all big puzzles in `data/best.csv` (119,591 instructions, 25,518 targets):

| | |
|---|---|
| instructions per target | **4.69** |
| target bits delivered per instruction | **8.2** (counting ceiling ≈ log2(4·48²) ≈ 13.2) |
| bit lengths of computed values | 0–9: 10.8k, 10–19: 26.2k, 20–29: 27.0k, 30–39: 26.1k, 40–49: 17.4k, 50+: 12.2k |
| how the final value is made | **(x·y) ± c: 10,847 (43 %)**, + 5,336, − 4,683, plain × 4,496, / 156 |
| (smaller factor, correction), (x·y) ± c case | most often 5–15 bits and 5–15 bits |

So the main move is **t = k·y ± c**, where k and c are small dictionary-like numbers (5–15 bits) and y is a large
partner of about t/k. The partner is built the same way one level down. Example, scored_0001:
`669885193564743 = 760985 · 880286988 + 1563`, where both factors are one operation away from shared 20- and 30-bit
values. The values form layers of about 10, 20, 30 and 50 bits.

That is a **multiplicative Euclid / mixed-radix descent**. It is the same shape as the "Division" and "Approximation"
heuristics of Bos–Coster for addition sequences, with × in place of doubling.

## 3. Map of related problems

Verdict: **new** = not tried here, worth an experiment. **tried** = covered by an experiment in PLAN.md. **weak** =
the transformation exists but cannot pay off at our sizes (reason given).

| # | known problem | how it maps to ours | known tools | verdict |
|---|---|---|---|---|
| A | **Addition sequences** (an addition chain containing a whole set of numbers; NP-complete, Downey–Leong–Sethi 1981) | ours is an addition sequence with −, ×, / and 48 registers | **Bos–Coster (1989)**: work backwards from the target set and always shrink the largest number, using Approximation (q = p + (q−p) for close q, p), Division (q = k·p), Halving and Lucas. Also continued-fraction chains (Bergeron–Berstel–Brlek) | **new as a move set** (§4.1). Backward beam alone is known to be weak (169k), so use it as an annealer move or proposal, not as a constructor |
| B | **Vectorial addition chains / multi-exponentiation** (Straus, Yao, Pippenger, Olivos) | dual of A (Olivos 1981): any addition sequence for p numbers ↔ a vector chain for one p-vector. Pippenger's bound for p numbers of n bits: n + p·n/log(p·n) + lower-order terms | Pippenger bucket method, Straus windows, transposition principle | **weak** for ×, because the duality is linear. Useful only as a *bound* for the additive correction layer: 32 corrections of 15 bits need about 32·15/log2(480) ≈ 54 additions without ×, far more than the 1–2 per target the programs spend. The corrections are not built additively; they come from the dictionary |
| C | **Multiple constant multiplication (MCM / CMM)** in DSP hardware: compute c₁x…cₙx with as few adders as possible, shifts free | dictionary = MCM "fundamentals"; shifts ↔ our × by a built value (which costs 1 here) | **Hcub** (Voronenko–Püschel), RAG-n, BHM, common-subexpression elimination on CSD digits (Hartley), exact branch-and-bound (Aksoy), **ILP adder graphs (Kumm)** | **tried**: Hcub distance scores (exp 21: the scaffold is invisible step by step); exact ILP over a candidate pool (exp 15, CP-SAT). Still useful: Kumm's ILP chooses *which fundamentals exist* with costs coupled by level, which is the layered formulation in §4.3 |
| D | **Integer complexity / τ(n)**: fewest +,−,× from 1 to reach n (Shub–Smale τ-conjecture, de Melo–Svaiter, Moreira) | single-target version; the best general construction is base-B Horner with precomputed digits, O(log n / log log n) | Horner with a shared radix | **weak**: a shared radix B gives one × and one + per digit per target. For 50 bits and B ≈ 2^12 that is about 8 ops per target vs 4.69 today. Mixed per-target radices (what the programs do) beat it |
| E | **Directed Steiner tree in a hypergraph** (AND-OR graph; values = nodes, operations = hyperedges) | exact model of "pick the cheapest set of values that reaches all targets" | ILP / CP-SAT, shortest-hyperpath heuristics | **tried** (exp 9, 15). Exact over a *given* pool; it cannot make the pool |
| F | **Smallest grammar / straight-line programs for strings** (Re-Pair, Sequitur) | write targets as digit strings in a radix; shared prefixes = shared Horner values | Re-Pair (merge the most frequent pair repeatedly) | **weak**: 32 random 50-bit numbers share only about log2 32 = 5 leading bits. With per-target radices, Re-Pair becomes "find the most frequent (k, c) step", which is §4.1's voting |
| G | **Approximate common divisor (ACD)** from lattice cryptography: xᵢ = qᵢ·p + rᵢ, find p (orthogonal-lattice attack, Howgrave-Graham) | a shared hub p with tᵢ = qᵢ·p + rᵢ | LLL on the orthogonal lattice, Pollard-rho on t−r | **tried as detection** (exp 18–20: groups exist, using them costs 4–6 per target). Not tried as *design*, where p is chosen freely to make qᵢ cheap (§4.2) |
| H | **Integer relations / simultaneous Diophantine approximation** (LLL, PSLQ, Brun / Jacobi–Perron multidimensional continued fractions) | l·tᵢ − k·tⱼ = small would share a partner between two targets | continued fractions, LLL | **weak** for pairs, by counting: with k, l ≤ 2^10 the best residual is about t/2^10 = 2^40, not small. Exp 8 found no relations beyond chance. Sharing must happen one layer deeper, which is G and §4.2 |
| I | **Superoptimisation / program synthesis** (Massalin; STOKE = MCMC over programs; Souper; sketching with SMT or CEGIS) | this competition *is* straight-line superoptimisation with a fixed output set | STOKE-style MCMC with a cost that rewards partial correctness; sketch + solve | **partly tried**: the public annealers are STOKE-like. **New**: "sketch then solve" (§4.3): fix the DAG shape, solve the leaf values algebraically |
| J | **Facility location / set cover with layered costs** | which hubs to open (pay to build), which targets they serve (pay a private chain) | LP rounding, Lagrangian relaxation, local search with open/close/swap moves (very strong in practice) | **new** (§4.3). Exp 16 (joint decoding) is the single-layer version and re-finds the best tails exactly |

Not related in a useful way: Countdown / 24-game solvers (tiny exhaustive searches), modular / CRT encodings (division
is almost never used: 156 of 25k final ops), and the value limit (exp 13: no information).

## 4. Concrete proposals, best first

### 4.1 Bos–Coster multiplicative moves inside the annealer (from A)

Each target, and each partner, is reduced as y = (t ∓ c)/k with k, c in the current dictionary. The new idea is to
**vote across targets**: an intermediate y is worth building when several required values reduce to it, or to values
one op away from it. Moves for the slow-cooling engine:

* *Division move*: for a required value v and a dictionary k, propose y = round(v/k) and c = v − k·y. Accept y when c is
  already present or one op away.
* *Approximation move*: two required values u > v with u − v (or u − k·v) one op from the dictionary are built from each
  other, saving one partner.
* Cost: hash lookups only, so it is cheap enough to try thousands per second. This is "near-miss rebuild" with a
  specific, structured proposal distribution. fleongg reports −4.2 pp from generic near-miss moves on the puzzles with
  ≥ 3.9 instructions per target, so a better proposal distribution is where to look.

**Result (exp 26, 23 Dec):** the single-target Division and Approximation steps turned out to be in `gcg.cpp` already
(`deepH`, near-miss kinds 3/4). The joint two-value version with voting is new; it was implemented in
`src/bc_joint_inc.h` and **had no effect**: −0.19 instructions (se 0.30) over 72 paired 25 s runs. See PLAN.md, exp 26.

### 4.2 Hub design as an approximate-common-divisor problem (from G and H)

**Result (exp 28, 23 Dec): parked.** In the best programs, targets rarely hang on a shared value as t = Q·hub + r
(Q is a program value in 18 % of cases, r in 14 %). With a dictionary built from the starts alone, voting finds no
more hubs for the real targets than for random ones on 8 of 10 puzzles. On the two puzzles with real 4-target hubs,
building and locking a hub, then annealing, returns to the best known length every time and never goes below it.
See PLAN.md, exp 28.

Choose a 25–32-bit hub p so that the quotients qᵢ = round(tᵢ/p) are cheap (one op from the dictionary, e.g. dₐ·d_b or
dₐ ± d_b), and so that the remainders rᵢ = tᵢ − qᵢ·p can be built cheaply from a *shared* mid layer. Detection (exp 18)
asked whether such a p exists by accident. Design inverts this: for each target and each cheap quotient Q from the
dictionary (about 10³–10⁴ choices) the admissible hubs form an interval around tᵢ/Q. Find the p covered by the most
intervals (a sweep line over 32 × 10⁴ intervals takes milliseconds).

* Counting says this alone gives at most 1 to 2 ops per target, because the remainder is as large as p. So it is a way
  to **seed** the annealer with a different basin (exp 5: improvements are new lineages), not a solver in itself.
* **Experiment:** for 20 independent puzzles, build starts as dictionary + best-voted hubs + greedy remainders, run gcg
  from them, and compare against gcg from its own rough starts. Exp 23 shows other basins are usually worse, so the
  test is whether a *designed* basin beats a random one.

### 4.3 Layered facility location / sketch-and-solve (from C, I and J)

**Result (exp 27, 23 Dec): parked.** Re-solving the top layer exactly from a best program's lower layers never beats the
reference (θ = 40: always ties; θ = 30–35: +0…+11). Rebuilding the lower layers for a fixed top from the starts is far
worse (+21…+85). The best programs are a fixed point of the alternation, and the bottom solver is too weak to escape it.
Measured along the way: sharing extends up to the 30–39-bit layer (about half of those values feed two or more
targets), and a target has only 1.8 private values on average. See PLAN.md, exp 27.

The values form layers by size (about 10 → 20 → 30 → 50 bits). Model each layer as facility location:
facilities = candidate values of layer L (generated by the moves in 4.1 and 4.2 from the required values of layer L+1),
opening cost = ops to build the value from layer L−1, service cost = private ops to finish a layer-(L+1) value from the
open ones. Solve from the top down with Lagrangian relaxation or open/close/swap local search, then re-optimise the
lower layer with the upper choices fixed, and alternate. This generalises exp 16 (single layer, exact CP-SAT, re-finds
the best tails) to the whole program. It also addresses the finding that the dictionary has to be tuned to the targets
(exp 22). Biggest open risk: the 48-register limit couples the layers. Exp 2 showed scheduling a foreign DAG from
scratch is hard (890–921 / 1000 fit).

## 5. What I would not spend time on

* Another constructor that works forward step by step (Hcub, greedy, beam), whatever related problem it comes from:
  exp 21 shows the scaffold is invisible to it.
* Detecting hidden structure in the targets (LLL, divisor groups, generator programs): exp 8, 13, 18–20 cover it, and
  the targets of the independent family look random.
* Additive-only machinery (Pippenger / Straus / transposition): it loses to × by a wide margin at 50 bits.

## Sources

Found online on 23 Dec: [Bos–Coster, CWI report](https://ir.cwi.nl/pub/5809/5809D.pdf);
[vectorial addition chains and duality](https://en.wikipedia.org/wiki/Vectorial_addition_chain);
[addition chain bibliography (Bielefeld)](https://wwwhomes.uni-bielefeld.de/achim/addition_chain_bibliography.html);
[Hcub / SPIRAL MCM generator](https://spiral.ece.cmu.edu/mcm/gen.html);
[MCM at minimal hardware cost (Kumm ILP, Aksoy exact)](https://arxiv.org/abs/2210.02742);
[Aksoy et al., 0-1 ILP for exact CSE](https://www.doi.org/10.1145/2429384.2429482).
Cited from memory, not checked online: Downey–Leong–Sethi (NP-completeness), Olivos 1981, Pippenger, Bergeron–Berstel–
Brlek, Shub–Smale / de Melo–Svaiter / Moreira, Howgrave-Graham (ACD), Massalin, STOKE (Schkufza et al.), Re-Pair
(Larsson–Moffat).

## 6. Status after exp 26–28 (23 Dec): the list is exhausted

All three proposals were tested and parked: §4.1 (exp 26, joint Bos–Coster move, −0.19 ± 0.30), §4.3 (exp 27, layered
re-solve: the top layer is optimal given the lower layers, and rebuilding the lower layers costs +21…+85), §4.2 (exp 28,
hubs: nothing beyond chance with a generic dictionary, and seeding never beats the best program). Two more related
problems were checked and dropped:

* **Exact search on the small puzzles** (Countdown solvers, superoptimisation by enumeration). The 150 non-big puzzles
  hold 4,537 instructions. Only 4 of the 171 known gaps are on small puzzles, worth 1–2 instructions each. Exact
  search could prove these programs optimal but could save at most a handful of instructions.
* **Register allocation / pebbling games** (48 registers). In 192 annealing runs (exp 26), only 13 produced value sets
  that did not fit into 48 registers, and all were longer than the best set already found. The register limit does
  not cost the search anything, so a better scheduler has nothing to recover.

Common thread: the best programs are a fixed point for every partial re-solve, seeding or extra move tried here.
What is left is raw search strength on whole programs (slow cooling at much larger scale, e.g. many replicas on a
GPU, or far longer runs), not a transformation into another problem. Practical next step for score, not research:
long slow-cooling runs on the 51 puzzles that still have a published shorter length (73 instructions, `data/gaps.csv`).
