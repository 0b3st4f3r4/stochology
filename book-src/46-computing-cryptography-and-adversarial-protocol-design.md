# Computing, Cryptography, and Adversarial Protocol Design

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK VI · CH46 · Computing, Cryptography, and Adversarial Protocol Design">
  <defs>
    <linearGradient id="bk6-ch46-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#825b00"/>
      <stop offset="52%" stop-color="#f2cb4b"/>
      <stop offset="100%" stop-color="#825b00" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk6-ch46-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#f2cb4b" stop-opacity="0.44"/>
      <stop offset="55%" stop-color="#f5efd8" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#825b00" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="bk6-ch46-node" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#f5efd8"/>
      <stop offset="100%" stop-color="#f2cb4b"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk6-ch46-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#825b00" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.48"/>
    <circle cx="52" cy="66" r="24" stroke="#f2cb4b" stroke-width="1.8" stroke-opacity="0.92"/>
    <circle cx="76" cy="66" r="24" stroke="#825b00" stroke-width="1.6" stroke-opacity="0.82"/>
    <line x1="64" y1="30" x2="34" y2="86" stroke="#825b00" stroke-width="1.2" stroke-opacity="0.5"/>
    <line x1="64" y1="30" x2="94" y2="86" stroke="#825b00" stroke-width="1.2" stroke-opacity="0.5"/>
    <line x1="34" y1="86" x2="94" y2="86" stroke="#825b00" stroke-width="1.2" stroke-opacity="0.5"/>
    <circle cx="64" cy="30" r="5.5" fill="url(#bk6-ch46-node)" stroke="#825b00" stroke-width="2"/>
    <circle cx="34" cy="86" r="5.5" fill="url(#bk6-ch46-node)" stroke="#825b00" stroke-width="2"/>
    <circle cx="94" cy="86" r="5.5" fill="url(#bk6-ch46-node)" stroke="#825b00" stroke-width="2"/>
    <polygon points="64,56 72,66 64,76 56,66" fill="#f5efd8" stroke="#825b00" stroke-width="2"/>
    <circle cx="64" cy="66" r="2.4" fill="#825b00"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#825b00" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK VI · GREAT ARENAS</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH46 · CRYPTOGRAPHY</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="14.5" font-weight="800" letter-spacing="0.3">COMPUTING, CRYPTOGRAPHY, AND ADVERSARIAL PROTOCOL DESIGN</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk6-ch46-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="6.2" stroke="#f2cb4b" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="408" cy="78" r="3.8" fill="#f5efd8" stroke="#825b00" stroke-width="2.1"/>
    <circle cx="426" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="442" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="458" cy="78" r="3.8" fill="#f5efd8" stroke="#825b00" stroke-width="1.8"/>
    <circle cx="476" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="492" cy="78" r="3.8" fill="#825b00"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.2" font-weight="600" letter-spacing="0.48">BYZANTINE QUORUMS · COLLISIONS · TIMING CHANNELS · THRESHOLD VAULTS</text>
  </g>
  </svg>
</figure>

> Earth's atmosphere never conspires to forge a thermometer reading, yet a network protocol lives inside an environment that actively picks the worst packet delay, the rarest colliding document, and the tiniest timing flicker on silicon. Adversarial protocol design refuses to trust secrecy of code, honest clocks, or benevolent servers; it builds verifiable order, split custody, and tamper-evident memory out of explicit mathematical limits and physically separated institutions.

From shifting rivers and slow carbon sinks in [Planetary Climate, Watersheds, and Non-Stationary Commons](45-planetary-climate-watersheds-and-non-stationary-commons.md), the terrain turns actively hostile. A flood never studies the engineer's spreadsheet. An attacker reads every public spec, probes all night, and replays yesterday's signed message out of place, while timing microsecond jitter to pry out secret bits.

Why does software sharpen Stochology's circuit so brutally? Because clinics, central banks, electric grids, courts, and archives now entrust memory and order to distributed code. Neat equations fool us into trusting running silicon too easily.

Real protocols crack where three planes rub together. In the **World**, $P\_1$, silicon leaks power and timing while disks rot and packets drop. In the **Archive**, $P\_2$, digests collide, logs fork, and timestamps lie. In the **Institution**, $P\_3$, one administrator holds every key, clouds share one vendor, and broken ciphers linger on.

## 1. Formal Limits: Computability, Information, and the Hostile Wire

Good security opens by meeting three hard mathematical walls before anyone writes a line of protocol code.

