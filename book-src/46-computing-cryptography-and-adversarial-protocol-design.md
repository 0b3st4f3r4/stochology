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

From shifting watersheds and slow atmospheric sinks in [Planetary Climate, Watersheds, and Non-Stationary Commons](45-planetary-climate-watersheds-and-non-stationary-commons.md), the strategic landscape turns from indifferent nature to **deliberate digital hostility**. A river flood arrives without studying the engineer's spreadsheet; an attacker reads every public specification, runs automated probes around the clock, replays yesterday's valid signature out of context, stalls one link just long enough to split two datacenters, and measures microsecond response jitter to extract secret bits one guess at a time.

Notice why modern computing and cryptography test Stochology's mediation circuit at razor sharpness. Almost every institution (hospitals, central banks, electric grids, scientific archives, courts, and supply chains) now outsources memory and coordination to distributed protocols. Yet software fosters a seductive illusion: because equations sit cleanly on paper, operators assume running machines inherit that cleanliness automatically. In reality, protocols fail exactly where **World** ($P\_1$: silicon latency, power traces, disk decay, asynchronous packet drops), **Archive** ($P\_2$: digest collisions, equivocating logs, unblended timestamps, silent bit-rot), and **Institution** ($P\_3$: centralized key custody, correlated cloud providers, outdated hash policies, unverified input feeds) rub against one another.

## 1. Formal Limits: Computability, Information, and the Hostile Wire

Serious adversarial design starts by admitting three hard mathematical walls before writing a single line of protocol logic.

First stands **computability**. Alan Turing (1936) proved that no general mechanical procedure can decide in advance whether an arbitrary program will halt on a given input, resolving the *Entscheidungsproblem* in the negative. That limit dashes the dream of building an omniscient gatekeeper that inspects arbitrary submitted code or messages and certifies universal safety beforehand. Security therefore shrinks the trusted surface: strict state machines, explicit prefix-free message grammars, minimal verification kernels, and fail-closed parsers that reject ambiguous inputs instead of guessing what a hostile sender meant.

Second stands **information theory**. Claude Shannon (1948) separated message meaning from statistical transmission, quantifying channel capacity, noise, and entropy in exact units. One year later, Shannon (1949) applied the same lens to secrecy systems, proving that **perfect information-theoretic secrecy** demands key entropy at least as large as the message entropy, used once and never reused. Because global networks exchange massive continuous streams among strangers who never met in private vaults, practical systems replace perfect secrecy with **computational hardness assumptions**: problems believed infeasible to break within realistic compute budgets, which inevitably age and require disciplined migration schedules.

Third stands the pairing of **open specification** with a **hostile network model**. Auguste Kerckhoffs (1883) formulated the enduring rule that a cryptographic system must remain secure even if every detail of its design falls into enemy hands, leaving *only the key* secret. Obscure proprietary algorithms conceal flaws from defenders while surrendering to reverse engineering under adversary pressure (Kerckhoffs 1883; Shannon 1949). Complementing that rule, Danny Dolev and Andrew Yao (1983) formalized the canonical **adversarial wire**: assume the attacker *is* the network, able to intercept, drop, delay, reorder, duplicate, modify, and inject arbitrary messages while lacking the secret keys required to forge cryptographic primitives.

Consider how trivially an attacker defeats careless message encoding even without breaking a single cipher. Suppose a protocol authenticates two concatenated strings without delimiters or explicit lengths, passing the raw joined bytes into a hash or signature. The pair `("role=aud", "it:ok")` and the pair `("role=au", "dit:ok")`, or `("ab", "c")` and `("a", "bc")`, serialize to identical byte streams. Under a Dolev–Yao wire, a valid signature minted for one pair silently validates a semantically altered split across fields. Canonical prefix-free, length-prefixed framing $\mathrm{enc}(\cdot)$ eliminates that boundary-shift ambiguity completely before hashing or signing ever begins.

