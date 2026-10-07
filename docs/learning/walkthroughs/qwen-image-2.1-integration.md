# Qwen-Image 2.1 int8 integration on RTX 5000 16GB

### Context

Kora_Studio (D:\AI\Projects\Kora_Studio) — goal: get Qwen-Image working as a visual engine on the RTX 5000 16GB. Session 2026-10-07.

### Explanation

Qwen-Image 2.1 (20B MMDiT) already runs natively on the local ComfyUI 0.39.0 with NO extra nodes: models were pre-downloaded at D:\AI\ComfyUI\models (diffusion_models/qwen_image_2.1_int8_convrot.safetensors 7.3GB, text_encoders/qwen3vl_8b_int8_convrot.safetensors 9.4GB, vae/qwen_image_2.1_vae_bf16.safetensors 0.68GB). Canonical T2I graph: UNETLoader -> ModelSamplingAuraFlow(shift 3.1) -> KSampler(euler/simple, 50 steps, cfg 4) with CLIPLoader type="qwen_image" (auto-detects the 2.1 variant from state-dict keys, see comfy/model_detection.py:970) and EmptySD3LatentImage. Verified live: 1024x576, 50 steps = 320s end-to-end, output matches Kora cartoon style. Delivered: workflows/07_qwen_image_t2i.json (API format with {{prompt}}/{{seed}} placeholders) and QWEN_IMAGE_21 profile in kora/engines/model_profiles.py (model_id qwen-image-2.1-int8). Gotchas: (1) ComfyUI binds 127.0.0.1 only — clients that resolve localhost to ::1 get intermittent connection-refused/reset errors that look like a crash; always use 127.0.0.1. (2) A Nike-like swoosh appeared on the jersey despite a no-logos negative prompt — Qwen-Image 2.1 is logo-prone and the no-logos QC gate needs attention. (3) tests/unit/test_visual_engine.py::test_build_image_workflow fails on clean HEAD (expects noise_seed, pre-existing). (4) Lightning 4-step LoRA (lightx2v/Qwen-Image-2512-Lightning, ~320MB) is NOT downloaded; adding it to models/loras with steps=4 cfg=1 would cut generation to roughly 30-40s.

### Next Steps

Download the Lightning 4-step LoRA and add a draft preset; wire workflow 07 into the visual engine's workflow registry; add a logo-check to visual_qc for Qwen outputs; benchmark 1328x768 hero resolution before promoting past EXPERIMENTAL status.

---
