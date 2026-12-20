# Fastest Run-Length Encoder

[![make.fun competition](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/muskabc/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/muskabc/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Encodes one line of lowercase letters by run length: every maximal run of
the same letter becomes that letter followed by the run's decimal length,
so `aaabbc` becomes `a3b2c1`. The program reads the single file in the
input directory and writes the encoding to the matching `.out` file in the
output directory.

It is built for speed on lines up to 900,000 letters. A short sample of
the input picks the strategy: a whole-line single run is answered
directly; highly repetitive input is encoded through a cache of
pre-encoded 128-byte blocks (merging the run that straddles each block
boundary); two-letter input uses the same cache with 10-byte blocks; and
everything else runs one tight loop over the bytes, appending pre-built
letter+count pieces from a table. Only the Python standard library is
used, and no regular expressions are imported.

## Run it

```sh
MAKEFUN_INPUT_DIR=/input MAKEFUN_OUTPUT_DIR=/output python3 -P -s main.py
```

`MAKEFUN_INPUT_DIR` defaults to `/input` and `MAKEFUN_OUTPUT_DIR` to
`/output`. The input directory holds one `<id>.in` file containing a
single line of lowercase letters; the answer is written to
`<id>.out` in the output directory.