Put Turing, Shannon, Kerckhoffs, and Dolev–Yao side by side and one rule governs every protocol that survives contact with real adversaries: **never rely on the world behaving politely when a rule can be verified mechanically, and never treat a mathematical primitive as indestructible beyond its stated assumptions.**

## 2. Logical Time, Byzantine Agreement, and Asynchronous Walls

When machines communicate across physical space, the first casualty is shared time. Leslie Lamport (1978) showed that wall-clock timestamps on separate computers inevitably drift, jump backward during synchronization, and mislead operators trying to reconstruct what caused what. Instead of pretending global clocks agree, distributed systems construct a **logical partial order** (*happens-before*) directly from message causality: sending precedes receiving, local steps order sequentially, and concurrent events lacking any causal chain remain honestly incomparable until ordered explicitly by consensus (Lamport 1978).

Once nodes must agree on a single ordered history despite failures or malice, timing assumptions dictate exact structural thresholds. Table 46.1 maps the four foundational regimes separating crash faults from arbitrary **Byzantine** faults (nodes that lie, collude, forge conflicting stories, and target honest peers asymmetrically).

| Model & Timing Assumption | Authentication | Fault Threshold for Agreement | Foundational Source |
| :--- | :--- | :--- | :--- |
| Synchronous oral messages | None (unsigned) | More than two-thirds loyal ($n \ge 3f + 1$); connectivity above $2f$ | Lamport, Shostak, & Pease (1982); Dolev (1982) |
| Synchronous signed messages | Unforgeable signatures | Any number of traitors in complete graphs; $n > t$ and connectivity $\ge t + 1$ under full PKI | Lamport, Shostak, & Pease (1982); Bansal et al. (2011) |
| Purely asynchronous | With or without signatures | Impossible deterministically even for 1 crash fault | Fischer, Lynch, & Paterson (1985) |
| Partial synchrony | With or without signatures | $n \ge 3f + 1$ required and sufficient | Dwork, Lynch, & Stockmeyer (1988); Castro & Liskov (1999) |

Read those four rows carefully because engineers conflate them constantly.

In **synchronous** networks with known hard bounds on message delivery, Leslie Lamport, Robert Shostak, and Marshall Pease (1982) proved through the Byzantine Generals Problem that unsigned oral messages tolerate $f$ arbitrary traitors if and only if loyal generals strictly outnumber two-thirds of the total ($n \ge 3f + 1$); Danny Dolev (1982) added the graph-connectivity bound showing unsigned unanimity also requires faulty processors to stay strictly below half the network's vertex connectivity. Unforgeable digital signatures shatter that synchronous size floor because a lying relay cannot alter a commander's signed order without detection (Lamport, Shostak, & Pease 1982); over general undirected graphs with full public-key authentication and zero unauthenticated nodes, Bansal et al. (2011) proved agreement holds whenever $n > t$ and vertex connectivity reaches at least $t + 1$.

Real wide-area networks, however, rarely guarantee hard delivery bounds during fiber cuts, congestion storms, or targeted denial-of-service floods. Enter the devastating **FLP impossibility theorem**: Michael Fischer, Nancy Lynch, and Michael Paterson (1985) proved that in a purely **asynchronous** network (where message delays remain finite yet completely unbounded), **no deterministic protocol can guarantee both safety and termination if even a single process can crash**. An attacker delaying one crucial message looks indistinguishable from a dead replica, forcing the protocol either to risk splitting history or to wait forever.

Cynthia Dwork, Nancy Lynch, and Larry Stockmeyer (1988) uncovered the bridge that makes practical distributed consensus possible: **partial synchrony**, in which a network may endure arbitrary temporary outages and delays, yet eventually stabilizes into periods where messages arrive within bounded latency. Under partial synchrony, **safety holds unconditionally regardless of delay**, while **liveness resumes whenever stability returns**. Crucially, Dwork, Lynch, and Stockmeyer (1988, Table I) proved that partial synchrony **restores the three-fold floor $n \ge 3f + 1$ even when every message carries unforgeable cryptographic authentication**! Signatures stop a traitor from rewriting another node's words, yet they cannot stop a traitor from sending conflicting validly signed votes to isolated halves of a temporarily partitioned network.

