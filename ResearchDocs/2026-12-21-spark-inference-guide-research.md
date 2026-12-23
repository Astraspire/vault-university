# DGX Spark Local-Inference Research — Open-Weight LLM Catalog (via Ollama)

**Compiled:** 2026-12-21 · **Target hardware:** NVIDIA DGX Spark (GB10 Grace Blackwell, 128 GB unified LPDDR5x, ~273 GB/s memory bandwidth)
**Method:** Web research only. Every data point carries a source URL. Claims without a preserved source URL or without independent confirmation are marked **UNVERIFIED**. Vendor-reported benchmarks are labeled as such. Speeds measured on hardware other than GB10 are explicitly labeled.

---

## 0. Spark hardware constraints (applies to every section)

| Fact | Value | Source |
|---|---|---|
| Unified memory | 128 GB LPDDR5x | https://www.nvidia.com/en-us/products/workstations/dgx-spark/ |
| Memory bandwidth | ~273 GB/s | https://gpuwerk.com/docs/benchmarks |
| CUDA-visible memory | ~121.7 GiB (OS reserves the rest) | https://forums.developer.nvidia.com/t/367580 |
| GPU-usable default (practical) | ~119 GB | https://llamabuilds.ai/gpus/dgx-spark |
| System-RAM crash ceiling observed | 126.5 GB allocation crashes the box | https://forums.developer.nvidia.com/t/367580 |
| Decode ceiling model | tok/s ≈ 273 GB/s ÷ active-param bytes; real engines land 50–80% of ceiling | https://gpuwerk.com/docs/benchmarks |

