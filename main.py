# Futoshiki Blitz solver.
# Strategy: bitmask domains + queue-driven propagation (singleton removal
# from row/column peers, inequality bound trimming through empty cells),
# hidden singles in the rows/columns that just changed, then branching on
# the fewest-candidates cell, ties broken toward more inequality edges
# (that tie-break alone cut search nodes several-fold on hard minimal
# 8x8 puzzles).  Stdlib only.
import os
import sys

# Per-size tables, built once and reused across every puzzle in the batch:
# peers[i] = row+column neighbours of cell i; units = rows then columns.
_TABLES = {}


def tables(n):
    t = _TABLES.get(n)
    if t is None:
        peers = []
        for r in range(n):
            for c in range(n):
                peers.append(tuple(
                    [r * n + cc for cc in range(n) if cc != c]
                    + [rr * n + c for rr in range(n) if rr != r]))
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        t = (peers, units)
        _TABLES[n] = t
    return t


def solve(n, givens, less, greater):
    """givens: flat list of 0..n.  less[i]: cells that must exceed i.
    greater[i]: cells that must be below i.  Returns flat solution list."""
    peers, units = tables(n)
    full = (1 << n) - 1
    dom0 = [full if g == 0 else 1 << (g - 1) for g in givens]
    # Cells in decreasing inequality-degree order: scanning in this order
    # and keeping the first minimum gives the MRV + degree tie-break, and
    # the first 2-candidate cell found cannot be beaten, so scan can stop.
    order = sorted(range(n * n),
                   key=lambda i: -(len(less[i]) + len(greater[i])))

    def propagate(dom, stack):
        # Queue-driven arc consistency.  `stack` holds cells whose domain
        # just shrank; inqueue bitmask avoids duplicate pushes.  Returns a
        # bitmask of every cell whose domain changed (for hidden singles),
        # or -1 on contradiction.
        inq = 0
        changed = 0
        for i in stack:
            inq |= 1 << i
            changed |= 1 << i
        done_single = 0
        while stack:
            i = stack.pop()
            inq &= ~(1 << i)
            d = dom[i]
            if d == 0:
                return -1
            if d & (d - 1) == 0 and not done_single >> i & 1:
                # Singleton: its value leaves every row/column peer.
                # Once per call is enough: a singleton never changes.
                done_single |= 1 << i
                nd = ~d
                for p in peers[i]:
                    pd = dom[p]
                    if pd & d:
                        pd &= nd
                        if pd == 0:
                            return -1
                        dom[p] = pd
                        changed |= 1 << p
                        if not inq >> p & 1:
                            stack.append(p)
                            inq |= 1 << p
            # i < j  =>  j keeps only values above min(i),
            #            i keeps only values below max(j).  If i itself
            # shrinks it is re-queued, so stale bounds here only weaken
            # one pass, never break correctness.
            lo = (dom[i] & -dom[i]).bit_length() - 1
            keep_above = full ^ ((1 << (lo + 1)) - 1)
            for j in less[i]:
                jd = dom[j]
                nj = jd & keep_above
                if nj != jd:
                    if nj == 0:
                        return -1
                    dom[j] = nj
                    changed |= 1 << j
                    if not inq >> j & 1:
                        stack.append(j)
                        inq |= 1 << j
                hi = dom[j].bit_length() - 1
                ni = dom[i] & ((1 << hi) - 1)
                if ni != dom[i]:
                    if ni == 0:
                        return -1
                    dom[i] = ni
                    changed |= 1 << i
                    if not inq >> i & 1:
                        stack.append(i)
                        inq |= 1 << i
            # j < i  =>  symmetric: i above min(j), j below max(i).
            hi = dom[i].bit_length() - 1
            keep_below = (1 << hi) - 1
            for j in greater[i]:
                jd = dom[j]
                nj = jd & keep_below
                if nj != jd:
                    if nj == 0:
                        return -1
                    dom[j] = nj
                    changed |= 1 << j
                    if not inq >> j & 1:
                        stack.append(j)
                        inq |= 1 << j
                lo_j = (dom[j] & -dom[j]).bit_length() - 1
                ni = dom[i] & (full ^ ((1 << (lo_j + 1)) - 1))
                if ni != dom[i]:
                    if ni == 0:
                        return -1
                    dom[i] = ni
                    changed |= 1 << i
                    if not inq >> i & 1:
                        stack.append(i)
                        inq |= 1 << i
        return changed

    def hidden_singles(dom, changed_mask):
        # A value that fits in exactly one cell of a row/column and is not
        # already placed there must go in that cell.  Only units holding a
        # changed cell can have gained a hidden single, so scan just those.
        # Returns list of newly assigned cells, [] if none, None on clash.
        unit_mask = 0
        m = changed_mask
        while m:
            bit = m & -m
            m ^= bit
            i = bit.bit_length() - 1
            r, c = divmod(i, n)
            unit_mask |= (1 << r) | (1 << (n + c))
        changed = []
        while unit_mask:
            bit = unit_mask & -unit_mask
            unit_mask ^= bit
            unit = units[bit.bit_length() - 1]
            once = 0
            twice = 0
            placed = 0
            for i in unit:
                d = dom[i]
                twice |= once & d
                once |= d
                if d & (d - 1) == 0:
                    placed |= d
            if once != full:
                return None  # some value has nowhere to go
            hidden = once & ~twice & ~placed
            while hidden:
                hbit = hidden & -hidden
                hidden ^= hbit
                for i in unit:
                    if dom[i] & hbit:
                        if dom[i] != hbit:
                            dom[i] = hbit
                            changed.append(i)
                        break
        return changed

    def search(dom, stack):
        # Propagate to a fixed point, alternating queue propagation with
        # hidden-single sweeps over dirty units, then branch MRV-first.
        while True:
            changed_mask = propagate(dom, stack)
            if changed_mask < 0:
                return None
            changed = hidden_singles(dom, changed_mask)
            if changed is None:
                return None
            if not changed:
                break
            stack = changed
        best = -1
        best_c = 99
        for i in order:  # decreasing inequality degree (see above)
            c = dom[i].bit_count()
            if 1 < c < best_c:
                best_c = c
                best = i
                if c == 2:
                    break
        if best < 0:
            return dom
        d = dom[best]
        while d:
            bit = d & -d
            d ^= bit
            child = dom[:]
            child[best] = bit
            got = search(child, [best])
            if got is not None:
                return got
        return None

    sol = search(dom0, list(range(n * n)))
    return [d.bit_length() for d in sol]


def run(data):
    it = iter(map(int, data.split()))
    t = next(it, 0)
    out = []
    for _ in range(t):
        n = next(it)
        k = next(it)
        givens = [next(it) for _ in range(n * n)]
        less = [[] for _ in range(n * n)]
        greater = [[] for _ in range(n * n)]
        for _ in range(k):
            r1 = next(it); c1 = next(it); r2 = next(it); c2 = next(it)
            a = r1 * n + c1
            b = r2 * n + c2
            less[a].append(b)
            greater[b].append(a)
        sol = solve(n, givens, less, greater)
        for r in range(n):
            out.append(' '.join(map(str, sol[r * n:(r + 1) * n])))
    return '\n'.join(out) + ('\n' if out else '')


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    name = None
    try:
        for f in os.listdir(in_dir):
            if f.endswith('.in'):
                name = f
                break
    except OSError:
        name = None
    if name is None:
        # Local check by hand: stdin -> stdout.
        sys.stdout.write(run(sys.stdin.buffer.read()))
        return
    with open(os.path.join(in_dir, name), 'rb') as fh:
        data = fh.read()
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + '.out'), 'w') as fh:
        fh.write(run(data))


if __name__ == '__main__':
    main()