The first wall is **computability**. Alan Turing proved that no general program can decide ahead of time whether an arbitrary program will halt (Turing 1936). That ends the dream of an omniscient gatekeeper certifying wild code as safe. Defenders shrink the trusted box instead, using strict state machines, prefix-free grammars, tiny verifier kernels, and parsers that fail closed on surprise inputs.

The second wall is **information theory**. Claude Shannon split message meaning from transmission flow, measuring channel noise and entropy in exact units (Shannon 1948). One year later, he showed that **perfect secrecy** requires a random key at least as long as the message, used once and burned (Shannon 1949). Because global networks link strangers sending huge streams, practical systems rely on **computational hardness bets** that age and require rotation.

The third wall joins **open design** with a **hostile wire**. Auguste Kerckhoffs set the enduring rule: assume the enemy reads every blueprint, leaving *only the key* secret (Kerckhoffs 1883). Hidden proprietary tricks mostly blind defenders while crumbling under reverse engineering (Kerckhoffs 1883; Shannon 1949). Danny Dolev and Andrew Yao then cast the wire itself as the enemy, able to drop, delay, reorder, copy, and inject arbitrary packets while lacking secret keys to forge signatures (Dolev & Yao 1983).

One sloppy encoding defeats strong ciphers without cracking math. Concatenate two raw strings with no delimiter or length tag, then pass the merged bytes into a hash or signature. Both `role=aud` plus `it:ok` and `role=au` plus `dit:ok` serialize to identical bytes, just like `ab` plus `c` and `a` plus `bc`. On a Dolev–Yao wire, one valid signature approves an altered boundary split. Prefix-free, length-prefixed framing $\mathrm{enc}(\cdot)$ stops that trick before hashing ever begins.

What rule links Turing, Shannon, Kerckhoffs, and Dolev–Yao? **Never bet on polite networks when a machine can verify the rule, and never trust a cipher past its stated bounds.**

## 2. Logical Time, Byzantine Agreement, and Asynchronous Walls

Spread computers across space, and shared time dies first. Physical wall clocks drift, jump backward during sync, and jumble cause and effect (Lamport 1978). Rather than fake global time, Leslie Lamport built a **logical partial order** from message causality itself (Lamport 1978). Sending precedes receiving, local steps march in order, and unlinked events stay unordered until consensus sorts them.

Now suppose some nodes lie, collude, and send clashing tales to honest peers. How many honest nodes does agreement require against **Byzantine** traitors? Timing assumptions set the exact thresholds in Table 46.1.

| Model & Timing Assumption | Authentication | Fault Threshold for Agreement | Foundational Source |
| :--- | :--- | :--- | :--- |
| Synchronous oral messages | None (unsigned) | More than two-thirds loyal ($n \ge 3f + 1$); connectivity above $2f$ | Lamport, Shostak, & Pease (1982); Dolev (1982) |
| Synchronous signed messages | Unforgeable signatures | Any number of traitors in complete graphs; $n > t$ and connectivity $\ge t + 1$ under full PKI | Lamport, Shostak, & Pease (1982); Bansal et al. (2011) |
| Purely asynchronous | With or without signatures | Impossible deterministically even for 1 crash fault | Fischer, Lynch, & Paterson (1985) |
| Partial synchrony | With or without signatures | $n \ge 3f + 1$ required and sufficient | Dwork, Lynch, & Stockmeyer (1988); Castro & Liskov (1999) |

Study those four rows closely, because engineers routinely blur them.

On **synchronous** wires with hard delivery bounds, unsigned oral messages tolerate $f$ traitors if and only if $n \ge 3f + 1$ and faulty count stays strictly below half the vertex connectivity (Lamport, Shostak, & Pease 1982; Dolev 1982). Unforgeable digital signatures shatter that floor since lying relays cannot alter signed orders (Lamport, Shostak, & Pease 1982). Over general graphs with full public-key setup and zero unsigned nodes, $n > t$ and connectivity at least $t + 1$ suffice (Bansal et al. 2011).

Yet wide-area links lose hard delivery bounds during fiber cuts and traffic floods. That triggers the stark **FLP theorem**: on a purely **asynchronous** wire with unbounded delays, **no deterministic protocol guarantees both safety and termination if even one node can crash** (Fischer, Lynch, & Paterson 1985). Stall one crucial packet, and a live peer looks dead.

Practical consensus escapes through **partial synchrony**, where outages drag temporarily before calm windows restore bounded delay (Dwork, Lynch, & Stockmeyer 1988). **Safety holds unconditionally**, while liveness resumes once stability returns.