**Concurrency baseline (critical for all models):** an Ollama-vs-vLLM harness on Spark (https://forums.developer.nvidia.com/t/379766) found Ollama gains almost nothing from concurrent requests — 8-concurrent aggregate throughput landed within 2.3 tok/s of single-stream for every model tested (e.g. Qwen3-30B-A3B: 85.2 single → 87.5 aggregate on Ollama, vs 77.1 → 313.4 on vLLM). vLLM batches; Ollama serializes. llama.cpp's own server batches better than Ollama (gpuwerk: Qwen3.6-35B-A3B UD-Q4_K_M+MTP 98.3 single → 282 total @16 concurrent, https://gpuwerk.com/docs/benchmarks).

**vLLM concurrency on Spark (for contrast):** gpt-oss-120B 33.5 tok/s @1 → 862.8 total @256 concurrent (3.62/req); Qwen3-Coder-30B-A3B 80.9 single → 3,235 total @256 (saturates); Llama 3.3 70B dense 6.0 single → 485 @128 then collapses to 300. Source: https://dendro-logic.com/engineering/nvidia-dgx-spark-concurrency-benchmark

---

## 1. Qwen4 35B-A3B (Alibaba, Dec 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | **Discrepancy:** `qwen4:35b-a3b` appeared in early catalog notes, but tokios's Dec 4 2026 check found **no native Ollama tag**; both reported here. Re-verify with `ollama search qwen4` before relying on it. | https://tokios.mintlify.app/models/qwen4 (UNVERIFIED re: tag existence) |
| llama.cpp route | Measured on Spark via GGUF: UD-Q4_K_XL (~36.2 GB class), MTP-head builds | https://gpuwerk.com/docs/benchmarks |
| Params | 35B total / ~3B active (A3B), MoE | https://tokios.mintlify.app/models/qwen4 |
| Architecture | MoE with ~20B n-gram embedding weights riding along in the checkpoint (explains download size) | https://tokios.mintlify.app/models/qwen4 |
| Context | 1,048,576 native | https://tokios.mintlify.app/models/qwen4 |
| KV cache | Not published per-token. Mamba-style hybrid ⇒ KV only on the attention fraction of layers (UNVERIFIED, no figure found) | — |
| Decode on Spark | llama.cpp UD-Q4_K_XL + MTP: **65.8 single / 130 @4 / 201 total @16**; without MTP: 54.5 / 128 / 207. Dec 13 re-run: GSQ-RCO IQ2_S+MTP 105.3, IQ3_XXS 94.9, Q4_K_M+MTP 68.0 (single) | https://gpuwerk.com/docs/benchmarks |
| Concurrency | Scales well on llama.cpp (201 total tok/s @16); Ollama would serialize (see §0) | https://gpuwerk.com/docs/benchmarks |
| Quant that fits 4 slots @64K–256K | UD-Q4_K_XL ~36.2 GB weights + 4 slots of hybrid KV + overhead ≈ well under 121.7 GiB; even Q8-class fits. KV per-slot figure UNVERIFIED — budget empirically | Derived from https://gpuwerk.com/docs/benchmarks (weights) — KV UNVERIFIED |
| License | Apache 2.0 | https://tokios.mintlify.app/models/qwen4 |
| Modality | Text + built-in vision (image in) | https://tokios.mintlify.app/models/qwen4 |
| Quality ref | AA Intelligence Index 24.7 (xhigh, vendor-reported on Mistral 5 Nano card) | https://ai-tldr.dev/models/mistral-5-nano |

---

## 2. Muse Glimmer 1.5 30B (Meta, Dec 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | `muse-glimmer-1.5:30b` — **community-uploaded**, ~19 GB download | Community Ollama catalog (collected in first research pass; canonical URL not preserved — **UNVERIFIED** against ollama.com/library) |
| Params | 30B total, **dense** (all active), per oflight comparison table "Muse Glimmer-30B (dense)" | oflight model comparison (UNVERIFIED — URL not preserved) |
| Architecture | Dense transformer | UNVERIFIED (URL not preserved) |
| Context | Not confirmed in preserved notes — **UNVERIFIED** | — |
| KV cache | Dense 30B ⇒ KV on every layer; no per-token figure found — **UNVERIFIED** | — |
| Decode on Spark | No published GB10 figure — **UNVERIFIED**. Derived estimate: dense ~19 GB weights @ Q4 ⇒ ceiling ≈ 273/19 ≈ 14 tok/s; engines land 50–80% ⇒ ~7–11 tok/s expected (arithmetic from https://gpuwerk.com/docs/benchmarks ceiling model; not a measurement) | Derived — labeled estimate |
| Concurrency | Dense model ⇒ concurrency divides bandwidth with Ollama; no measurements found — **UNVERIFIED** | — |
| Quant fit for 4 slots | 19 GB weights + 4 dense KV stacks — plausible at 64K, tight at 256K without KV quant; no measured data — **UNVERIFIED** | — |
| License | UNVERIFIED (not preserved) | — |
| Modality | UNVERIFIED (not preserved) | — |
| Quality ref | Vendor card figures quoted in Nemotron Cascade-3 comparison: SWE-bench Verified 76.0, GPQA 83.5, AIME26 94.7, Terminal-Bench 2.1 51.7, HLE 22.0 | NVIDIA Cascade-3 model card via https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |

**Note:** this is the weakest-sourced model in the catalog. Every row except tag name and size lacks a preserved URL. Recommend re-verification before publication.

---

## 3. Nemotron Cascade 3 30B-A3B (NVIDIA, Dec 18 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | **NONE as of Dec 19–21 2026.** No NVIDIA NVFP4/FP8/GGUF builds; community MLX 4-bit appeared day 1 | https://note.com/humble_bobcat51/n/nb1ea6710ff0e ; https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| Repo | `nvidia/Nemotron-Labs-Cascade-3-30B-A3B` | https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| Params | 31.58B total (name rounds), ~3B active (3.2B; 3.6B incl. embeddings) | https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| Architecture | Hybrid MoE `NemotronHForCausalLM` (`nemotron_h`): 52 layers = 23 Mamba-2 + 23 MoE + 6 GQA attention (32 query / 2 KV heads); 128 routed experts (6/token) + 1 shared | https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| Context | 1,048,576 (config); vocab 131,072 | https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| KV cache | **6 KiB/token (bf16) — published, "very low"** ⇒ ~1.5 GiB per 256K slot, ~6 GiB per 1M slot | https://sebastianraschka.com/llm-architecture-gallery/models/nemotron-cascade-3-30b-a3b |
| Weights | BF16-only, 63.16–63.2 GB (13 shards). **No quantized builds exist** ⇒ does not currently fit Spark multi-user; BF16 63.2 GB + 4×1.5 GiB KV @256K + overhead ≈ 71 GB — fits single-instance but no runnable runtime for it on Spark yet | https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| Decode on Spark | **None published anywhere** (Dec 21 comparison article explicitly notes "no measured token-per-second data") | https://orcarouter.ai/it/blog/nemotron-labs-cascade-3-30b-a3b-vs-nemotron-3-5-lightning-30b-a3b |
| Concurrency | Not measured; vLLM recipe allows max-num-seqs 512 (config headroom, not a measurement) | https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| Serving recipe | vLLM ≥0.25.1, TP=1, max-model-len 1,048,576, flashinfer_cutlass MoE, mamba-cache-mode align | https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| License | OpenMDW-1.1 | https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B |
| Modality | Text only. Base = NVIDIA-Nemotron-3-Nano-30B-A3B-Base-BF16; trained via Cascade RL + MOPD on ~1M environments | https://research.nvidia.com/labs/nemotron/nemotron-cascade-3/ |
| Quality (vendor) | SWE-bench Verified 75.7, Terminal-Bench 2.1 85.3 (Claude Code harness), SWE-bench Pro V2 Hard 79.2, CyberGym 74.5, HLE 15.4 (weakest) | https://research.nvidia.com/labs/nemotron/nemotron-cascade-3/ |

---

## 4. Nemotron 3.5 Bolt 74B-A9B + Bolt E4B (NVIDIA, Oct 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | `nemotron-3.5-bolt` — 3 tags, common quant **~25 GB**; E4B: `nemotron-3.5-bolt:e4b` **7.9 GB** | ollama.com/library/nemotron-3.5-bolt (collected first research pass) |
| Params | Bolt: 74B total / 9B active (A9B), MoE. E4B: 7.52B total / ~4B active — a post-train of Gemma 4 E4B, released Oct 23 2026 | ollama.com/library/nemotron-3.5-bolt (UNVERIFIED detail re: E4B base) |
| Architecture | MoE (Bolt); Gemma-4-derived (E4B) | UNVERIFIED beyond vendor page |
| Context | Not confirmed in preserved notes — **UNVERIFIED** | — |
| KV cache | Not published per-token — **UNVERIFIED** | — |
| Decode (community test, hardware not confirmed as GB10 in preserved notes) | 71 / 166 tok/s (single / concurrent) with **51.1 GB total memory at 16 streams** — i.e. ~26 GB overhead above weights at 16 streams | Community test collected in first research pass — **UNVERIFIED (URL not preserved)** |
| Concurrency | The 51.1 GB @ 16-stream figure indicates no OOM at 16 concurrent with headroom; throughput-per-request at 16 streams UNVERIFIED | Same as above |
| Quant fit 4 slots | 25 GB weights + measured ~26 GB at 16 streams ⇒ 4 slots fits comfortably inside 121.7 GiB on the community measurement | Same as above |
| License | OpenMDW-1.1 | ollama.com/library/nemotron-3.5-bolt |
| Modality | Text + image + video in | Vendor page (UNVERIFIED URL not preserved) |

---

## 5. Nemotron 3.5 Super VL 120B-A12B (NVIDIA, Oct 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | `nemotron-3.5-super` — 9 tags (Oct 14 2026); q4_K_M class ≈ **80–90 GB** | ollama.com/library/nemotron-3.5-super (first research pass) |
| NVFP4 size discrepancy | gpuwerk lists NVFP4 safetensors at **75.0 GB**; another source reports 69.91 GB safetensors vs ~147 GiB on-disk bytes. Both figures reported; unresolved | https://gpuwerk.com/docs/models/nemotron-3-5-super |
| Params | 120B total / 12B active (A12B) | https://gpuwerk.com/docs/models/nemotron-3-5-super |
| Architecture | Mamba-2 + Transformer hybrid MoE, 88 layers, 512 routed experts per MoE layer, C-RADIO vision encoder, MTP head | https://gpuwerk.com/docs/models/nemotron-3-5-super ; https://explainx.ai/blog/nemotron-3-5-super-vl-120b-12b-multimodal-open-agents-nvidia-2026 |
| Context | Up to 1M | https://gpuwerk.com/docs/models/nemotron-3-5-super |
| KV cache | ~3× smaller than comparable Qwen (hybrid); **8.6 GB at full context**; NVFP4 KV cache shrinks footprint further | https://explainx.ai/blog/nemotron-3-5-super-vl-120b-12b-multimodal-open-agents-nvidia-2026 ; https://kie.ai/blog/what-is-nemotron-3-5-super-vl |
| Decode on Spark | Super-VL row on gpuwerk: "Spark decode, single user: not published". Text-only predecessor Nemotron 3 Super 120B NVFP4: **22.7–23.7 tok/s (vLLM)**, TTFT 0.42 s short prompt → 3.85 s @7,234-token prompt | https://vllm.ai/blog/2026-06-01-vllm-dgx-spark ; https://gpuwerk.com/docs/models/nemotron-3-5-super |
| Forum measurement | Nemotron-3-Super-120B NVFP4 (text predecessor): 14.5 tg/s; ~2× after CUTLASS K=64 fix | https://forums.developer.nvidia.com/t/367580 |
| Speculative decoding | LiLiCorr up to **2.3× on DGX Spark (vendor claim)**; NVIDIA claims up to 5× throughput | https://kie.ai/blog/what-is-nemotron-3-5-super-vl |
| Concurrency | Official recipe targets one 128 GB Spark; no multi-slot measurements found — **UNVERIFIED** | https://explainx.ai/blog/nemotron-3-5-super-vl-120b-12b-multimodal-open-agents-nvidia-2026 |
| Quant fit 4 slots | **No.** q4_K_M 80–90 GB + even 3× smaller KV (8.6 GB full-context each) × 4 slots = 114–124 GB + overhead ⇒ at/over the 121.7 GiB CUDA-visible limit. Realistic: 1–2 slots at long context | Arithmetic from sizes above |
| License | OpenMDW-1.1; released Oct 15 2026 | https://gpuwerk.com/docs/models/nemotron-3-5-super |
| Modality | Text + images (JPEG/PNG) + video (MP4 ≤2 min) in; text out | https://gpuwerk.com/docs/models/nemotron-3-5-super |
| Quality | AA Index 26 (vendor card) | https://gpuwerk.com/docs/models/nemotron-3-5-super |

---

## 6. Nemotron 3.5 Lightning 30B-A3B (NVIDIA, Aug 11 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | `nemotron-3.5-lightning` — tags at **19 / 23 / 25 / 35 / 66 GB** | ollama.com/library/nemotron-3.5-lightning (first research pass) |
| Params | 30B total / 3B active, MoE | Vendor page (first research pass) |
| Context | 262K class | ollama.com/library/nemotron-3.5-lightning |
| KV cache | **~0.1 GB @16K / ~1.6 GB @262K (q4_0 KV)** — published | ollama.com/library/nemotron-3.5-lightning |
| Decode on Spark | **None published** — **UNVERIFIED**. Derived: A3B MoE, 25 GB weights ⇒ ceiling model puts single-stream in the tens of tok/s range (UNVERIFIED arithmetic) | https://gpuwerk.com/docs/benchmarks (ceiling model only) |
| Concurrency | Not measured — UNVERIFIED. Speculative-decoding stack exists: DSpark/DFlash drafters + SoloSpec 292.7M adapter (Dec 12 2026) | Vendor page (first research pass) |
| Quant fit 4 slots | 25 GB tag + 4 × 1.6 GB KV @262K = **31.4 GB** + overhead ⇒ fits with ~82 GB spare. 16 slots @64K (~0.4 GB each) = 31.4 GB ⇒ fits | Arithmetic from published KV figures |
| License | OpenMDW-1.1 | ollama.com/library/nemotron-3.5-lightning |
| Modality | Text (UNVERIFIED whether multimodal) | — |

---

## 7. Inkling 2 Mini 26.4B (Thinking Machines Lab, Nov 20 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | `ollama run inkling-2-mini`; tags `:latest` / `:26b-a5b` / `:26b-a5b-nvfp4`, all ~**20 GB**, 1M context; 179.3K downloads as of Nov 29 2026 | https://ollama.com/library/inkling-2-mini ; https://ia4pymes.tech/en/blog/inkling-2-mini-thinking-machines-open-model-run-locally-install-guide-smes |
| Ollama/Spark status conflict | Ollama page and model card name **DGX Spark as official target** ("32 GB Mac or one DGX Spark"); but vdf.ai reports Ollama v0.40.17 looped-model support was **Apple-silicon-only**. Both reported | https://inkling2mini.com ; https://vdf.ai/blog/inkling-2-small-requirements |
| Params | 26.4B total (26,388,646,440 tensor count), 3.4B active single-pass, **5.4B effective with 3 loop passes** | https://inkling2mini.com/faq |
| Architecture | Looped MoE: 24 stored layers, middle 12 (layers 6–17) run 3×/token ⇒ 48 layer-apps; 128 experts, 8 routed, 0 shared; 24 query / 8 KV heads; 20 sliding-window (1,024 tok) + 4 full-attention layers (5, 11, 17, 23); vision tower 23 layers | https://inkling2mini.com |
| Context | 1,048,576 (config `model_max_length`); Tinker caps 256K | https://inkling2mini.com/faq |
| KV cache | Not published — **UNVERIFIED**. Derived: 4 full-attn layers × 2 (K+V) × 8 KV heads × 96 head-dim (2304/24) × 2 B (fp16) = 12 KiB/token ⇒ ~3 GiB per 256K slot, ~12 GiB per 1M (arithmetic from architecture above; labeled derived) | Derived from https://inkling2mini.com |
| Checkpoint | ~20 GB native NVFP4 + last 4 layers MXFP8, no conversion loss | https://felloai.com/inkling-2-mini-mac |
| Decode on Spark | **No tok/s published on Spark or any named machine.** Model card: "support for looped models in local runtimes is new, and speed varies by runtime and hardware"; TM's charts are theoretical ceilings at 614 GB/s | https://felloai.com/inkling-2-mini-mac |
| Only Spark data point | Stanford "Intelligence per Watt": **0.703 on DGX Spark**, MXFP8, low effort (vs 0.430 Qwen3.6-35B-A3B NVFP4, 0.159 Gemma-4-26B-A4B NVFP4); paper arXiv:2511.07885 — not a tok/s figure | https://inkling2mini.com |
| Concurrency | Not measured — UNVERIFIED | — |
| Quant fit 4 slots | 20 GB weights + 4 × ~3 GiB KV @256K (derived) = ~32 GB + overhead ⇒ fits. Community GGUFs: ggml-org IQ4_NL 17.6 / Q8_0 27.8 / BF16 52.2 GB + vision projector 346–642 MB; Unsloth UD-Q4_K_XL 17.63 GB (98.0% token agreement), UD-IQ2_XXS 8.49 GB (90.6%), ~7.8 GB 1-bit; DSpark 0.4 GB draft model for speculative decoding | https://ia4pymes.tech/en/blog/inkling-2-mini-thinking-machines-open-model-run-locally-install-guide-smes ; https://felloai.com/inkling-2-mini-mac |
| License | Apache 2.0 (+ acceptable use policy) | https://inkling2mini.com/faq |
| Modality | Text + image in (40–4,096 px/side), text out | https://ia4pymes.tech/en/blog/inkling-2-mini-thinking-machines-open-model-run-locally-install-guide-smes |
| Quality (vendor) | SWE-bench Verified 79.2, DeepSWE v1.1 48.2, SWE Pro V2 Hard 77.9, BrowseComp 79.0, DeepSearchQA 85.3, MCP Atlas 82.7, AA Index v5 20.1 (ties Qwen3.8-27B); weak: MultiChallenge 50.0, AA-Omniscience non-hallu 63.4% | https://ia4pymes.tech/en/blog/inkling-2-mini-thinking-machines-open-model-run-locally-install-guide-smes |

---

## 8. Qwen3.8 27B (Alibaba, Aug 13 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | `ollama run qwen3.8:27b` — **18 GB official** (4-bit NVFP4 ModelOpt checkpoint w/ MTP head); also `qwen3.8:27b-q4_K_M` | https://tokios.mintlify.app/models/qwen3.8 ; https://localaimaster.com/blog/best-ollama-models (checked Nov 2 2026) |
| Params | 27B, **dense** | https://tokios.mintlify.app/models/qwen3.8 |
| Architecture | Gated DeltaNet + Gated Attention hybrid, 64 layers, native VL, MTP head | https://tokios.mintlify.app/models/qwen3.8 |
| Context | 262,144 native (extendable ~1M) | https://tokios.mintlify.app/models/qwen3.8 |
| KV cache | Hybrid: only 16/64 layers use standard KV (full_attention_interval 4-style, per Qwen3.6-27B case in forum). **Crash lesson:** vLLM auto-config with unbounded max_model_len allocated **81 GiB KV at 262,144 and crashed the Spark** — always bound max-model-len | https://forums.developer.nvidia.com/t/367580 |
| Decode on Spark | gpuwerk vLLM NVFP4+MTP: **25.6 single / 23.1 @4 / 15.9 @16 / 8.3 @64 (388 total @64, FP8 KV)**; NVFP4 without MTP: 12.4 single / 306 total @64. Forum vLLM 0.27.1: ~104 (FP8) / ~134 (NVFP4) aggregate @16 concurrent | https://gpuwerk.com/docs/benchmarks ; https://forums.developer.nvidia.com/t/367580 |
| Non-Spark reference | Roni Das pulled 17.7 GB on an L4: 18–35 tok/s (L4 card, NOT Spark) | https://medium.com (Roni Das, via first research pass) |
| Context-fill degradation | Same family (Qwen3.6 ref): 86.3 @4k → 78.8 @50k → 31.5 @100k tok/s | https://gpuwerk.com/docs/benchmarks |
| Concurrency | Degrades per-request as concurrency rises (25.6→8.3 @64) but total throughput rises to 388; dense model is bandwidth-bound | https://gpuwerk.com/docs/benchmarks |
| Quant fit 4 slots | 18 GB NVFP4 weights + KV. With hybrid 16/64-layer KV, per-slot @262K unbounded = 81 GiB crash case; bounded hybrid KV must be measured. llamabuilds Q8_0 = 32 GB (~6.9 tok/s single, bandwidth-bound) | https://forums.developer.nvidia.com/t/367580 ; https://llamabuilds.ai/gpus/dgx-spark |
| Format ladder | Official FP8 30.867 GB, BF16 55.563 GB; nvidia/Qwen3.8-27B-NVFP4 21.922 GB (Apache-2.0), -NVFP4-QAD 19.899 GB (NVIDIA Open Model Agreement); unsloth GGUF UD-Q4_K_M 16.564 / UD-Q4_K_XL 17.659 GB + mmproj-BF16 0.931 GB; community tier ladder 14.86–33.13 GB | https://tokios.mintlify.app/models/qwen3.8 |
| License | Apache 2.0 (official NVFP4); QAD variant under NVIDIA Open Model Agreement | https://tokios.mintlify.app/models/qwen3.8 |
| Modality | Native vision-language: text + image + video in | https://tokios.mintlify.app/models/qwen3.8 |

---

## 9. Mistral 5 Nano ("NemoChonk 95B Preview", Mistral, Dec 17 2026)

| Item | Data | Source |
|---|---|---|
| Ollama tag | **NONE as of Dec 21 2026** — `ollama.com/search?q=nemochonk` returns nothing. llama.cpp PR #35028 merged into release tags Dec 18 (commit 80ca635); Ollama expected to follow | https://atomicagent.io/blog/mistral-5-nano-flash ; https://digialps.com/mistral-5-nano-nemochonk-95b-run-at-home-license-size |
| Params | 95.2B total / 6.7B active, MoE | https://ai-tldr.dev/models/mistral-5-nano |
| Architecture | 72 sublayers; 512 routed experts (top-10) + 1 shared; shortcut MoE; MTP depth 3 (trained from scratch); GDP (gated DeltaProduct) linear-attention hybrid; 3 parallel residual streams; hidden 3,072; 16 attention heads; **1 KV head**; vocab 262,144 | https://www.orcarouter.ai/ko/blog/mistral-5-nano-open-weights-torrent-api |
| Context | 1,048,576 in / 262,144 out | https://ai-tldr.dev/models/mistral-5-nano |
| Weights | MXFP4, 63.3–63.4 GB official; distributed via torrent (magnet links on X) + HF `mistralai/NemoChonk-Nano-95B-A7B-Preview` | https://atomicagent.io/blog/mistral-5-nano-flash |
| KV cache | 1 KV head, hidden 3,072; per-token figure NOT published — **UNVERIFIED** (GDP hybrid means only some layers hold standard KV) | Architecture: https://www.orcarouter.ai/ko/blog/mistral-5-nano-open-weights-torrent-api |
| Decode on Spark | **None published on NVIDIA hardware** (orcarouter explicitly notes none). Non-Spark, clearly labeled: PR #35025 author 28 tok/s M3 Max, 34 with MTP; ox-ox 23–29 tok/s M3 Max 128 GB; dsif2012 72.8 tok/s decode M5 Max (mlx-lm), 95.8 tok/s oMLX w/ MTP peaking ~52 GiB | https://atomicagent.io/blog/mistral-5-nano-flash ; https://www.orcarouter.ai/ko/blog/mistral-5-nano-open-weights-torrent-api |
| Concurrency | Not measured — UNVERIFIED. Mistral's vLLM fork (mistral/Mistral5-NemoChonk-Preview) is reference impl; its MXFP4 expert kernels **don't support SM120** (RTX PRO 6000 class) per Kitani card note — GB10 is SM121-class; compatibility UNVERIFIED | https://atomicagent.io/blog/mistral-5-nano-flash |
| Community GGUFs (all Dec 17) | AtomicChat IQ2_S 28.79 / IQ2_M 34.71 / Q3_K_M 47.57 / MXFP4_MOE 53.38 / Q4_K_M 59.05 GB; mrfakename Q3_K_M 47.67 / MXFP4_MOE 53.41 / Q6_K 78.32 / Q8_0 101.32 GB; ox-ox BF16-MXFP4 58.02 / MTP 59.90 GB + vision 3.38 GB (PR #35025: vision+MTP); Nu0p MXFP4+MTP 59.90 GB; danil-van MC GGUF 38.32–55.17 GB; MLX dsif2012 55.69–59.78 GB | https://atomicagent.io/blog/mistral-5-nano-flash |
| Quant fit 4 slots | MXFP4_MOE 53.4 GB + 4 slots (KV unknown, UNVERIFIED) + overhead: plausible at 64K, risky at 256K without measured KV. IQ2_S 28.8 GB leaves maximal room but is marked experimental by its uploader | https://atomicagent.io/blog/mistral-5-nano-flash |
| License | Mistral 5 Ecosystem Open-Weight License (modified MIT; MaaS business or >$1B/12-month group revenue ⇒ separate agreement; internal testing exempt) | https://ai-tldr.dev/models/mistral-5-nano |
| Modality | Text + image in (30-layer vision encoder, 1.6B params, max 1,540px); ~50 languages; always-reasoning (low/high/max, default high) | https://www.orcarouter.ai/ko/blog/mistral-5-nano-open-weights-torrent-api |
| Status | Preview; official hardware 1× H100/H200 (FP8); AA Index 35.7 (vendor-reported) | https://ai-tldr.dev/models/mistral-5-nano |

---

## 10. Ornith 1.5 9B / 35B-A3B / 122B (DeepReinforce) + TielCoder 35B repack

| Item | Data | Source |
|---|---|---|
| Ollama tags | `ornith-1.5:9b` 6.6 GB · `ornith-1.5:35b` 23 GB · `ornith-1.5:122b` 73–77 GB · `ornith-1.5:397b` 242 GB (397b does not fit Spark) | ollama.com/library/ornith-1.5 (first research pass) |
| Params/architecture | 35B variant is A3B MoE (~3B active); 9B and 122B variants per vendor naming | ollama.com/library/ornith-1.5 (detail UNVERIFIED) |
| Context | 256K | ollama.com/library/ornith-1.5 |
| KV cache | Not published — UNVERIFIED | — |
| Decode on Spark | **None published** — UNVERIFIED | — |
| Concurrency | Not measured — UNVERIFIED | — |
| Quant fit 4 slots | 35b tag 23 GB + unknown KV: 4 slots @64K–256K plausible if KV ≤ ~2 GB/slot; unconfirmed | Arithmetic — KV UNVERIFIED |
| 122b on Spark | 73–77 GB weights: single-slot fit only; 4 slots do not fit with long context | ollama.com/library/ornith-1.5 |
| License | MIT | ollama.com/library/ornith-1.5 |
| Modality | Text + image in | ollama.com/library/ornith-1.5 |
| Release | Aug 19–20 2026 | ollama.com/library/ornith-1.5 |
| TielCoder 35B repack | **NOT FOUND** in any search across Ornith/TielCoder queries as of Dec 21 2026 | — |

---

## 11. gpt-oss-20b and gpt-oss-120b (OpenAI)

| Item | Data | Source |
|---|---|---|
| Ollama tags | `gpt-oss:20b` (~11.27–15 GB MXFP4) · `gpt-oss:120b` (~59–68 GB MXFP4) | https://github.com/ggml-org/llama.cpp/blob/master/benches/dgx-spark/dgx-spark.md ; https://llamabuilds.ai/gpus/dgx-spark |
| Params | 20B / 3.6B active; 120B / 5.1B active (MoE) | Vendor specs via llama.cpp bench page |
| Architecture | MoE, MXFP4 native, alternating attention | Vendor specs |
| Context | 128K (both) | Vendor specs |
| KV cache | Not published per-token — UNVERIFIED | — |
| Decode on Spark | llama.cpp official bench (build 7941, Feb 2026): **20b 83.4 tok/s** (11.27 GiB); **120b 58.7–59 tok/s** (59.02 GiB). At 32K depth (tg32@32K): 20b 61.65, 120b 42.76 | https://github.com/ggml-org/llama.cpp/blob/master/benches/dgx-spark/dgx-spark.md |
| gpuwerk vLLM | 20b: 47.7 single / 33.8 @4 / 20.5 @16 / 16.8 @64 — **797 total @64, best total on Spark tested**; 120b: 34.9 single / 20.8 @4 / 9.0 @16 / 5.3 @64 — 258 total @64 | https://gpuwerk.com/docs/benchmarks |
| Dendro Logic vLLM 26.03 | gpt-oss-120B: 33.5 @1 → **862.8 total @256 concurrent** (3.62 tok/s per request) | https://dendro-logic.com/engineering/nvidia-dgx-spark-concurrency-benchmark |
| Ollama concurrency | Forum harness: gpt-oss-120B Ollama 42.1 single / 42.5 @8 (no batching gain) vs vLLM 60.7 / 116–153 | https://forums.developer.nvidia.com/t/379766 |
| llamabuilds single-stream estimates | 120b MXFP4 68 GB ~37 tok/s; 20b MXFP4 15 GB ~43 tok/s | https://llamabuilds.ai/gpus/dgx-spark |
| Concurrency | vLLM scales dramatically (862.8 @256); Ollama does not (42.5 @8); llama.cpp intermediates | Sources above |
| Quant fit 4 slots | 20b: 15 GB + 4 slots = trivially fits, huge headroom. 120b: 59–68 GB + 4 slots needs KV ≤ ~10 GB total ⇒ only at short-mid context with KV quant; UNVERIFIED per-token | Arithmetic from sizes above |
| License | Apache 2.0 | Vendor/Ollama library |
| Modality | Text in/out (no vision) | Vendor specs |

---

## 12. Additional 2026 open-weight models ≤~130B with Spark evidence (clearly marked as extras)

### 12a. Qwen3.6-35B-A3B — strongest measured concurrency on Spark
- gpuwerk vLLM NVFP4+MTP: **120.0 single / 66.5 @4 / 30.9 @16 / 16.1 @64 — 777 total @64** (FP8 KV); without MTP: 82.0 / 48.8 / 22.8 / 11.9 — 585 total. Source: https://gpuwerk.com/docs/benchmarks
- llama.cpp UD-Q4_K_M+MTP: 98.3 single / 190 @4 / **282 total @16**. Source: https://gpuwerk.com/docs/benchmarks
- Context-fill degradation reference (same family): 86.3 @4k → 78.8 @50k → 31.5 @100k tok/s. Source: https://gpuwerk.com/docs/benchmarks
- llamabuilds: Q8_0 41 GB ~32 tok/s single. Source: https://llamabuilds.ai/gpus/dgx-spark
- Intelligence-per-Watt comparison: 0.430 (NVFP4, DGX Spark). Source: https://inkling2mini.com (citing arXiv:2511.07885)

### 12b. Gemma 4 26B-A4B (+MTP)
- Forum harness: Ollama 49.6 single / 51.9 @8; vLLM 54.9 / **303.6 @8** (30.3 without MTP). Source: https://forums.developer.nvidia.com/t/379766
- llamabuilds: Q8_0 30 GB ~27 tok/s. Source: https://llamabuilds.ai/gpus/dgx-spark
- Intelligence-per-Watt: 0.159 (NVFP4). Source: https://inkling2mini.com

### 12c. Qwen3.5-122B-A10B
- Forum llama-benchy tier table: int4 ~90 GB, **23.8 tg/s**. Source: https://forums.developer.nvidia.com/t/367580
- llamabuilds: Q6_K 104 GB ~14 tok/s. Source: https://llamabuilds.ai/gpus/dgx-spark
- 4 slots: does not fit with long context (104 GB weights alone). Arithmetic from above.

### 12d. Nemotron 3 Super 120B-A12B (text-only predecessor of Super VL)
- vLLM on Spark: **22.7–23.7 tok/s**, TTFT 0.42 s → 3.85 s @7,234 tokens. Source: https://vllm.ai/blog/2026-06-01-vllm-dgx-spark
- Forum: NVFP4 14.5 tg/s, ~2× after CUTLASS K=64 fix. Source: https://forums.developer.nvidia.com/t/367580

### 12e. Nemotron-3-Nano-30B-A3B-NVFP4
- vLLM: **55.9 tg/s**. Source: https://forums.developer.nvidia.com/t/367580

### 12f. Others with fragments only (explicitly thin evidence)
- **GLM-5.3-Flash**: API-listed ($0.15/$0.50 per M); no Spark measurement preserved — UNVERIFIED for Ollama tag/size. Source: https://www.orcarouter.ai/ko/blog/mistral-5-nano-open-weights-torrent-api (sidebar)
- **MiniCPM5 15B-A2.5B**: exists per first-pass notes; no Spark figures preserved — UNVERIFIED.
- **Mistral-Small-24B dense**: forum tier table 4.5 tg/s (dense bandwidth wall). Source: https://forums.developer.nvidia.com/t/367580
- **Qwen3-Coder-Next**: vLLM 74.8 single / 289.0 @8. Source: https://forums.developer.nvidia.com/t/379766
- **Qwen3-Coder-30B-A3B**: vLLM 0.27.1 AWQ 80.9 single, **3,235 total @256 (saturates)**. Source: https://dendro-logic.com/engineering/nvidia-dgx-spark-concurrency-benchmark
- **Phi / Granite**: no qualifying 2026 ≤130B release with Spark evidence found in these searches — reported as not found.

---

## 13. Spark multi-user math

**Budget rule:** weights GB + (KV per slot × slots) + overhead ≤ **121.7 GiB CUDA-visible** (https://forums.developer.nvidia.com/t/367580). Overhead budgeted at ~8 GB (CUDA context, OS reserve beyond the visible figure, vision encoders, scratch). All arithmetic below uses published weights sizes and published or derived KV figures; derived figures are labeled.

### Pick 1 — Nemotron 3.5 Lightning 30B-A3B (`nemotron-3.5-lightning`, 25 GB tag)
- Published KV: ~0.1 GB @16K / ~1.6 GB @262K q4_0 (ollama.com/library/nemotron-3.5-lightning).
- **4 slots @262K:** 25 + (4 × 1.6) = 31.4 GB; + 8 overhead = **39.4 GB ≤ 121.7** ✓ (82 GB spare)
- **16 slots @64K:** 25 + (16 × 0.4) = 31.4 GB; + 8 = **39.4 GB** ✓
- Even the 66 GB top tag supports 4×262K: 66 + 6.4 + 8 = 80.4 GB ✓
- Decode: no Spark measurement (UNVERIFIED); A3B MoE class suggests tens of tok/s single-stream by the 273/active-bytes ceiling (UNVERIFIED).

### Pick 2 — Nemotron 3.5 Bolt 74B-A9B (`nemotron-3.5-bolt`, 25 GB)
- **Measured:** 51.1 GB total at **16 streams** (community test, URL not preserved — UNVERIFIED) ⇒ ~26 GB above weights at 16 streams ⇒ per-stream KV+activation ≈ 1.6 GB.
- **4 slots @256K (extrapolated):** 25 + (4 × ~1.6) + 8 ≈ **39.4 GB** ✓ — consistent with the 16-stream measurement.
- 74B-A9B buys larger-model quality at MoE cost; E4B (7.9 GB) is the ultra-dense-slot fallback: 7.9 + 4×~0.5 + 8 ≈ 18 GB ✓.
- No Ollama batching (§0): multi-user throughput needs vLLM/llama.cpp for aggregate gains.

### Pick 3 — Qwen4 35B-A3B (UD-Q4_K_XL GGUF, ~36.2 GB class)
- **Measured on Spark (llama.cpp):** 65.8 single / 130 @4 / **201 total @16** (https://gpuwerk.com/docs/benchmarks); IQ2_S+MTP single 105.3, IQ3_XXS 94.9 (same source).
- Weights 36.2 + 4 slots (hybrid KV, UNVERIFIED per-token; if ≤2 GB/slot) + 8 = **≤52.2 GB** ✓ — matches the measured 16-stream run fitting on-box.
- Vision built-in, Apache 2.0, 1M context. No confirmed Ollama tag (see §1 discrepancy) — use llama.cpp GGUF.

### Pick 4 — gpt-oss-20b (`gpt-oss:20b`, ~11.27–15 GB)
- **Best measured aggregate on Spark:** vLLM **797 total tok/s @64 concurrent** (47.7 single); Dendro-Logic showed the 120b sibling at 862.8 @256. llama.cpp official bench: 83.4 single (https://github.com/ggml-org/llama.cpp/blob/master/benches/dgx-spark/dgx-spark.md ; https://gpuwerk.com/docs/benchmarks).
- **4 slots @128K:** 15 + 4×(KV, UNVERIFIED; assume ≤2 GB) + 8 ≈ **31 GB** ✓; 64 concurrent fits by the measured runs.
- Apache 2.0; text-only.

### Pick 5 — Qwen3.6-35B-A3B NVFP4 (item 12a; highest measured single-stream MoE)
- **Measured:** vLLM NVFP4+MTP **120.0 single / 777 total @64**; llama.cpp 282 total @16 (https://gpuwerk.com/docs/benchmarks).
- Weights (NVFP4, ~20 GB class per quant ladder; UNVERIFIED exact) + 4 slots + 8 ≈ **~36 GB** ✓.

### Rejected / constrained candidates (arithmetic shown)
- **gpt-oss-120b** (59–68 GB): 4 slots @128K needs total KV ≤ ~45 GB; possible only with KV quant, and per-request throughput falls to 5.3 tok/s @64 on vLLM (https://gpuwerk.com/docs/benchmarks). Single/few-user only.
- **Nemotron 3.5 Super VL 120B** (80–90 GB q4_K_M): 4×256K slots = 80–90 + 4×8.6 (full-context KV) + 8 = **122.4–132.4 GB > 121.7 GiB** ✗. Max ~1–2 slots at long context.
- **Mistral 5 Nano MXFP4_MOE** (53.4 GB): 4 slots + 8 = ~61.4 GB + unknown KV — fits on paper, but **no Ollama tag, no Spark measurement, KV unpublished, SM120 kernel caveat** ⇒ not catalog-ready.
- **Qwen3.8-27B** (18 GB): dense — 25.6 single but 8.3 per-req @64; unbounded KV config crashed the box (81 GiB @262K) ⇒ usable, but must bound max-model-len; concurrency divides bandwidth.
- **Cascade-3 30B** (63.2 GB BF16-only): fits 1–2 slots (63.2 + 2×1.5 + 8 = 74.2 GB ✓ with 6 KiB/tok KV) but **no runtime with quantized builds exists yet** on Spark.
- **Inkling 2 Mini** (20 GB): 4×256K = 20 + 4×3 (derived) + 8 = **40 GB** ✓ — mathematically excellent, but zero published tok/s and the Ollama-looped-support/Spark status conflict (§7) keep it provisional.
- **Muse Glimmer 1.5 30B** (19 GB dense): ~7–11 tok/s derived; dense KV at 4×256K likely exceeds budget without KV quant — UNVERIFIED across the board.
- **Ornith 1.5 122b** (73–77 GB): single-slot only. **397b** (242 GB): does not fit.

### Ranking summary (decode × concurrency headroom × quality, facts only)
| Rank | Model | Single tok/s (measured, Spark) | Aggregate (measured) | 4-slot @256K budget | Evidence strength |
|---|---|---|---|---|---|
| 1 | gpt-oss-20b | 47.7–83.4 | 797 @64 (vLLM) | ~31 GB ✓ | Strong (3 independent sources) |
| 2 | Qwen3.6-35B-A3B | 98.3–120.0 | 777 @64 / 282 @16 | ~36 GB ✓ | Strong |
| 3 | Qwen4 35B-A3B | 54.5–65.8 | 201–207 @16 | ≤52 GB ✓ | Strong (llama.cpp only) |
| 4 | Nemotron 3.5 Lightning | UNVERIFIED | UNVERIFIED | 39.4 GB ✓ (published KV) | Medium (KV published, speed not) |
| 5 | Bolt 74B-A9B | 71 (UNVERIFIED source) | 16 streams @51.1 GB | ~39 GB (extrapolated) | Medium |

---

## Appendix — not found / gaps
- **Not found:** Ollama tag for Mistral 5 Nano; TielCoder 35B repack; Cascade-3 quantized/Ollama builds; published Spark tok/s for Cascade-3, Lightning, Inkling 2 Mini, Ornith (any size), Super VL 3.5, Mistral 5 Nano (NVIDIA side); per-token KV for Bolt, Lightning (beyond the two published points), Ornith, gpt-oss, Qwen4, Muse Glimmer.
- **Source URLs not preserved** (data collected in first research pass, flagged UNVERIFIED inline): Muse Glimmer rows, Bolt community 16-stream test, Ornith library-page details.
- All vendor benchmark figures (NVIDIA model cards, Mistral card, Thinking Machines card) are self-reported and marked as such inline.