Miguel Castro and Barbara Liskov (1999) turned that theoretical bound into **Practical Byzantine Fault Tolerance (PBFT)**, demonstrating replicated state machines operating safely across $n \ge 3f + 1$ nodes via intersecting quorums of size $n - f \ge 2f + 1$ and view-change recovery whenever a primary stalls or equivocates. As proved explicitly in the Formal Note, cutting a single replica from $3f + 1$ down to $3f$ opens an immediate split-brain partition where two honest minorities both receive seemingly valid certificates for conflicting histories.

Notice the strategic lesson translating straight from computing to governance: **redundancy without uncorrelated independence buys zero safety.** Five servers labeled "independent replicas" sitting inside one cloud account, governed by one root administrator, or answering to one court order do not constitute $n = 5$ Byzantine nodes resisting $f = 1$; they collapse into $n = 1$, leaving zero quorum protection against a single compromised custodian.

## 3. Hash Collisions, Keyed Authentication, and Threshold Signatures

Consensus protects message ordering; cryptography protects **content binding, authenticity, and confidentiality**. Yet cryptographic guarantees expire abruptly whenever empirical cryptanalysis breaks an underlying assumption or engineers deploy the wrong primitive for third-party verification.

Consider **hash collision resistance**. A collision occurs when two distinct inputs map to the exact same fixed-length digest. Under uniform random outputs of $b$ bits, the birthday bound derived in the Formal Note places generic collision cost near $2^{b/2}$ evaluations rather than $2^b$. When cryptanalysts find structural shortcuts inside a compression function, effective strength plunges far below $2^{b/2}$.

Marc Stevens and colleagues delivered the watershed empirical demonstration with the **first public identical-prefix collision for full SHA-1** (Stevens et al. 2017): two PDF documents displaying completely different visual contents yet sharing the exact same SHA-1 digest, computed at a total effort equivalent to $2^{63.1}$ SHA-1 compressions (approximately 6,500 CPU years and 100 GPU years). Notice how sharply $2^{63.1}$ undercuts the generic birthday threshold ($\approx 2^{80.24}$) of a 160-bit digest. Any institution that kept signing software updates, archive seals, or certificates with legacy SHA-1 after Stevens et al. (2017) surrendered tamper-evidence to an adversary wielding modest industrial compute.

Equally fatal is picking a **symmetric** primitive where **asymmetric third-party verification** is required. Hugo Krawczyk, Mihir Bellare, and Ran Canetti (1997) standardized `HMAC` (RFC 2104), a provably sound keyed hash construction pairing a shared secret key with a cryptographic hash function. Aligning strictly with [Deception, Counter-Deception, and the Poisoned Archive](22-deception-counter-deception-and-the-poisoned-archive.md), **`HMAC-SHA256` belongs exclusively to local, non-threshold keyed authentication** between endpoints that already trust each other symmetrically, such as a fast local session check guarding an internal queue against spoofed unauthenticated frames. Reconstructing a shared symmetric MAC key so an outside auditor, court, or rival agency can verify a logged tag hands that verifier complete forgery power and destroys third-party non-repudiation. Once an external forum can verify an artifact using the same secret that minted it, nobody can prove whether the original signer or a subsequent verifier fabricated the entry.

