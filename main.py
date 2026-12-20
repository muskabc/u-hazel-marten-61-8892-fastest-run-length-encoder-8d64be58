"""Fastest run-length encoder.

Reads the single input file, writes each maximal run of equal letters as
the letter followed by its decimal length.

Strategy, chosen from a short sample of the input:
- a single run for the whole line is answered directly;
- when runs of length at least two are sparse relative to the number
  of runs (random text over many letters, or very long runs that are
  neither repetitive nor two-letter), the line is interleaved with
  "1" count slots by C-level slice assignment, and only the sparse
  long runs are then
  located -- via equal-adjacency bytes from a shifted XOR of the data
  read as one big integer, searched with bytes.find -- and spliced in
  as letter+count pieces, so Python-level work scales with the number
  of long runs rather than with the input length;
- highly repetitive input (few distinct 128-byte blocks in the sample)
  is encoded block by block with a cache of pre-encoded blocks, merging
  the run that straddles each block boundary;
- two-letter input uses the same block cache with 10-byte blocks, of
  which only 1024 exist;
- everything else uses one tight loop over the bytes, appending
  pre-built letter+count pieces from a table.
"""
from operator import add
from os import environ, listdir

in_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
out_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
name = listdir(in_dir)[0]
with open(in_dir + "/" + name, "rb") as fh:
    data = fh.read()
if data.endswith(b"\n"):
    data = data[:-1]
    if data.endswith(b"\r"):
        data = data[:-1]

n = len(data)
if n == 0:
    out = b""
elif n == 1:
    out = data + b"1"
elif n < 4096:
    # adj[i] is zero exactly where data[i] == data[i + 1]; its last byte
    # is data[-1] itself, hence never zero, so a search for the next
    # nonzero mark always succeeds.
    word = int.from_bytes(data, "little")
    adj = (word ^ (word >> 8)).to_bytes(n, "little")
    marks = adj.translate(bytes([0] + [1] * 255))
    stretches = marks.count(b"\x01\x00") + (adj[:1] == b"\0")
    # Cost model, in rough nanoseconds per input byte: splicing costs
    # about 600 per long run, the plain loop about 20 plus 85 per run,
    # and the run count is n minus the equal adjacencies.
    if 600 * stretches < 20 * n + 85 * (n - adj.count(b"\0")):
        canvas = bytearray(n + n)
        canvas[::2] = data
        canvas[1::2] = b"1" * n
        chunks = []
        cursor = 0
        while True:
            start = adj.find(b"\0", cursor)
            if start < 0:
                break
            stop = marks.find(b"\x01", start + 1) + 1
            chunks.append(canvas[cursor + cursor:start + start])
            chunks.append(data[start:start + 1] + str(stop - start).encode())
            cursor = stop
        chunks.append(canvas[cursor + cursor:])
        out = b"".join(chunks)
    else:
        parts = []
        ap = parts.append
        prev = data[0]
        count = 0
        for c in data:
            if c == prev:
                count += 1
            else:
                ap(bytes([prev]) + str(count).encode())
                prev = c
                count = 1
        ap(bytes([prev]) + str(count).encode())
        out = b"".join(parts)
