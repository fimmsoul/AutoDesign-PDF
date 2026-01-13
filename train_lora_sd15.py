"""
Stable Diffusion 1.5 LoRA 학습 (M1 Max MPS)
AutoDesign PDF 프로젝트

M1 Max에서 실행 가능한 경량 LoRA 학습
"""

import os
import sys
import json
import torch
from pathlib import Path
from PIL import Image
from tqdm import tqdm

# MPS 확인
device = "mps" if torch.backends.mps.is_available() else "cpu"
print(f"🔧 디바이스: {device}")

from diffusers import StableDiffusionPipeline, DDPMScheduler
from transformers import CLIPTextModel, CLIPTokenizer
from peft import LoraConfig, get_peft_model
import torch.nn.functional as F

# 설정
TRAINING_DATA_DIR = "/Users/davidkym/Desktop/Designer/training_data"
OUTPUT_DIR = "/Users/davidkym/Desktop/Designer/lora_sd15"
MODEL_ID = "runwayml/stable-diffusion-v1-5"

# 학습 하이퍼파라미터 (M1 Max 최적화)
CONFIG = {
    "train_steps": 500,          # 학습 스텝 (500 = 약 30분)
    "learning_rate": 1e-4,
    "lora_rank": 4,              # 낮은 rank = 적은 메모리
    "batch_size": 1,
    "resolution": 512,
    "seed": 42,
}


def load_training_images():
    """학습 이미지 로드"""
    metadata_path = os.path.join(TRAINING_DATA_DIR, "metadata.json")
    
    if not os.path.exists(metadata_path):
        print("❌ 학습 데이터가 없습니다. prepare_training_data.py를 먼저 실행하세요.")
        return []
    
    with open(metadata_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)
    
    data = []
    for item in metadata:
        image_path = os.path.join(TRAINING_DATA_DIR, item["image"])
        if os.path.exists(image_path):
            try:
                img = Image.open(image_path).convert("RGB")
                img = img.resize((CONFIG["resolution"], CONFIG["resolution"]))
                data.append({
                    "image": img,
                    "caption": item["caption"]
                })
            except Exception as e:
                print(f"   ⚠️ 이미지 로드 실패: {item['image']}")
    
    return data


