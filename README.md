# anima API 가이드 (한국어)

Manus 무료 샌드박스에 로컬 이미지 모델 anima를 올리고, API 서버를 열어
Muse 같은 AI 비서가 직접 호출해 그림을 뽑을 수 있게 하는 방법입니다.

## 이게 뭔가요

- Manus 샌드박스(무료) 안에서 anima 모델을 실행합니다.
- 작은 HTTP API 서버를 띄우고 임시 주소로 외부에 엽니다.
- AI 비서가 그 주소로 프롬프트를 보내면, 서버가 그림을 뽑아 돌려줍니다.

돈이 들지 않습니다. 대신 느리고(512×512 한 장 약 6분 반),
그림체는 상용 서비스(PixAI, NovelAI 등)에 비하면 아쉽습니다.
서버가 잠들면 주소가 죽어서 매번 다시 깨워야 합니다.

## 구성

- 모델: anima-q4.gguf, qwen3-q4.gguf, vae.safetensors, taew.safetensors,
  snapref_v3.safetensors (모델 파일은 이 레포에 포함되지 않습니다.
  원본 배포처에서 받아 해시를 검증하세요.)
- 실행 파일: stable-diffusion.cpp 기반 sd-cli
  (`stable-diffusion.cpp version anima-snapref-1+, commit c449be7` 확인)
- API: 비동기 방식. `/generate`에서 request_id를 받고
  `/status/{request_id}`를 폴링한 뒤, 완료되면 image_url로 PNG를 받습니다.

## API 사용법

### 1. 생성 요청

```http
POST {BASE_URL}/generate
Authorization: Bearer {TOKEN}
Content-Type: application/json

{
  "prompt": "adult woman, anime style, cafe, sitting by window, soft daylight",
  "width": 512,
  "height": 512,
  "steps": 4,
  "seed": 42
}
```

응답으로 `request_id`를 받습니다.

### 2. 상태 조회

```http
GET {BASE_URL}/status/{request_id}
Authorization: Bearer {TOKEN}
```

`status`가 `running`이면 10~20초 후 다시 조회합니다.
`completed`가 되면 응답의 `image_url`을 사용합니다.

### 3. 이미지 다운로드

```http
GET {BASE_URL}{image_url}
Authorization: Bearer {TOKEN}
```

응답 본문은 PNG 이미지입니다.

## 어디에 올릴 수 있나요

### Manus 샌드박스 (무료, 이 가이드의 기본)

1. Manus 작업에서 에이전트에게 anima 실행 묶음과 모델 파일을
   샌드박스 안에 준비하게 합니다. 모델 크기와 SHA256을 검증하게 하세요.
2. `sd-cli --version`으로 실행 파일이 동작하는지 확인합니다.
3. 512×512, 4단계, 1장으로 먼저 시험 생성해 시간과 메모리를 잽니다.
   (확인된 값: 약 384초, 최대 메모리 약 872MiB)
4. API 서버를 띄우고 임시 https 주소를 열어 달라고 합니다.
   토큰 인증을 걸고, 주소와 토큰은 본인만 받으세요.
5. 주소가 죽으면(절전·초기화) 서버를 다시 깨워 새 주소를 받습니다.
   매번 임시로 여는 방식이라고 생각하면 됩니다.

### 다른 VM

같은 실행 묶음과 모델을 다른 Linux VM에도 올릴 수 있습니다.

- 무료 VM: 차례를 기다려야 하거나 자원이 작을 수 있습니다.
  먼저 512×512, 4단계, 1장 시험으로 속도를 재세요.
- 유료 GPU VM: 시간당 과금입니다. RTX 4090급이면 한 장이 몇 초면
  나오고 해상도·단계 제한을 풀 수 있습니다. 대신 켜둔 채 잊으면
  요금이 계속 나갑니다. 모델은 VM에서 직접 다운로드하게 하면
  업로드보다 빠릅니다. 네트워크 볼륨에 모델을 저장해 재사용할 수도
  있습니다(보관료 별도).
- 어느 VM이든 API 서버에 토큰 인증을 걸고, 주소는 필요한 사람에게만
  알려주세요.

## 제한과 주의사항

- 한 번에 한 장만 생성합니다.
- 현재 width와 height는 512만 허용됩니다. steps는 1~4만 허용됩니다.
- 생성 시간은 512×512, 4단계 기준 약 6분 25초입니다.
- Manus 샌드박스는 절전·초기화될 수 있습니다. 주소가 죽으면
  서버를 다시 깨워 새 주소를 받아야 합니다. 고정 IP나 영구 SSH는 없습니다.
- 토큰은 다른 사람에게 공개하지 마세요.
- 모델 파일은 재배포하지 마세요. 원본 라이선스를 확인하세요.

## 예제

- `examples/call_api.py` — API를 호출해 그림 한 장을 받는 예제

## 라이선스

이 가이드와 예제 코드는 MIT 라이선스입니다.
anima 및 stable-diffusion.cpp 원본의 라이선스는 각 원본을 따릅니다.

## 자세한 사용법

### 준비물