else:
    sample = data[:32768]
    if sample.count(sample[:1]) == len(sample) and data.count(data[:1]) == n:
        out = data[:1] + str(n).encode()
    else:
        # Table of letter+count pieces for counts 0..128, built with
        # C-level map/add instead of a Python loop over every entry.
        # Built only once the single-run case above is ruled out.
        nums = [str(k).encode() for k in range(129)]
        table = [None] * 128
        for c in range(97, 123):
            table[c] = list(map(add, [bytes([c])] * 129, nums))

        # The block cache stays first choice where it applies: its
        # per-block work beats the splice path's whole-input C passes
        # on repetitive and two-letter input (measured end to end).
        span = len(sample)
        blocks = span // 128
        distinct = len({sample[i:i + 128] for i in range(0, blocks * 128, 128)})
        if distinct * 2 <= blocks:
            size = 128
        elif len(set(sample[:8192])) == 2:
            size = 10
        else:
            # Sample run statistics from equal-adjacency bytes: a zero
            # byte marks data[i] == data[i + 1], so zero stretches are
            # exactly the runs of length at least two.  The same cost
            # model as the small-input branch decides whether splicing
            # those sparse long runs into a pre-interleaved canvas
            # beats the plain loop.
            probe_word = int.from_bytes(sample, "little")
            probe_adj = (probe_word ^ (probe_word >> 8)).to_bytes(span, "little")
            bin_table = bytes([0] + [1] * 255)
            probe_marks = probe_adj.translate(bin_table)
            stretches = probe_marks.count(b"\x01\x00") + (probe_adj[:1] == b"\0")
            splice_wins = 600 * stretches < 20 * span + 85 * (span - probe_adj.count(b"\0"))
            size = -1 if splice_wins else 0

        if size < 0:
            whole = int.from_bytes(data, "little")
            adj = (whole ^ (whole >> 8)).to_bytes(n, "little")
            marks = adj.translate(bin_table)
            canvas = bytearray(n + n)
            canvas[::2] = data
            canvas[1::2] = b"1" * n
            chunks = []
            push = chunks.append
            cursor = 0
            find_zero = adj.find
            find_one = marks.find
            while True:
                start = find_zero(b"\0", cursor)
                if start < 0:
                    break
                # marks[-1] is always 1 (adj[-1] is data[-1] itself),
                # so this search never fails for a found start.
                stop = find_one(b"\x01", start + 1) + 1
                push(canvas[cursor + cursor:start + start])
                run = stop - start
                push(table[data[start]][run] if run < 129
                     else data[start:start + 1] + str(run).encode())
                cursor = stop
            push(canvas[cursor + cursor:])
            out = b"".join(chunks)
        elif size:
            cache = {}
            parts = []
            ap = parts.append
            pend_c = -1
            pend_n = 0
            for i in range(0, n, size):
                chunk = data[i:i + size]
                try:
                    first_c, first_n, body, rest, last_c, last_n, single = cache[chunk]
                except KeyError:
                    runs = []
                    prev = chunk[0]
                    count = 1
                    for c in chunk[1:]:
                        if c == prev:
                            count += 1
                        else:
                            runs.append((prev, count))
                            prev = c
                            count = 1
                    runs.append((prev, count))
                    if len(runs) == 1:
                        entry = (prev, count, b"", b"", prev, count, True)
                    else:
                        body = b"".join(table[c][k] for c, k in runs[:-1])
                        rest = b"".join(table[c][k] for c, k in runs[1:-1])
                        entry = (runs[0][0], runs[0][1], body, rest,
                                 runs[-1][0], runs[-1][1], False)
                    cache[chunk] = entry
                    first_c, first_n, body, rest, last_c, last_n, single = entry
                if single:
                    if first_c == pend_c:
                        pend_n += first_n
                    else:
                        if pend_c >= 0:
                            try:
                                ap(table[pend_c][pend_n])
                            except IndexError:
                                ap(bytes([pend_c]) + str(pend_n).encode())
                        pend_c = first_c
                        pend_n = first_n
                elif first_c == pend_c:
                    pend_n += first_n
                    try:
                        ap(table[pend_c][pend_n])
                    except IndexError:
                        ap(bytes([pend_c]) + str(pend_n).encode())
                    if rest:
                        ap(rest)
                    pend_c = last_c
                    pend_n = last_n
                else:
                    if pend_c >= 0:
                        try:
                            ap(table[pend_c][pend_n])
                        except IndexError:
                            ap(bytes([pend_c]) + str(pend_n).encode())
                    ap(body)
                    pend_c = last_c
                    pend_n = last_n
            if pend_c >= 0:
                try:
                    ap(table[pend_c][pend_n])
                except IndexError:
                    ap(bytes([pend_c]) + str(pend_n).encode())
            out = b"".join(parts)
        else:
            parts = []
            ap = parts.append
            prev = data[0]
            count = 0
            for c in data:
                if c == prev:
                    count += 1
                else:
                    try:
                        ap(table[prev][count])
                    except IndexError:
                        ap(bytes([prev]) + str(count).encode())
                    prev = c
                    count = 1
            try:
                ap(table[prev][count])
            except IndexError:
                ap(bytes([prev]) + str(count).encode())
            out = b"".join(parts)

out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
with open(out_dir + "/" + out_name, "wb") as fh:
    fh.write(out)
    fh.write(b"\n")