Public multi-party accountability therefore requires **asymmetric threshold signatures** aligned identically with Chapter 22's temporal vault architecture. Chelsea Komlo and Ian Goldberg (2021) introduced **FROST** (Flexible Round-Optimized Schnorr Threshold Signatures), later standardized in **RFC 9591** by Deirdre Connolly, Chelsea Komlo, Ian Goldberg, and Christopher Wood (2024). Under FROST, an independent $k\_{\mathrm{thr}}$-of-$n\_{\mathrm{cust}}$ quorum ($2 \le k\_{\mathrm{thr}} \le n\_{\mathrm{cust}}$) spanning uncorrelated trust domains produces a standard Schnorr signature $\sigma\_0$ via $\mathrm{Sign}\_{\mathrm{FROST}}$ **without ever reconstructing the secret signing key $sk$ in one place**, while any citizen, court, or auditor verifies $\sigma\_0$ publicly using the group verification key $pk$ via $\mathrm{Verify}\_{\mathrm{Schnorr}}$ without touching any secret share. That guarantee remains strictly threshold-bounded: unilateral threshold forgery without an honest signer and premature threshold decryption require $k\_{\mathrm{adv}} \ge k\_{\mathrm{thr}}$ colluding or jointly compelled custodians, whereas anti-equivocation across disjoint honest quorums fails strictly earlier at $k\_{\mathrm{adv}} \ge 2k\_{\mathrm{thr}} - n\_{\mathrm{cust}}$ under the default $f$-Byzantine profile (proved in [Fracturing the Frame Before the Seal](58-fracturing-the-frame-before-the-seal.md), Formal Note §1).

Key separation completes that defense. A protocol must maintain **distinct key pairs for commitment signing $(sk, pk)$ and payload confidentiality $(sk\_{\mathrm{enc}}, pk\_{\mathrm{enc}})$**, holding $sk\_{\mathrm{enc}}$ under independent multi-party threshold decryption custody. Opening an encrypted submission after its scheduled unsealing horizon never grants the power to mint forged commitment signatures, and publishing $pk$ for worldwide signature verification never exposes decryption shares or signing secrets. Mixing signing and encryption under one omnibus key creates silent cross-protocol attacks even when every individual algorithm passes review.

## 4. Side Channels: When Physical Silicon Breaks Abstract Proofs

A protocol can pass formal mathematical verification under Dolev–Yao wire assumptions, deploy strong modern hash functions, and run threshold Schnorr signatures, yet still hemorrhage its secret keys directly out the front door through **physical execution behavior**.

Paul Kocher (1996) exposed this chasm by demonstrating practical **timing attacks** against implementations of Diffie-Hellman, RSA, DSS, and related cryptosystems. Abstract algebra treats modular exponentiation or signature verification as an instantaneous black box returning a value. Real silicon executes loops, branches conditionally on secret bits, skips zero exponents, exits byte comparisons on the first mismatch, and loads cache lines at different speeds depending on where data resides in memory. An ordinary early-exit byte-by-byte tag check illustrates the danger sharply: guessing a wrong first byte aborts in nanoseconds, whereas matching the correct first byte advances to the second byte and pauses measurably longer. An attacker recovers an entire secret digest linearly one byte at a time rather than facing exponential brute force across the full key space, turning a supposedly unbreakable check into a noisy Shannon side channel (Kocher 1996; Shannon 1948).

As proved in the Formal Note, **additive measurement noise never rescues variable-time code**. Even when a secret-dependent branch introduces a latency gap far smaller than network jitter or operating-system noise, averaging across repeated probes shrinks noise variance inversely with sample count $m$, pushing the attacker's bit-identification error exponentially toward zero and driving mutual information straight up to the full entropy of the leaked bit!

Defending against timing leakage demands disciplined **constant-time implementation** across both software and microarchitecture:

- **Eliminate secret-dependent branches:** Replace early-exit comparison loops and conditional modular reductions with branchless bitwise masks executing identical instruction sequences regardless of secret bit values.
- **Eliminate secret-indexed memory lookups:** Avoid table indices computed from secret bytes so cache-line hits and misses remain uniform across inputs.
- **Bound verification load asymmetry:** Cheap forged packets must never force expensive asymmetric exponentiations unconditionally before light stateless filtering, cookies, or rate limits screen floods, protecting effective recovery latency against resource-exhaustion denial of service ($\mathrm{TTS}\_{\mathrm{survival}} > \mathrm{TTR}\_{\mathrm{eff}}$).