1. Manus 계정 (무료) 또는 Linux VM
2. anima 실행 묶음 (sd-cli와 공유 라이브러리)
3. 모델 파일 5개
   - anima-q4.gguf (1,384,407,168 bytes)
   - qwen3-q4.gguf (383,270,080 bytes)
   - vae.safetensors (253,806,246 bytes)
   - taew.safetensors (22,642,902 bytes)
   - snapref_v3.safetensors (763,737,160 bytes)
   모델은 원본 배포처에서 받고, 크기와 SHA256이 맞는지 검증하세요.
   이 레포에는 모델 파일을 포함하지 않습니다.

### Manus 에이전트에게 시킬 명령문 예시

```text
목적은 Muse가 API로 호출해서 이미지를 생성할 수 있게 하는 거야.

1. anima 실행 묶음과 모델 5개를 샌드박스에 준비하고,
   크기와 SHA256이 맞는지 검증해줘.
2. sd-cli --version으로 실행 파일이 동작하는지 확인해줘.
3. 512x512, 4단계, SFW 1장으로 시험 생성하고
   소요 시간과 최대 메모리를 보고해줘.
4. API 서버를 띄우고 외부 https 주소를 열어줘.
   토큰 인증을 걸고, 주소와 토큰은 나한테만 알려줘.
5. API 사용법(엔드포인트, 요청 JSON, 응답 형식)을 정리해줘.

주의: 모델 파일은 이미 검증됐으면 다시 받지 마.
```

### 서버 직접 실행하기

이 레포의 `server/server.py`는 표준 라이브러리만 쓰는 API 서버입니다.

```bash
export ANIMA_TOKEN="본인만 아는 토큰"
export ANIMA_SD_CLI="/path/to/run-sd-cli"
export ANIMA_MODEL_DIR="/path/to/models"
python3 server/server.py
```

서버가 뜨면 임시 주소(터널 등)를 열어 외부에서 접속하게 합니다.
주소가 죽으면 서버를 다시 깨워 새 주소를 받으세요.

### 클라이언트 예제 실행하기

```bash
export ANIMA_BASE_URL="https://임시-주소"
export ANIMA_TOKEN="서버 토큰"
python3 examples/call_api.py "adult woman, anime style, cafe, soft daylight"
```

완료되면 `output.png`가 저장됩니다. 한 장에 약 6분 반 걸립니다.

### 자주 막히는 곳

- 401 Unauthorized: 토큰이 틀렸거나 헤더가 빠진 경우입니다.
- 502 / 주소가 안 열림: 샌드박스가 잠든 경우입니다. 다시 깨우세요.
- 생성 요청이 오래 걸림: 비동기 방식이라 정상입니다.
  `/status/{request_id}`를 15초 간격으로 조회하세요.
- 그림체가 아쉬움: 512×512, 4단계 제한 때문입니다.
  유료 GPU VM에서는 해상도와 단계를 풀 수 있습니다.

### 실행 파일을 믿기 불안하면: 소스에서 직접 빌드하기

남이 만든 실행 묶음이 불안하면, 원본 소스를 받아 직접 빌드하면 됩니다.
저도 처음에는 소스를 받아 빌드해서 확인했습니다.

1. anima-cpu와 stable-diffusion.cpp 원본 소스를 받습니다.
2. 패치를 적용합니다. (anima-cpu 레포의 patches 폴더 참고)
3. CMake로 빌드합니다.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

4. 빌드된 `sd-cli`로 버전을 확인합니다.

```bash
./build/bin/sd-cli --version
# stable-diffusion.cpp version anima-snapref-1+, commit c449be7
```

5. 512×512, 4단계, 1장으로 시험 생성해 속도를 잽니다.
   CPU만 있는 환경에서는 한 장에 몇 분이 걸릴 수 있습니다.
   너무 느리면 Manus 샌드박스나 GPU VM 쪽이 낫습니다.

빌드할 때는 원본 라이선스를 확인하고, 모델 파일은 재배포하지 마세요.

### 원본 링크

미리 빌드된 실행 파일을 사용하는 것이 불안하다면,
stable-diffusion.cpp 원본 저장소에서 소스를 받아 직접 빌드하세요.
이 가이드에서 확인한 버전은 c449be7입니다.
모델 파일도 원본 배포처에서 직접 받으세요.

- anima-cpu: https://github.com/sepiablue-ai/anima-cpu
- stable-diffusion.cpp (anima-snapref 브랜치):
  https://github.com/sepiablue-ai/stable-diffusion.cpp/tree/anima-snapref
- stable-diffusion.cpp 원본 커밋 c449be7:
  https://github.com/leejet/stable-diffusion.cpp/commit/c449be7456c99cf9799ea38de7a3931758d34505
- SnapRef: https://github.com/ArcAnima/SnapRef

모델 원본 배포처 (Hugging Face):

- anima-q4.gguf: vanes430/Anima-Turbo-V1.1-GGUF
- qwen3-q4.gguf: mradermacher/Qwen3-0.6B-Base-GGUF
- vae.safetensors: Comfy-Org/Qwen-Image
- taew.safetensors: madebyollin/taehv (GitHub)
- snapref_v3.safetensors: 0ppxnhximxr/snapref-v3

주의: Anima 모델은 CircleStone Labs Non-Commercial License로
비상업적 사용만 허용됩니다. 생성 이미지 자체의 상업적 사용 가능 여부는
공식 모델 카드와 라이선스를 확인하세요.
