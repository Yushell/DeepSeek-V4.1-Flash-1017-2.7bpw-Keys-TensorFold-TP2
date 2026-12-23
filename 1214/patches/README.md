# Patches for the 1214 lane

Eight engine patches and one launcher patch on top of
[MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks)
v1.5.2 (`f8a363081c`), which pins [ashhart/TensorFold](https://github.com/ashhart/TensorFold) at `83b5b7f1`. The engine
patches go into the recipe's `zig/patches-upstream/`, after its own `0001` to `0118`; the image build applies them in
order. `launcher-v1.5.2.patch` goes on the checkout itself.

They are the exact files our lane runs. With them in place the recipe computes the image tag
`tensorfold-dsv41:dsv41-mul1-tp2-b668b53f43c4`; a different tag means something differs.

| Patch | What it does | Where it comes from |
|---|---|---|
| `0119` | Reads prompts with FP8 tensor-core kernels in the routed experts (`PF_MOE_FP8`) | [npushkarev](https://github.com/npushkarev), [PR #257](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/257) |
| `0120` | BF16 expert outputs, tensor-core router, and a prompt workspace that stays allocated (`PF_MOE_BF16_Y`, `PF_ROUTER_TC`, `PF_WS_KEEP`) | npushkarev, PR #257 |
| `0121` | Faster single-stream decode kernels, and recovery of a tool call that arrives without its opening tag | npushkarev, [PR #262](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/262); the recovery is re-wired into v1.5.1's tool parser |
| `0122` | FP8 Engram key and value projections, native CUDA fuse kernel (`ENGRAM_WKV_FP8`, `CUDA_FUSE_DEC`) | npushkarev, [PR #263](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/263); the Engram hunk is refreshed for v1.5.0 |
| `0123` | Keeps the part of a prompt already read when its client disconnects, so a retry continues from there. Optional checkpoints while reading (`PREFILL_SAVE_ROWS`), off here | [volfco](https://github.com/volfco), [PR #267](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/267) |
| `0124` | Bounded cache of prepared images (`VISION_CACHE_MIB`) | volfco, [PR #228](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/228) |
| `0125` | A chat that fails to restore cleans up only its own entry, and a refused slot growth leaves the slot unchanged. Addresses [issue #289](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/issues/289) | [lxman](https://github.com/lxman), [PR #292](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/292), a backport of [Agent-Mirak](https://github.com/Agent-Mirak)'s merged [TensorFold #9830](https://github.com/ashhart/TensorFold/pull/9830); one hunk re-anchored after `0123` |
| `0126` | Small chat saves for a chat that stays in memory (`SESSION_DELTA`) | this repo |
| `launcher-v1.5.2.patch` | Checks the switches above and passes them to both nodes, with tests | the PRs above; `SESSION_DELTA` is ours |

All six recipe PRs were still open on 2026-12-22. The copies here are what we took and renumbered, so a PR may have moved
on since. Every file is Apache-2.0, as the recipe and TensorFold are.

## 0126: small saves for a chat that stays in memory

- **The problem.** The newest turns of a chat stay in memory, about 22 of them here. After that, every new turn pushes an
  older one out to NVMe on both nodes, and the next turn waits for that write. Stock, each write is the whole
  conversation: about 1.2 GB at 700K tokens.
- **Why the engine's own switch did not help.** `TF_DSV41_SESSION_DELTA=1` writes only the pages added since the save the
  chat was restored from, but only a restore from NVMe recorded such a save. A chat in use resumes from memory, so every
  turn was still written whole. In a host test of the store with every turn resumed from memory, 0 of 23 saves were deltas.
- **The change.** A few lines in `zig/src/sessions/store_ram.zig` (+5/−1): a turn resumed from memory builds on the turn it
  resumed. That older turn is always on NVMe by then, because with `skip_covered` off (this family's default) older turns
  are written too.
- **What stays the same.** The file format, the identity of saved chats and every default. Old saves stay readable, and a
  save whose base file is gone is written whole.
- **Tests.** The patch adds a host test: a 24-turn chat gives 20 deltas out of 23 saves, under a quarter of the bytes, and
  a new process resumes the newest saved turn through its chain. The live results are in the [1214 README](../README.md).