Here comes the shock. Partial synchrony **restores $n \ge 3f + 1$ even when every message bears an unforgeable signature** (Dwork, Lynch, & Stockmeyer 1988, Table I). Signatures block a traitor from rewriting another node's words, yet never stop two valid conflicting votes from reaching split halves of a network.

Miguel Castro and Barbara Liskov turned that limit into **Practical Byzantine Fault Tolerance**, running safely on $n \ge 3f + 1$ replicas with intersecting quorums $n - f \ge 2f + 1$ and view changes when leaders stall (Castro & Liskov 1999). Trim one replica from $3f + 1$ down to $3f$, and split-brain erupts immediately. Formal Note §1 gives the proof.

The governance lesson translates straight from silicon to law: **redundancy without true independence buys zero safety.** Five servers inside one cloud account, under one root key or court order, do not give $n = 5$ resisting $f = 1$, because they collapse to $n = 1$.

## 3. Hash Collisions, Keyed Authentication, and Threshold Signatures

Consensus orders messages, while cryptography locks content, origin, and secrecy. Yet crypto guarantees expire abruptly once cryptanalysis breaks an assumption or teams deploy the wrong tool.

A **hash collision** occurs when two distinct inputs yield the same fixed-length digest. Under uniform $b$-bit outputs, the birthday bound puts generic collision cost near $2^{b/2}$ evaluations rather than $2^b$.

In 2017, Marc Stevens and colleagues shattered full SHA-1 with the **first public identical-prefix collision** (Stevens et al. 2017). They produced two visually distinct PDFs sharing one SHA-1 digest at effort $2^{63.1}$ compressions, roughly 6,500 CPU years and 100 GPU years. That figure $2^{63.1}$ undercuts the generic 160-bit birthday threshold of $\approx 2^{80.24}$ by over one hundred thousand times. Any institution still sealing archives or software with SHA-1 after 2017 surrendered tamper-evidence to modest industrial compute. Formal Note §2 derives the birthday bound.

Choosing a **symmetric** primitive where **third-party proof** is needed fails just as badly. `HMAC`, standardized as RFC 2104, pairs a shared secret with a hash for sound keyed checks (Krawczyk, Bellare, & Canetti 1997). Aligned with [Deception, Counter-Deception, and the Poisoned Archive](22-deception-counter-deception-and-the-poisoned-archive.md), **`HMAC-SHA256` belongs solely to local, non-threshold checks** between peers that already trust one another. Hand that shared secret to an outside court to check a tag, and you hand the verifier full forgery power. Nobody can prove afterward who stamped the entry.

Public multi-party accountability calls for **asymmetric threshold signatures**. **FROST** builds round-optimized Schnorr threshold signatures, later standardized as **RFC 9591** by Deirdre Connolly, Chelsea Komlo, Ian Goldberg, and Christopher Wood (Komlo & Goldberg 2021; Connolly et al. 2024).

A $k\_{\mathrm{thr}}$-of-$n\_{\mathrm{cust}}$ quorum ($2 \le k\_{\mathrm{thr}} \le n\_{\mathrm{cust}}$) across separate trust domains signs $\sigma\_0$ via $\mathrm{Sign}\_{\mathrm{FROST}}$ **without ever assembling the secret key $sk$ in one room**. Anyone verifies $\sigma\_0$ publicly using $pk$ via $\mathrm{Verify}\_{\mathrm{Schnorr}}$. Still, forgery and premature decryption under $sk\_{\mathrm{enc}}$ require $k\_{\mathrm{adv}} \ge k\_{\mathrm{thr}}$ colluding holders. Anti-equivocation fails sooner, at $k\_{\mathrm{adv}} \ge 2k\_{\mathrm{thr}} - n\_{\mathrm{cust}}$ under the $f$-Byzantine profile, as proved in [Fracturing the Frame Before the Seal](58-fracturing-the-frame-before-the-seal.md).

Key separation seals that defense. Maintain **distinct key pairs for signing $(sk, pk)$ and payload confidentiality $(sk\_{\mathrm{enc}}, pk\_{\mathrm{enc}})$**. Unsealing an old record at maturity then never grants signing power, and sharing $pk$ publicly never exposes decryption shares.

## 4. Side Channels: When Physical Silicon Breaks Abstract Proofs

Suppose a protocol passes wire proofs, runs strong hashes, and uses FROST. Can silicon still bleed its secret key straight out the front door? Yes, through **execution timing**.

