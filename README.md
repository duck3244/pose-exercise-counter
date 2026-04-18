# Pose Exercise Counter

YOLOv8-pose 기반 실시간 운동 카운팅·폼 피드백·세션 기록 풀스택 프로젝트.
**Python/FastAPI 백엔드** + **React/Vite/TypeScript 프론트엔드**.

![Live dashboard](demo.png)

## 기능

- 5종 운동 설정 내장: **squat, squat_loose, pushup, situp, lunge** (YAML로 추가 가능)
- 규칙 기반 폼 위반 감지 + 100점 만점 스코어링 (각도 40% / 템포 30% / 규칙 30%)
- 자동 캘리브레이션으로 사용자별 각도 범위 추정
- 다중 인물 환경에서 Lock-on으로 주 대상 추적
- 비동기 TTS 음성 피드백
- **실행 중 운동 전환** (모델·카메라 재사용, 카운트 0부터)
- **웹캠 또는 `videos/` 폴더 영상**으로 테스트 가능 (브라우저 셀렉터)
- 세션 JSON 자동 저장 + 웹 대시보드에서 rep별 점수·각도 차트 조회

## 구조

```
pose-exercise-counter/
├── backend/      # Python 파이프라인 + FastAPI 서버 → backend/README.md
├── frontend/     # React SPA 대시보드 → frontend/README.md
├── logs/         # 세션 JSON 저장
├── videos/       # 테스트용 영상 (/api/videos로 브라우저에 노출)
└── README.md
```

각 서브디렉토리에 상세 README가 있습니다:
- [`backend/README.md`](backend/README.md) — 파이프라인 아키텍처, API 상세, 운동 YAML 추가
- [`frontend/README.md`](frontend/README.md) — 페이지 구조, 상태 흐름, 타입 동기화

## 설치

```bash
pip install -r backend/requirements.txt
cd frontend && npm install
```

가중치 `backend/models/yolov8n-pose.pt`는 포함되어 있습니다.

## 실행 모드

### 1) CLI (OpenCV 창)

```bash
python -m backend.main --exercise squat --source 0
```

옵션: `--exercise`, `--source` (0=웹캠 또는 `videos/xxx.mp4`), `--no-display`, `--no-tts`, `--no-calibration`.

### 2) 개발 (Vite HMR)

```bash
# 터미널 1
python -m backend.app.server --dev --port 8000

# 터미널 2
cd frontend && npm run dev
```
→ `http://localhost:5173` (Vite가 `/api`, `/stream`, `/ws`를 `:8000`으로 프록시)

### 3) 프로덕션 (단일 서버)

```bash
cd frontend && npm run build
python -m backend.app.server --port 8000
```
→ `http://localhost:8000` (FastAPI가 `frontend/dist/`를 StaticFiles로 서빙)

`--autostart squat --source 0` 플래그로 서버 기동과 동시에 파이프라인 시작.

## 웹 UI 사용법

브라우저 접속 후 상단 `Live` 탭:
1. **운동 셀렉터**: squat / squat_loose / pushup / situp / lunge
2. **소스 셀렉터**: 웹캠(0) 또는 `videos/` 폴더 파일 (↻로 재스캔)
3. **시작** → 영상·키포인트·카운트 실시간 표시 → **정지** 시 세션 저장
4. 다른 운동 선택 시 버튼이 **"<운동>로 전환"** 으로 바뀜 (카운트 0부터)

`Sessions` 탭에서 저장된 세션을 클릭하면 rep별 점수/각도 추이, 위반 빈도 차트를 확인할 수 있습니다.

> **임계값 주의**: 기본 `squat`은 무릎이 **170° 이상** 펴질 때만 rep을 완료. 측면 카메라나 부분 신전 영상은 `squat_loose` (up=150°) 사용.

## REST / WebSocket API

| Method | Path | 설명 |
| :----- | :--- | :--- |
| GET | `/api/exercises` | 등록된 운동 목록 |
| GET | `/api/videos` | `videos/` 폴더 영상 목록 |
| GET | `/api/control/status` | `{running, exercise, source}` |
| POST | `/api/control/start` | `{exercise, source?, calibration_s?}` — source는 `0` 또는 `videos/` 내부 경로 |
| POST | `/api/control/stop` | 정지 + 세션 저장 |
| POST | `/api/control/switch` | 실행 중 운동 전환 |
| GET | `/api/sessions[/{file}]` | 세션 목록·상세 |
| GET | `/stream` | MJPEG 실시간 영상 |
| WS | `/ws` | `LiveSnapshot` 200ms 주기 |

OpenAPI 문서: `http://localhost:8000/docs`

## 테스트

```bash
python -m pytest backend/tests/ -q
```

## 기술 스택

**Backend**: Python 3.10+, FastAPI, Uvicorn, ultralytics (YOLOv8-pose), PyTorch, OpenCV, pyttsx3
**Frontend**: React 18, TypeScript 5, Vite 5, Tailwind CSS, recharts, react-router-dom
**설계**: 절대 임포트(`from backend.xxx`), `schemas.py` ↔ `api/types.ts` 수작업 동기화, 단일 사용자 가정

## 제약

- 단일 사용자 가정 — `PipelineManager` 전역 싱글톤
- 의료·진단 용도가 아닌 피트니스 보조 도구
- YOLOv8 가중치는 AGPL-3.0 (ultralytics 라이선스 준수)

## 아키텍처 메모

- **운동 전환**: `ExercisePipeline.swap_exercise()`가 `counter/rules/scoring/session`만 교체, `PoseDetector/VideoSource/KeypointSmoother`는 재사용 → ~50ms 내 완료
- **원자성**: `PipelineManager`(threading.Lock)가 start/stop/switch 직렬화. stop()은 실행 중 저장된 세션만 반환하여 이전 로그 혼입 방지
- **경로 보안**: `/api/control/start`는 `source`가 정수 또는 `videos/` 내부 경로만 허용 — 바깥 경로는 400, 없는 파일은 404
- **타입 동기화**: 스키마 변경 시 `backend/app/schemas.py`와 `frontend/src/api/types.ts`를 함께 수정
