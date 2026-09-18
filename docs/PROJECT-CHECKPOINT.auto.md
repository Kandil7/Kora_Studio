# Auto Checkpoint (pre-compaction snapshot)

- Time: 2026-09-18T19:49:19.638Z
- Session: ses_f655a7d55ffeOWcq2nNkYLD7r7
- Project: D:\AI\Projects\Kora_Studio

## Recent user messages (tail)
- **user**: check d:\\AI\
- **user**: CONTINUE
- **user**: continue
- **user**: check full d:\\AI\
- **user**: check full d:\\AI\ComfyUI\
- **user**: (kora-studio) PS D:\AI\Projects\Kora_Studio> hf download Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors --local-dir D:\AI\ComfyUI\models
Downloading 'split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors' to 'D:\AI\ComfyUI\models\.cache\huggingface\download\split_files\diffusion_models\ASFXcDQ7l-C6hMdiX12OP9mzY9U=.456f901338bd9eadbded3828b819109a9b68e8a525ca5cf8d0049a69fcfeca1e.incomplete'
split_files/diffusion_models/wan2.2_ti2v(…): 100%|███████████████████████████████████████████████████████████████████████████████████████████████████████████████| 10.0G/10.0G [1:35:00<00:00, 1.75MB/s]
Download complete. Moving file to D:\AI\ComfyUI\models\split_files\diffusion_models\wan2.2_ti2v_5B_fp16.safetensors
D:\AI\ComfyUI\models\split_files\diffusion_models\wan2.2_ti2v_5B_fp16.safetensors
(kora-studio) PS D:\AI\Projects\Kora_Studio> hf download Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors --local-dir D:\AI\ComfyUI\models
>> 
Downloading 'split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors' to 'D:\AI\ComfyUI\models\.cache\huggingface\download\split_files\text_encoders\e3m-hbYBpEOgwGy9UlpS-Ubxoak=.c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68.incomplete'
split_files/text_encoders/umt5_xxl_fp8_e(…):  82%|██████████████████████████████████████████████████████████████████████████████████████████▋                    | 5.50G/6.74G [1:25:52<16:55,
- **user**: (kora-studio) PS D:\AI\Projects\Kora_Studio> hf download Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors --local-dir D:\AI\ComfyUI\models
Downloading 'split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors' to 'D:\AI\ComfyUI\models\.cache\huggingface\download\split_files\diffusion_models\ASFXcDQ7l-C6hMdiX12OP9mzY9U=.456f901338bd9eadbded3828b819109a9b68e8a525ca5cf8d0049a69fcfeca1e.incomplete'
split_files/diffusion_models/wan2.2_ti2v(…): 100%|███████████████████████████████████████████████████████████████████████████████████████████████████████████████| 10.0G/10.0G [1:35:00<00:00, 1.75MB/s]
Download complete. Moving file to D:\AI\ComfyUI\models\split_files\diffusion_models\wan2.2_ti2v_5B_fp16.safetensors
D:\AI\ComfyUI\models\split_files\diffusion_models\wan2.2_ti2v_5B_fp16.safetensors
(kora-studio) PS D:\AI\Projects\Kora_Studio> hf download Comfy-Org/Wan_2.2_ComfyUI_Repackaged split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors --local-dir D:\AI\ComfyUI\models
>> 
Downloading 'split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors' to 'D:\AI\ComfyUI\models\.cache\huggingface\download\split_files\text_encoders\e3m-hbYBpEOgwGy9UlpS-Ubxoak=.c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68.incomplete'
split_files/text_encoders/umt5_xxl_fp8_e(…): 100%|███████████████████████████████████████████████████████████████████████████████████████████████████████████████| 6.74G/6.74G [1:40:11<00:00,
- **user**: how to test it
- **user**: fix kora video generate "Egyptian man cooking in kitchen" -o scene1.mp4
- **user**: Find all code related to the `kora video generate` CLI command. I need to understand:
1. The CLI command definition (likely in `kora/cli/` or similar)
2. The visual engine that handles video generation (`kora/engines/visual.py` or similar)
3. Any ComfyUI integration code (`kora/providers/comfyui.py`)
4. The workflow templates used for generation

Search for: "video generate", "visual generate", "VisualEngine", "ComfyUIVisualEngine", "wan", "comfyui" in the kora/ directory.

Return: file paths, class/function names, and the key logic flow from CLI → engine → ComfyUI API.

> Regenerate a curated checkpoint with /checkpoint.