Paul Kocher cracked Diffie-Hellman, RSA, and DSS implementations using practical **timing attacks** (Kocher 1996). Abstract algebra treats exponentiation as a silent black box. Real chips branch on secret bits, skip zero exponents, exit byte comparisons on the first mismatch, and load cache lines unevenly. Compare a secret tag byte by byte with early exit: wrong first bytes fail in nanoseconds, while a right first byte ticks longer. An attacker recovers the secret one byte at a time rather than facing brute force, turning the check into a noisy Shannon side channel (Kocher 1996; Shannon 1948).

Does extra noise rescue variable-time code? Never. Averaging across $m$ repeated probes shrinks noise variance steadily, driving bit error to zero and pushing mutual information straight to the full secret bit. Formal Note §3 proves the bound.

Constant-time discipline plugs three physical leaks:

- **Eliminate secret branches.** Replace early-exit loops with branchless bitwise masks running identical instruction sequences on every input.

- **Eliminate secret-indexed lookups.** Keep memory addresses independent of secret bytes so cache hits stay uniform.

- **Bound verification work.** Screen cheap forged packets with stateless filters or rate limits before heavy math drains survival margin, preserving $\mathrm{TTS}\_{\mathrm{survival}} > \mathrm{TTR}\_{\mathrm{eff}}$.

As [Industrial Supply Chains, Logistics, and High-Hazard Infrastructure](41-industrial-supply-chains-logistics-and-high-hazard-infrastructure.md) showed for steel and pipes, abstractions always leak when engineers forget the physical substrate beneath them.

## 5. Timestamping, Tamper-Evident Logs, and Peer-to-Peer Preservation

Guarding a live message solves half the job. Institutions also need **history that refuses to bend** when power shifts or storage decays.

Stuart Haber and W. Scott Stornetta removed the need for one incorruptible notary by chaining each digest to prior requests and sharing signed receipts with outside witnesses (Haber & Stornetta 1991). Slip in an altered record later, and the entire chain snaps. Scott Crosby and Dan Wallach scaled that method into **tamper-evident history trees** built on Merkle paths, yielding compact proofs for membership and append-only extension (Crosby & Wallach 2009).

Still, a flawless chain dies if fire or bankruptcy wipes out the lone server holding it. Petros Maniatis and colleagues built **LOCKSS**, or Lots of Copies Keep Stuff Safe, across independent libraries (Maniatis et al. 2005). Peers poll one another with hash challenges, spot silent bit-rot, and heal damaged pages from agreeing neighbors. Three layers defeat three separate threats: chaining stops *backdating*, history trees stop *forks and deletion*, and LOCKSS stops *rot and single-vault loss*.

Pair those logs with salted FROST, and you obtain the **single-opening temporal vault** shared with [Deception, Counter-Deception, and the Poisoned Archive](22-deception-counter-deception-and-the-poisoned-archive.md). At dispatch time $t\_{\mathrm{disp}}$, frame payload $m\_{\mathrm{commit}}$ and fresh nonce $r\_{\mathrm{salt}}$ via prefix-free $\mathrm{enc}(\cdot)$, compute $h\_0$, threshold-sign $(h\_0, t\_{\mathrm{disp}}, \mathrm{id}\_{\mathrm{ep}})$, and anchor receipt $R\_{\mathrm{log}}$ inside an external append-only log capped by hard ceiling $t\_{\mathrm{ceil}}$. First legal opening flips $u\_{\mathrm{open}} = 1$ atomically. Any mismatch or retry ($u\_{\mathrm{open}} \ge 2$) marks *Post-Commitment Deviation*.

Yet cryptography carries one sobering limit: **pre-seal blindness**. Hashing, Merkle trees, and FROST prove immutability strictly *from $t\_{\mathrm{disp}}$ forward*. Can they detect whether an agency dropped inconvenient test rows or rigged sensor calibration *before* sealing $m\_{\mathrm{commit}}$? Never. Calling a ledger "proof of truth" mistakes chain-of-custody hygiene for empirical honesty.

## 6. Protocol Governance and the Three Illusions of Security

Even airtight cryptography collapses routinely through three institutional illusions:

**The correlated-replica illusion.** Run seven "Byzantine" nodes on one vendor's cloud, patch key, or board, and quorum diversity drops straight below $3f + 1$. Real fault tolerance demands independent budgets, jurisdictions, hardware stacks, staff, and revocation powers.

**Legacy downgrade and lone custody.** Leaving SHA-1 enabled after 2017 invites downgrade attacks onto broken paths (Stevens et al. 2017). Storing recovery shares inside one executive safe revives single-holder cheating under crisis pressure.