Notice the deep resonance with physical infrastructure in [Industrial Supply Chains, Logistics, and High-Hazard Infrastructure](41-industrial-supply-chains-logistics-and-high-hazard-infrastructure.md): abstraction leaks whenever engineers ignore the material substrate carrying their symbols. Cryptography cannot float cleanly above transistors, caches, voltage rails, and packet queues.

## 5. Timestamping, Tamper-Evident Logs, and Peer-to-Peer Preservation

Protecting a single live message solves only half the archival battle. Strategic institutions also need **history that stays fixed after power shifts**, resisting both retroactive backdating by insiders and silent bit-rot across aging disks.

Stuart Haber and W. Scott Stornetta (1991) cracked the problem of trustworthy digital timestamping without relying on a single incorruptible notary. By cryptographically chaining each document's digest to preceding requests and distributing signed receipts to independent witnesses, any attempt to backdate or slip an altered entry between two historical timestamps breaks the entire downstream chain immediately (Haber & Stornetta 1991). Scott Crosby and Dan Wallach (2009) scaled that principle into efficient **tamper-evident history trees** built on Merkle structures, enabling compact logarithmic membership proofs (confirming an event appeared in the log) and append-only extension proofs (confirming later versions retained every earlier entry unaltered without silent forks or deletions).

Yet even a mathematically airtight Merkle chain vanishes if correlated disk corruption or institutional bankruptcy wipes out the few copies storing it. Petros Maniatis and colleagues designed **LOCKSS** (Lots of Copies Keep Stuff Safe) specifically for hostile longevity: an autonomous peer-to-peer digital preservation network in which independent libraries and institutions hold replicas, periodically poll peers using cryptographic challenges, detect silent bit-rot or unauthorized tampering, and repair damaged pages strictly from healthy agreeing neighbors (Maniatis et al. 2005). Together these three layers defeat separate threats: Haber–Stornetta chaining defeats *retroactive backdating*, Crosby–Wallach history trees defeat *selective deletion and split-view forks*, and LOCKSS polling defeats *silent storage decay and single-custodian erasure*.

Combine those archival layers with Chapter 22's salted FROST architecture, and you get the full **single-opening cryptographic temporal vault** detailed in the Formal Note and [Deception, Counter-Deception, and the Poisoned Archive](22-deception-counter-deception-and-the-poisoned-archive.md). Before impact at dispatch time $t\_{\mathrm{disp}}$, the record binds a fresh secret high-entropy blinding nonce $r\_{\mathrm{salt}}$ alongside payload $m\_{\mathrm{commit}}$ inside unambiguous prefix-free, length-prefixed framing $\mathrm{enc}(\cdot)$, computes $h\_0$, signs $(h\_0, t\_{\mathrm{disp}}, \mathrm{id}\_{\mathrm{ep}})$ via distributed FROST threshold custody, and anchors the resulting receipt $R\_{\mathrm{log}}$ into an external append-only log carrying a hard unsealing clock ceiling $t\_{\mathrm{ceil}}$. At first authorized unsealing, the single-opening counter transitions atomically ($u\_{\mathrm{open}} = 1$) to verify intactness publicly; any failed check or repeated attempt ($u\_{\mathrm{open}} \ge 2$) maps unconditionally to *Post-Commitment Deviation*, blocking retrospective envelope swapping.

Hold fast to the single sobering boundary that keeps cryptography honest: **pre-seal blindness**. Hashing, timestamping, Merkle trees, and FROST threshold signatures prove immutability strictly *from dispatch time $t\_{\mathrm{disp}}$ onward*. They **cannot** detect whether an agency dropped inconvenient test rows, censored field witnesses, or falsified sensor calibration *before* sealing $m\_{\mathrm{commit}}$! Calling a tamper-evident ledger "proof of truth" mistakes chain-of-custody hygiene for empirical honesty.