def train_lora():
    """LoRA 학습 실행"""
    
    print("=" * 60)
    print("🚀 Stable Diffusion 1.5 LoRA 학습")
    print("=" * 60)
    print(f"   디바이스: {device}")
    print(f"   모델: {MODEL_ID}")
    print(f"   학습 스텝: {CONFIG['train_steps']}")
    print(f"   LoRA Rank: {CONFIG['lora_rank']}")
    
    # 학습 데이터 로드
    print("\n📌 학습 데이터 로드 중...")
    training_data = load_training_images()
    print(f"   ✅ {len(training_data)}개 이미지 로드됨")
    
    if len(training_data) == 0:
        return
    
    # 출력 폴더 생성
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 모델 로드
    print("\n📌 Stable Diffusion 1.5 모델 로드 중...")
    print("   ⏳ 처음 실행 시 모델 다운로드에 시간이 걸립니다...")
    
    try:
        pipe = StableDiffusionPipeline.from_pretrained(
            MODEL_ID,
            torch_dtype=torch.float32,  # MPS는 float32 권장
            safety_checker=None,
            requires_safety_checker=False
        )
        pipe = pipe.to(device)
        
        # 메모리 최적화
        pipe.enable_attention_slicing()
        
        print("   ✅ 모델 로드 완료!")
        
    except Exception as e:
        print(f"   ❌ 모델 로드 실패: {e}")
        print("\n💡 대안: 인터넷 연결 확인 또는 huggingface-cli login 실행")
        return
    
    # LoRA 설정
    print("\n📌 LoRA 어댑터 설정 중...")
    
    lora_config = LoraConfig(
        r=CONFIG["lora_rank"],
        lora_alpha=CONFIG["lora_rank"] * 2,
        target_modules=["to_q", "to_v", "to_k", "to_out.0"],
        lora_dropout=0.1,
    )
    
    # UNet에 LoRA 적용
    unet = pipe.unet
    unet = get_peft_model(unet, lora_config)
    unet.print_trainable_parameters()
    
    # 옵티마이저 설정
    optimizer = torch.optim.AdamW(
        unet.parameters(),
        lr=CONFIG["learning_rate"]
    )
    
    # 토크나이저
    tokenizer = pipe.tokenizer
    text_encoder = pipe.text_encoder
    vae = pipe.vae
    scheduler = DDPMScheduler.from_config(pipe.scheduler.config)
    
    # 학습 루프
    print(f"\n📌 학습 시작 ({CONFIG['train_steps']} 스텝)...")
    print("   예상 시간: 약 30~60분")
    
    unet.train()
    
    progress_bar = tqdm(range(CONFIG["train_steps"]), desc="Training")
    
    for step in progress_bar:
        # 랜덤 이미지 선택
        sample = training_data[step % len(training_data)]
        image = sample["image"]
        caption = sample["caption"]
        
        # 이미지를 텐서로 변환
        image_tensor = torch.tensor(
            list(image.getdata()), dtype=torch.float32
        ).reshape(1, CONFIG["resolution"], CONFIG["resolution"], 3)
        image_tensor = image_tensor.permute(0, 3, 1, 2) / 255.0  # [B, C, H, W]
        image_tensor = (image_tensor - 0.5) * 2  # [-1, 1] 정규화
        image_tensor = image_tensor.to(device)
        
        # VAE 인코딩
        with torch.no_grad():
            latents = vae.encode(image_tensor).latent_dist.sample()
            latents = latents * vae.config.scaling_factor
        
        # 노이즈 추가
        noise = torch.randn_like(latents)
        timesteps = torch.randint(0, scheduler.config.num_train_timesteps, (1,), device=device).long()
        noisy_latents = scheduler.add_noise(latents, noise, timesteps)
        
        # 텍스트 인코딩
        text_input = tokenizer(
            caption,
            padding="max_length",
            max_length=tokenizer.model_max_length,
            truncation=True,
            return_tensors="pt"
        )
        
        with torch.no_grad():
            text_embeddings = text_encoder(text_input.input_ids.to(device))[0]
        
        # UNet 예측
        noise_pred = unet(noisy_latents, timesteps, text_embeddings).sample
        
        # 손실 계산
        loss = F.mse_loss(noise_pred, noise)
        
        # 역전파
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        # 진행 상황 업데이트
        progress_bar.set_postfix({"loss": f"{loss.item():.4f}"})
        
        # 중간 저장 (100 스텝마다)
        if (step + 1) % 100 == 0:
            checkpoint_path = os.path.join(OUTPUT_DIR, f"checkpoint_{step+1}")
            unet.save_pretrained(checkpoint_path)
    
    # 최종 모델 저장
    print("\n📌 모델 저장 중...")
    final_path = os.path.join(OUTPUT_DIR, "final_lora")
    unet.save_pretrained(final_path)
    
    # 메타데이터 저장
    meta = {
        "base_model": MODEL_ID,
        "training_images": len(training_data),
        "train_steps": CONFIG["train_steps"],
        "lora_rank": CONFIG["lora_rank"],
        "learning_rate": CONFIG["learning_rate"]
    }
    with open(os.path.join(OUTPUT_DIR, "training_info.json"), "w") as f:
        json.dump(meta, f, indent=2)
    
    print("\n" + "=" * 60)
    print("✅ LoRA 학습 완료!")
    print("=" * 60)
    print(f"   📁 모델 저장 위치: {final_path}")
    print(f"   📊 학습 이미지: {len(training_data)}장")
    print(f"   🔢 총 스텝: {CONFIG['train_steps']}")
    
    return final_path


if __name__ == "__main__":
    train_lora()