**Crypto theater over poisoned inputs.** Wrapping coerced surveys or missing witnesses in immaculate Merkle proofs grants mathematical sheen to flawed archives. Governance pairs post-seal hashes with independent sampling, shielded witnesses, and audits of *what entered the vault*.

Table 46.2 maps computing and protocol defense across the indivisible mediation circuit.

| Plane | Computing & Cryptographic Substrate | Core Failure Mode |
| :--- | :--- | :--- |
| **World ($P\_1$)** | Transistors, timing jitter, caches, power rails, packet latency, storage media degradation, denial-of-service floods | Side-channel leakage (Kocher 1996); asynchronous stalls (FLP); silent bit-rot; resource starvation |
| **Archive ($P\_2$)** | Logical order, canonical framing $\mathrm{enc}(\cdot)$, collision-resistant digests, Merkle history trees, LOCKSS replicas, salted FROST receipts | Legacy SHA-1 collisions (Stevens et al. 2017); field-boundary ambiguities; pre-seal omission laundering; unblended offline guessing |
| **Institution ($P\_3$)** | Uncorrelated trust domains, key separation $(sk, pk)$ vs $(sk\_{\mathrm{enc}}, pk\_{\mathrm{enc}})$, mandatory algorithm deprecation, unsealing ceilings $t\_{\mathrm{ceil}}$ | Correlated cloud custody; shared symmetric MAC keys destroying non-repudiation; single-holder equivocation; cryptographic theater |

After a breach, fork, or broken audit closes, fold the retrospective co-diagnostic pair (Leontief 1941). It sets the three-axis minimum beside the lowest reception-basin slack along the run.

**The minimum is not a weighted sum.** Clean wire proofs ($S\_{\mathrm{epi}}$) never save leaky silicon or unbuffered floods ($S\_{\mathrm{vital}}$). Fast throughput ($S\_{\mathrm{vital}}$) never excuses one-key custody or dead hashes ($S\_{\mathrm{gov}}$). And an uptime badge never hides harm dumped on users, reporters, or clinics hit by a forged timestamp ($\Theta\_{\mathrm{basin}}$). That diagnostic pair reads finished failures only and never replaces live checks in code.

## Formal Note

This note collects the exact algebraic proofs for Byzantine quorum intersection ($n \ge 3f + 1$ with the explicit $n = 3f$ split-brain counterexample), generic birthday-bound collision complexity benchmarked against full SHA-1, timing-channel mutual-information leakage versus constant-time execution, and the salted-FROST threshold temporal-vault parity block synchronized verbatim with [Deception, Counter-Deception, and the Poisoned Archive](22-deception-counter-deception-and-the-poisoned-archive.md) (Formal Note §2). Canonical registries sit in [Appendix A](appendix-a-mathematics.md) and [Appendix E](appendix-e-lexicon.md). Notation disambiguation: $f \ge 1$ denotes Byzantine faulty replica count (separate from sampling fraction); $q$ denotes quorum size (separate from selection-trim ratios); $H\_{\mathrm{ent}}(\cdot)$ denotes Shannon entropy in bits (separate from cryptographic hash $H(\cdot)$ kept identical to Chapter 22); and $S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}}$ denote triad coordinates (separate from entropy).

### 1. Byzantine Quorum Intersection Proof ($n \ge 3f + 1$) and $n = 3f$ Counterexample

Consider $n$ distributed replicas of which at most $f \ge 1$ are Byzantine (capable of arbitrary lying, stalling, and equivocation) operating under partial synchrony (Dwork, Lynch, & Stockmeyer 1988; Castro & Liskov 1999). Suppose every state transition requires a certificate from a quorum $Q \subseteq \\{1, \dots, n\\}$ of fixed size $|Q| = q$.

- **Liveness requirement:** Up to $f$ Byzantine replicas may remain completely silent indefinitely. To guarantee progress without stalling on absent nodes, the quorum size cannot exceed the number of guaranteed responsive replicas:
  $$q \le n - f.$$
- **Safety requirement (honest intersection):** To prevent two conflicting certificates from forming for distinct proposals $v\_1 \ne v\_2$ at the same consensus slot, every pair of quorums $Q\_1, Q\_2$ must share **at least one honest replica** (who refuses to sign conflicting proposals). Because up to $f$ shared nodes could be Byzantine, safety demands:
  $$|Q\_1 \cap Q\_2| \ge f + 1.$$

