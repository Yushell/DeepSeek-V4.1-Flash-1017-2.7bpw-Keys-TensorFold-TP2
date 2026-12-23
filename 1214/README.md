# DeepSeek-V4.1-Flash-1214 · EXL3-YAQA 2.86 bpw + L10-35 overlay · TensorFold TP2 (2x GB10)

What our two GB10 nodes serve today: **DeepSeek-V4.1-Flash-1214** with 1,048,576 tokens of context, 16 streams, images, prefix caching in every slot, and chats that survive a restart. It is [MiaAI-Lab's v1.5.2 two-Spark recipe](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/tree/v1.5.2) plus eight engine patches, a small launcher patch and our settings.

Everything below was measured on a 2x GB10 pair (128 GB unified memory each, two RoCE rails) in December 2026. The lane answers on `:8888` as `DeepSeek-V4.1-Flash-1214`. **The weights are not hosted here.**

## Credits and attributions

- **The model and its Engram tables**: [DeepSeek-AI](https://huggingface.co/deepseek-ai), [DeepSeek-V4.1-Flash-1214](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) (MIT).
- **The 2.86 bpw pack and the overlay**: [74k1](https://huggingface.co/74k1), [EXL3-YAQA](https://huggingface.co/74k1/DeepSeek-V4.1-Flash-1214-EXL3-YAQA) and [EXL3-YAQA-ablit](https://huggingface.co/74k1/DeepSeek-V4.1-Flash-1214-EXL3-YAQA-ablit) (MIT).
- **The recipe**: [MiaAI-Lab](https://github.com/MiaAI-Lab), v1.5.2 (Apache-2.0): launcher, image build, vision sidecar, test tools and patches `0001` to `0118`. Its [CREDITS.md](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/blob/v1.5.2/CREDITS.md) names everyone behind those.
- **The engine**: [TensorFold](https://github.com/ashhart/TensorFold) by [ashhart](https://github.com/ashhart) and contributors, pinned at [`83b5b7f1`](https://github.com/ashhart/TensorFold/tree/83b5b7f186570f74066f31454b43f499d54a8628) (Apache-2.0).
- **Patches `0119` to `0122`** (faster prompt reading and decoding): [npushkarev](https://github.com/npushkarev), PRs [#257](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/257), [#262](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/262) and [#263](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/263).
- **Patches `0123` and `0124`** (keep a cancelled prompt's work, prepared-image cache): [volfco](https://github.com/volfco), PRs [#267](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/267) and [#228](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/228).
- **Patch `0125`** (safer chat restore): [lxman](https://github.com/lxman), PR [#292](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/pull/292), a backport of [Agent-Mirak](https://github.com/Agent-Mirak)'s [TensorFold #9830](https://github.com/ashhart/TensorFold/pull/9830).
- **Patch `0126`** (small chat saves): this repo.
- **The house bench**: `kit_bench.py` from [bertholomus](https://github.com/bertholomus)'s [two-Spark recipe](https://github.com/bertholomus/deepseek-v4.1-tensorfold-tp2-2xgb10) (Apache-2.0).
- **The EXL3 format**: [exllamav3](https://github.com/turboderp-org/exllamav3) by [turboderp](https://github.com/turboderp-org) (MIT).

## Results at a glance

Measured 2026-12-22 on this exact build unless a row says otherwise.

| Metric | Result |
|---|---|
| House bench, 1 stream, 384 tokens, median of 3 | **structured 155.5 · prose 61.8 · coding 122.8 tok/s** |
| Several streams at once, 256 tokens each, total | 2 streams 88.3 · 4 streams 130.0 · 8 streams 159.8 · **16 streams 188.2 tok/s** |
| Reading a new prompt | 2K 2,290 to 2,477 · 8K 3,008 to 3,016 · **32K 3,316 to 3,328 tok/s** |
| Follow-up in a 33K-token agent chat | whole reply in **1.1 s**, 99% of the prompt cached (10.7 s the first time) |
| Follow-up in a very long chat, first token | median **1.7 s** at 415K to 469K tokens, **2.0 s** at 476K to 502K |
| Saved per turn in a very long chat | **14 to 18 MB**, with a full copy (about 800 MB at 440K tokens) every 8th save |
| Both nodes killed in the middle of a reply | chat resumed from NVMe, **12 of 12 planted codes recalled**, same reply as before the kill |
| Long context | 432,050-token needle found in 200.5 s (2026-12-20, before `0125` and `0126`); 942,597-token needle found in 659.1 s (2026-12-15, first build) |
| Memory left after loading | 10.6 GiB on the first node, 8.6 GiB on the second |
| Start | 312 to 349 s once prepared |
| Images | 22 of 22 image-order checks |
| Refusals | 3 of 40 on a HarmBench subset, all 4 harmless controls answered (2026-12-20) |

**Not measured:** no general quality test (MMLU, GSM8K, HumanEval or similar) has been run on this pack and overlay here. The quality rows in the [1017 README](../README.md) belong to that model and do not carry over.

## What this adds to stock v1.5.2

| Change | What you get | Setting |
|---|---|---|
| `0119`, `0120` | Prompts read about 17% faster: a 48,406-token prompt went from 2,762 to 3,220 tok/s (2026-12-18, same image, switches off and on) | `PF_MOE_FP8`, `PF_MOE_BF16_Y`, `PF_ROUTER_TC`, `PF_WS_KEEP` |
| `0121`, `0122` | Faster single-stream decode kernels, FP8 Engram projections, and recovery of a tool call that arrives without its opening tag | `ENGRAM_WKV_FP8`, `CUDA_FUSE_DEC` |
| `0123` | A retry after a client timeout continues from what was already read | always on |
| `0124` | A repeated image is not prepared twice | `VISION_CACHE_MIB` |
| `0125` | A chat that fails to restore no longer disturbs other entries | always on |
| `0126` | Small chat saves (next section) | `SESSION_DELTA=1` |

Details, sources and the exact differences from each PR: [patches/README.md](patches/README.md).

## Small chat saves

The engine keeps a chat's newest turns in memory, about 22 of them here. After that, every new turn pushes an older one out to NVMe on both nodes, and the next turn waits for that write. Stock, each of those writes is the whole conversation: about 1.2 GB at 700K tokens.

The engine has a switch for writing only the new part, but it did nothing for a chat in use, because it only applied to chats restored from disk. Patch `0126` makes it work for a chat that stays in memory.

| | Whole saves | `SESSION_DELTA=1` with `0126` |
|---|---|---|
| Size of a save at 414K to 443K tokens | 774 to 807 MB | 14 to 18 MB (the first one 47 MB), a full copy every 8th save |
| Time to write it | 155 to 163 ms | 12 to 13 ms |
| 24 turns in all | about 19 GB (calculated) | 2.72 GB |
| First token with 700 new tokens | 1.79 s, chat at 396K to 413K | 1.57 s at 415K to 469K, 1.73 s at 476K to 502K |
| Decode, prompt reading, memory | | unchanged |

- **What it is worth.** On a healthy drive, about 0.1 to 0.2 s a turn and far less writing. On a drive that stalls it matters much more: our second node's NVMe was 97% full, 6 of 45 test writes of 1.17 GiB took over 1 s and the worst took 13.6 s, and about 1 follow-up in 10 waited 4.5 to 12 s. With space freed (75% full), the worst of 45 writes was 0.26 s.
- **What it costs.** A small save needs the full copy before it. If that file is damaged, up to seven later saves go with it and the chat falls back to an older one.
- **It fails silently.** An upgrade that drops `0126` goes back to whole saves and nothing says so. Check with `scripts/session_saves.py` (see [Verify it](#verify-it)).

## Serve it

Hardware, link and disk needs are the recipe's own: see its [Requirements](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/tree/v1.5.2#requirements). On top of its numbers allow about 98 GiB a node for prepared weights and 64 GiB for saved chats.

1. **Get the recipe and add the patches:**

   ```bash
   git clone --branch v1.5.2 https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks dsv41-1214
   git clone https://github.com/Yushell/DeepSeek-V4.1-Flash-1017-2.7bpw-Keys-TensorFold-TP2 lane
   cd dsv41-1214
   cp ../lane/1214/patches/01*.patch zig/patches-upstream/
   git apply ../lane/1214/patches/launcher-v1.5.2.patch
   bash -c 'source scripts/config.sh; echo "$IMAGE"'
   ```

   The last line must print `tensorfold-dsv41:dsv41-mul1-tp2-b668b53f43c4`. That tag is a hash of the patches, the Dockerfile and the engine pin, so a match means you are building what we run.

2. **Get the weights** on the first node, about 194 GiB:

   ```bash
   hf download 74k1/DeepSeek-V4.1-Flash-1214-EXL3-YAQA --local-dir ~/models/hf/DeepSeek-V4.1-Flash-1214-EXL3-YAQA
   ```

   To serve the pack as published, point `MODEL_DIR` at that folder and skip the next step.

3. **Optional: the overlay.** It replaces 104 tensors in layers 10 to 35 and removes most refusals. Accept the terms on its page first, then graft it into a second folder with the publisher's script:

   ```bash
   cd ~/models/hf
   hf download 74k1/DeepSeek-V4.1-Flash-1214-EXL3-YAQA-ablit --include "r8_a1.5/*" --local-dir yaqa-overlay
   docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/m" -w /m nvcr.io/nvidia/pytorch:26.07-py3 \
     python3 yaqa-overlay/r8_a1.5/apply_wo_b_graft.py --src DeepSeek-V4.1-Flash-1214-EXL3-YAQA \
       --wo-b yaqa-overlay/r8_a1.5/exl3_wo_b_l10_35.safetensors --dst DeepSeek-V4.1-Flash-1214-EXL3-YAQA-ablit
   ```

   `ABLIT_META.json` in the new folder must say 104 tensors were edited, and `native-extra.safetensors` must be there too. The script version we used left that file out; hard-link it from the first folder.

   **We run a variant you can no longer download.** Ours is `r8_a2`, which the publisher has since removed. `r8_a1.5` is the closest one left: it refused 16 of 40 in our screen, against 5 of 40 for `r8_a2` on the same day. The publisher's current default, `r1_a2`, is untested here.

4. **Write the config:** copy [`config/local.sh.example`](config/local.sh.example) to `scripts/local.sh` and fill in the first block.

5. **Prepare and start:**

   ```bash
   ./scripts/prepare.sh    # builds the image, syncs the weights, downloads and packs Engram, builds the GPU kernels
   ./start.sh              # second node first, then this one, then a smoke test
   ```

   With the weights already in place, `prepare.sh` took about 35 minutes here. The first start then took about 10, because it writes the prepared weights; later starts take 5 to 6.

## Verify it

From the recipe checkout, against the running server. With `API_KEY=1` the tools find the key by themselves; only `vision_order.py` needs `--api-key-file ~/.local/state/dsv41-tensorfold/api-key`.

```bash
python3 tools/smoke.py
python3 tools/toolcheck.py
python3 tools/anthropiccheck.py
python3 tools/prompt_reuse.py 40000 --require-counter    # later turns must be about 99% cached
python3 tools/validate.py http://127.0.0.1:8888
python3 tools/vision_order.py                            # 22 of 22
python3 tools/exact.py record --out exact.json           # 39 cases, see the note below
```

**Are the small saves working?** Run a chat past 25 turns, then on either node:

```bash
sudo python3 ../lane/1214/scripts/session_saves.py \
  ~/.cache/dsv41-tensorfold/sessions-DeepSeek-V4.1-Flash-1214-EXL3-YAQA-ablit
```

The chat's line must show deltas. `--verify` also checks every save against its checksum, which is worth doing after a power cut.

**Does a chat survive a crash?** `scripts/deep_chat.py` builds a long synthetic chat with codes hidden in it, grows it turn by turn, and asks for the codes back. The long-chat rows above were measured with it:

```bash
chat() { python3 ../lane/1214/scripts/deep_chat.py --url http://127.0.0.1:8888 --state chat.json \
           --api-key-file ~/.local/state/dsv41-tensorfold/api-key "$@"; }    # no key file with API_KEY=0
chat --init-tokens 420000 --turns 45 --label before --out before.json
chat --recall --label before --out recall-before.json
# kill both ranks, start again, then:
chat --recall --label after --out recall-after.json
```

## Notes and gotchas

- **A crash costs the newest turns' cache, not the chat.** Those turns live only in memory. After the hard kill our 475,439-token chat resumed at 451,456 tokens and read the rest again: 16.8 s to the first token, once.
- **Keep space free on both drives.** Every save is written on both nodes and the slower one sets the pace.
- **The lane does not come back by itself after a power cut.** The containers have no restart policy: run `./start.sh`.
- **Faster prompt reading changes the wording.** With the `0119` and `0120` switches on, greedy replies differed from the same engine without them in 33 of 39 test cases. Every pass/fail check still passed, but do not expect word-for-word equality with a stock build.
- **At 16 streams a greedy reply can differ from the same prompt run alone.** The engine's drafting can settle a near-tie either way ([issue #160](https://github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks/issues/160)). `validate.py` compares 8 at once and matches 8 of 8.
- **`exact.py` can fail `resume_2` and `resume_3` with `cached=0` on a healthy build.** Saves sit on a 16-token grid, and with some random salts the save point lands one token past the text the prompts share. Run it again with `--like <a record that passed>` before calling it a fault. With v1.5.2's prompts this build has 39 cases, 0 errors and 0 failed checks.
- **`PREFILL_OLDEST_PCT=25` protects long prompts.** With three clients sending 6.6K-token prompts nonstop, a 98,225-token prompt was still unanswered after 248 s at 0, and finished in 183.9 s at 25. The price: the slowest short request went from 12.5 to 57.4 s (2026-12-17, 8 slots).
- **`VISION_IDLE_UNLOAD_S=0` keeps the image model loaded.** The recipe's 60 s default frees memory but adds about 5 s to the first image after a pause.
- **Both rails need MTU 4500 that survives a reboot.** Set it in netplan; the launcher prints what it finds.

**Licenses:** this repo's scripts, config and notes are Apache-2.0. The patches are Apache-2.0, as the recipe and TensorFold are. The model, the pack and the overlay are MIT at their sources. Not affiliated with any of the authors above.