## 6. Protocol Governance and the Three Illusions of Security

Technical brilliance in cryptography collapses routinely through institutional illusions that live entirely outside equations:

1. **The correlated-replica illusion (Sybil governance):** Declaring a system "Byzantine fault-tolerant" because it operates four or seven nodes while every node runs on one vendor's hypervisor, shares one automated patch key, or answers to one executive board collapses quorum diversity straight back below $3f + 1$. Real fault tolerance requires **uncorrelated trust domains**: separated funding, legal jurisdiction, hardware stack, operating personnel, and revocation authority.
2. **Legacy downgrade and single-holder custody:** Maintaining backward compatibility with broken hash algorithms such as SHA-1 long after Stevens et al. (2017) invites downgrade attacks, forcing modern endpoints down onto vulnerable legacy paths. Equally brittle is storing threshold recovery shares inside one executive safe or cloud backup account, reviving single-holder equivocation and silent rewriting under crisis pressure.
3. **Cryptographic theater over missing inputs:** Wrapping biased datasets, coerced surveys, or excluded affected communities inside immaculate Merkle proofs lends an aura of mathematical certainty to poisoned archives. Protocol governance therefore pairs post-seal cryptographic verification upstream with independent sampling, retaliation-shielded witnesses, and external audit forums capable of challenging *what entered the vault*, not merely checking hashes after the lid clicked shut.

Table 46.2 maps computing and adversarial protocol design across the indivisible mediation circuit.

| Plane | Computing & Cryptographic Substrate | Core Failure Mode |
| :--- | :--- | :--- |
| **World ($P\_1$)** | Transistors, timing jitter, caches, power rails, packet latency, storage media degradation, denial-of-service floods | Side-channel leakage (Kocher 1996); asynchronous stalls (FLP); silent bit-rot; resource starvation |
| **Archive ($P\_2$)** | Logical order, canonical framing $\mathrm{enc}(\cdot)$, collision-resistant digests, Merkle history trees, LOCKSS replicas, salted FROST receipts | Legacy SHA-1 collisions (Stevens et al. 2017); field-boundary ambiguities; pre-seal omission laundering; unblended offline guessing |
| **Institution ($P\_3$)** | Uncorrelated trust domains, key separation $(sk, pk)$ vs $(sk\_{\mathrm{enc}}, pk\_{\mathrm{enc}})$, mandatory algorithm deprecation, unsealing ceilings $t\_{\mathrm{ceil}}$ | Correlated cloud custody; shared symmetric MAC keys destroying non-repudiation; single-holder equivocation; cryptographic theater |

After a breach, consensus fork, certificate compromise, or disputed audit trail concludes, retrospective diagnosis folds the strictly *ex-post* co-diagnostic pair (displayed in Formal Note §5 below; Leontief 1941), pairing the three-axis Leontief minimum with the trajectory minimum of external reception-basin slack.

**The minimum is not a weighted sum.** Formal security proofs on paper ($S\_{\mathrm{epi}}$) never compensate for constant-time failure or unbuffered denial-of-service exhaustion ($S\_{\mathrm{vital}}$). Blazing replicated throughput ($S\_{\mathrm{vital}}$) never excuses single-holder signing keys or retired-algorithm neglect ($S\_{\mathrm{gov}}$). And a protocol operator's internal uptime dashboard never cancels collateral harm absorbed by external relying users, journalists, patients, or small institutions exposed when a compromised root key or forged timestamp poisons downstream archives ($\Theta\_{\mathrm{basin}}$). Strictly *ex post*, $\mathcal{D}\_{\mathrm{diag}}$ diagnoses finished failures; it adds zero fourth axis, zero eighth guard site, and never replaces concrete verification gates inside running code.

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