By inclusion-exclusion, $|Q\_1 \cup Q\_2| \le n$, so:

$$|Q\_1 \cap Q\_2| = |Q\_1| + |Q\_2| - |Q\_1 \cup Q\_2| \ge 2q - n.$$

Enforcing $2q - n \ge f + 1$ yields the lower bound $q \ge \frac{n + f + 1}{2}$. A feasible quorum size $q \in \mathbb{Z}\_{\ge 1}$ exists if and only if the lower bound does not exceed the liveness ceiling:

$$\frac{n + f + 1}{2} \le n - f \iff n + f + 1 \le 2n - 2f \iff n \ge 3f + 1.$$

At the minimum feasible deployment $n = 3f + 1$, the unique quorum size is $q = 2f + 1$, giving exact minimum overlap $2(2f + 1) - (3f + 1) = f + 1$, which contains at least one honest replica even when all $f$ Byzantine replicas sit inside the intersection. (By contrast, under **crash-only** faults where nodes never equivocate, intersection needs only $|Q\_1 \cap Q\_2| \ge 1$, relaxing $n - 2f \ge 1$ to $n \ge 2f + 1$.)

**Explicit split-brain counterexample at $n = 3f$.** Partition the $3f$ replicas into three pairwise disjoint subsets of size $f$: honest set $A$ ($|A| = f$), honest set $B$ ($|B| = f$), and Byzantine set $F$ ($|F| = f$). Tolerating $f$ silent nodes forces $q \le n - f = 2f$. Choose $Q\_1 := A \cup F$ and $Q\_2 := B \cup F$, so $|Q\_1| = |Q\_2| = 2f$ and $Q\_1 \cap Q\_2 = F$ ($|F| = f$, **zero honest replicas**). During a temporary network partition severing communication between $A$ and $B$ (permitted under partial synchrony), Byzantine nodes in $F$ sign proposal $v\_1$ toward $A$ and conflicting proposal $v\_2 \ne v\_1$ toward $B$. Honest nodes in $A$ observe a valid $2f$-quorum certificate ($Q\_1$) and commit $v\_1$; honest nodes in $B$ observe a valid $2f$-quorum certificate ($Q\_2$) and commit $v\_2 \ne v\_1$. Safety collapses unconditionally. Concretely, for $f = 1, n = 3, q = 2$, set $A = \\{a\\}, B = \\{b\\}, F = \\{c\\}$: $Q\_1 = \\{a, c\\}$ and $Q\_2 = \\{b, c\\}$ intersect solely at traitor $\\{c\\}$.

*Declared limits:* This counting bound assumes independent fault assignment ($f$ total traitors across $n$ replicas). Correlated failures (shared hypervisor, library bug, or common jurisdiction) violate independence and reduce effective $n$ sharply below nominal replica count.

### 2. Generic Birthday-Bound Collision Complexity

Let a $b$-bit hash function output $N\_h := 2^b$ digests modeled ideally as independent uniform draws. Drawing $k$ distinct inputs ($1 \le k \le N\_h$), the exact probability of **zero** collisions is:

$$Q\_h(k) = \prod\_{j=0}^{k-1}\left(1 - \frac{j}{N\_h}\right).$$

Applying the exact elementary inequality $1 - x \le e^{-x}$ (valid for all $x \in \mathbb{R}$, tight for $k \ll N\_h$) yields:

$$Q\_h(k) \le \exp\\!\left(-\sum\_{j=0}^{k-1}\frac{j}{N\_h}\right) = \exp\\!\left(-\frac{k(k-1)}{2 N\_h}\right).$$

Hence collision probability $p(k) := 1 - Q\_h(k) \ge 1 - \exp\\!\bigl(-k(k-1)/(2 N\_h)\bigr)$. Approximating $k(k-1) \approx k^2$ for large $k$ and solving $1 - \exp(-k^2/(2 N\_h)) = p \in (0, 1)$ gives the generic birthday-bound query complexity:

$$k(p) \approx \sqrt{2\ln\\!\left(\frac{1}{1 - p}\right)}\\,2^{b/2}.$$

