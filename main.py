"""Fastest run-length encoder.

Reads the single input file, writes each maximal run of equal letters as
the letter followed by its decimal length.

Strategy, chosen from a short sample of the input:
- a single run for the whole line is answered directly;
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
    # Table of letter+count pieces for counts 0..128, built with C-level
    # map/add instead of a Python loop over every entry.
    nums = [str(k).encode() for k in range(129)]
    table = [None] * 128
    for c in range(97, 123):
        table[c] = list(map(add, [bytes([c])] * 129, nums))

    sample = data[:32768]
    if sample.count(sample[:1]) == len(sample) and data.count(data[:1]) == n:
        out = data[:1] + str(n).encode()
    else:
        blocks = len(sample) // 128
        distinct = len({sample[i:i + 128] for i in range(0, blocks * 128, 128)})
        if distinct * 2 <= blocks:
            size = 128
        elif len(set(sample[:8192])) == 2:
            size = 10
        else:
            size = 0

        if size:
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
