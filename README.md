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