For target collision probability $p = 1/2$, $\sqrt{2\ln 2} \approx 1.17741$ ($\log\_2\sqrt{2\ln 2} \approx 0.2356$), placing generic 50%-collision effort at $k(1/2) \approx 1.17741 \cdot 2^{b/2}$. (Sanity check on the classic finite calendar $N\_h = 365, k = 23$: exact collision probability $1 - Q\_h(23) \approx 0.5073$ sits cleanly above the exponential lower bound $1 - \exp(-23 \cdot 22 / 730) \approx 0.5000$.) For $b = 160$-bit SHA-1, the derived generic birthday threshold is approximately $2^{80.24}$ hash evaluations. Comparing that derived baseline against the empirical SHAttered identical-prefix collision reported by Stevens et al. (2017) at $2^{63.1}$ SHA-1 compressions (approximately 6,500 CPU years and 100 GPU years) reveals a cryptanalytic reduction of roughly $2^{80.24 - 63.1} = 2^{17.14}$ (over one hundred thousand times faster than uniform brute-force collision search), exposing why compression-function structure defeats naive output-length arithmetic.

### 3. Timing-Channel Mutual-Information Leakage Versus Constant-Time Execution

Let a secret bit $K \in \\{0, 1\\}$ carry uniform prior $\mathbb{P}(K = 0) = \mathbb{P}(K = 1) = 1/2$ (entropy $H\_{\mathrm{ent}}(K) = 1$ bit; Shannon 1948), and suppose an attacker observes execution latency $T\_{\mathrm{obs}} = g(K) + \varepsilon$ where additive measurement jitter $\varepsilon \sim \mathcal{N}(0, \sigma\_\varepsilon^2)$ ($\sigma\_\varepsilon > 0$) is independent of $K$ (Kocher 1996). Write execution-time gap $\Delta t\_b := |g(1) - g(0)| \ge 0$ (without loss of generality $g(0) = c\_0$ and $g(1) = c\_0 + \Delta t\_b$). Across $m \ge 1$ independent repeated queries holding $K$ fixed, the sample mean $\bar{T}\_m := \frac{1}{m}\sum\_{j=1}^m T\_{\mathrm{obs}, j} = g(K) + \bar{\varepsilon}\_m$ obeys $\bar{\varepsilon}\_m \sim \mathcal{N}(0, \sigma\_\varepsilon^2 / m)$.

- **Variable-time execution ($\Delta t\_b > 0$):** The maximum-likelihood decision rule comparing $\bar{T}\_m$ against midpoint $c\_0 + \Delta t\_b / 2$ incurs exact symmetric bit-error probability:
  $$P\_{\mathrm{err}}(m) = \mathbb{P}\\!\left(\bar{\varepsilon}\_m > \frac{\Delta t\_b}{2}\right) = \frac{1}{2}\\,\mathrm{erfc}\\!\left(\frac{\sqrt{m}\\,\Delta t\_b}{2\sqrt{2}\\,\sigma\_\varepsilon}\right).$$
  By Fano's inequality linking conditional entropy to optimal classification error via the binary entropy function $h\_2(u) := -u\log\_2 u - (1-u)\log\_2(1-u)$:
  $$I(K; \bar{T}\_m) = H\_{\mathrm{ent}}(K) - H\_{\mathrm{ent}}(K \mid \bar{T}\_m) \ge 1 - h\_2\bigl(P\_{\mathrm{err}}(m)\bigr).$$
  As $m \to \infty$, $\frac{\sqrt{m}\\,\Delta t\_b}{2\sqrt{2}\\,\sigma\_\varepsilon} \to +\infty$, forcing $P\_{\mathrm{err}}(m) \to 0$ and $h\_2(P\_{\mathrm{err}}(m)) \to 0$, hence $\lim\_{m \to \infty} I(K; \bar{T}\_m) = 1 = H\_{\mathrm{ent}}(K)$ bit. Even arbitrarily small timing asymmetry $\Delta t\_b \ll \sigma\_\varepsilon$ leaks the entire secret bit asymptotically once query count scales as $m = \Omega(\sigma\_\varepsilon^2 / \Delta t\_b^2)$.

- **Constant-time execution ($\Delta t\_b = 0$):** Here $g(0) = g(1) = c\_0$, so conditional densities match the marginal identically: $p(\bar{t} \mid K = 0) = p(\bar{t} \mid K = 1) = p(\bar{t})$ for every $\bar{t} \in \mathbb{R}$. Consequently, the likelihood ratio equals $1$ everywhere, $P\_{\mathrm{err}}(m) = 1/2$, and exact mutual information vanishes identically for every sample count $m \ge 1$:
  $$I(K; \bar{T}\_m) = \mathbb{E}\\!\left[\log\_2 \frac{p(\bar{T}\_m \mid K)}{p(\bar{T}\_m)}\right] = 0.$$

*Declared limits:* Eliminating scalar latency gap $\Delta t\_b = 0$ closes the ideal timing channel only; real silicon still requires auditing cache contention, branch-predictor state, electromagnetic emissions, power draw, and shared memory controllers across multi-tenant hardware.

### 4. Salted-FROST Temporal-Vault Parity Pointer (Synced With Chapters 22 and 58)

The formal commitment equations ($h\_0$, $\sigma\_0$), prefix-free framing $\mathrm{enc}(\cdot)$, single-opening finality counter $u\_{\mathrm{open}}$, separated threshold decryption pair $(sk\_{\mathrm{enc}}, pk\_{\mathrm{enc}})$, RFC 2104 `HMAC-SHA256` local-only authentication boundary, Merkle timestamp anchoring, peer preservation, and pre-seal blindness theorem are stated canonically in [Deception, Counter-Deception, and the Poisoned Archive](22-deception-counter-deception-and-the-poisoned-archive.md) (Formal Note §2; Krawczyk, Bellare, & Canetti 1997; Komlo & Goldberg 2021; Connolly et al. 2024; Haber & Stornetta 1991; Crosby & Wallach 2009; Maniatis et al. 2005) and are not duplicated here.

Three institutional custody clauses govern this arena identically, reconciled with [Fracturing the Frame Before the Seal](58-fracturing-the-frame-before-the-seal.md) (Formal Note §1):

- **Quorum-collusion residual boundary:** Across uncorrelated trust domains, unilateral threshold forgery without any honest signer and premature threshold decryption under $(sk\_{\mathrm{enc}}, pk\_{\mathrm{enc}})$ require $k\_{\mathrm{adv}} \ge k\_{\mathrm{thr}}$, whereas honest quorum intersection and anti-equivocation across disjoint honest custodians hold strictly for $k\_{\mathrm{adv}} < 2k\_{\mathrm{thr}} - n\_{\mathrm{cust}}$ under the default $f$-Byzantine profile ($n\_{\mathrm{cust}} \ge 3f + 1$, $k\_{\mathrm{thr}} \le n\_{\mathrm{cust}} - f$, $k\_{\mathrm{thr}} \ge \lceil(n\_{\mathrm{cust}} + f + 1)/2\rceil$, strictly tighter than $k\_{\mathrm{thr}}$ whenever $k\_{\mathrm{thr}} < n\_{\mathrm{cust}}$).
- **Share-loss recovery and dead-man's-switch default:** Escalates unsealing to a pre-designated, time-locked secondary split escrow if $n\_{\mathrm{cust}} - k\_{\mathrm{thr}} + 1$ shares are lost, withheld, or destroyed (see Chapter 22 Formal Note §2).
- **Episode-equivalence deduplication:** Pairs public-log syntactic uniqueness of $\mathrm{id}\_{\mathrm{ep}}$ with an external ledger-coupled episode-equivalence arbiter blocking dual-label cut-outs and off-books slush funds.

### 5. Non-Compensatory *Ex-Post* Evaluation

After any distributed protocol episode, key-rotation failure, or security incident closes, retrospective audit folds the co-diagnostic pair (Leontief 1941):

$$\mathcal{D}\_{\mathrm{diag}} := \bigl(M\_{\mathrm{Leontief}},\mkern4mu \Theta\_{\mathrm{basin}}\bigr), \qquad M\_{\mathrm{Leontief}} := \min\bigl(S\_{\mathrm{epi}},\mkern3mu S\_{\mathrm{vital}},\mkern3mu S\_{\mathrm{gov}}\bigr), \qquad \Theta\_{\mathrm{basin}} := \inf\_{1 \le t \le T} \Theta\_{\mathrm{basin}, t}.$$

**The minimum is not a weighted sum.** Formal wire proofs never offset constant-time bugs or single-holder custody, and operator uptime never hides collateral exposure displaced onto external relying parties ($\Theta\_{\mathrm{basin}}$). Strictly *ex post*, neither coordinate operates as a live control rule.

## Bridge

Classical cryptography and distributed consensus defend messages, signatures, and logs against adversaries trying to break rigid rules from the outside. Next arrives an arena in which software stops merely verifying fixed statements and begins **generating fluent judgment, allocating credit, scoring risk, and reshaping the human world it purports to measure** at machine speed. [Artificial Intelligence, Alignment, and Automated Performativity](47-artificial-intelligence-alignment-and-automated-performativity.md) tests what happens when learned predictors consume synthetic echoes of themselves, bend human reliance, and outpace every deliberate attention budget guarding the loop.
