# Backend — Pose Exercise Counter

YOLOv8-pose 기반 실시간 운동 카운팅·폼 피드백·세션 기록 파이프라인과 FastAPI 서버.

## 디렉토리 구조

```
backend/
├── main.py                         # CLI 엔트리 (OpenCV 창)
├── requirements.txt
├── app/                            # FastAPI 레이어
│   ├── server.py                   # create_app() + main() (uvicorn 기동)
│   ├── pipeline.py                 # ExercisePipeline (백그라운드 스레드, swap_exercise)
│   ├── lifecycle.py                # PipelineManager 싱글톤 (start/stop/switch 원자성)
│   ├── schemas.py                  # Pydantic I/O 모델
│   └── routes/
│       ├── stream.py               # GET /stream (MJPEG), WS /ws (200ms 주기)
│       ├── control.py              # POST /api/control/{start,stop,switch}, GET status
│       ├── exercises.py            # GET /api/exercises
│       ├── videos.py               # GET /api/videos (videos/ 스캔)
│       └── sessions.py             # GET /api/sessions[/{name}]
├── core/                           # 순수 도메인 로직 (프레임워크 비의존)
│   ├── pose/
│   │   ├── detector.py             # PoseDetector (ultralytics YOLOv8-pose 래퍼)
│   │   ├── smoother.py             # OneEuro 키포인트 필터
│   │   └── lock_on.py              # 다중 인물 환경에서 주 대상 Lock-on
│   ├── features/angles.py          # knee / elbow / hip / torso_tilt 관절 각도
│   ├── counter/
│   │   ├── state_machine.py        # ExerciseStateMachine (이력현상 UP/DOWN)
│   │   ├── rep_counter.py          # RepCounter (RepEvent 발행)
│   │   ├── rules.py                # 규칙 기반 폼 위반 감지
│   │   └── scorer.py               # 각도 40% / 템포 30% / 규칙 30% 스코어링
│   ├── feedback/
│   │   ├── overlay.py              # OpenCV 오버레이 렌더링
│   │   └── tts.py                  # pyttsx3 비동기 음성 안내
│   └── io/
│       ├── camera.py               # VideoSource (cv2.VideoCapture 래퍼)
│       ├── preprocess.py           # 프레임 전처리
│       ├── calibration.py          # 캘리브레이션 버퍼 & 사용자 각도 범위 추정
│       └── session_log.py          # SessionLog (logs/*.json 저장)
├── configs/
│   ├── app.yaml                    # 모델·카메라·런타임 기본값
│   └── exercises/
│       ├── squat.yaml              # up=165, down=90 (정면·전체 신전)
│       ├── squat_loose.yaml        # up=150, down=120 (측면/부분 신전)
│       ├── pushup.yaml             # elbow angle
│       ├── situp.yaml              # hip angle
│       └── lunge.yaml              # knee angle
├── models/yolov8n-pose.pt          # YOLOv8n pose 가중치 (AGPL-3.0)
└── tests/                          # pytest
```

## 설치

```bash
pip install -r backend/requirements.txt
```

주요 런타임 의존성: ultralytics ≥8.1, torch ≥2.0, opencv-python ≥4.8, fastapi ≥0.104, uvicorn[standard], pyyaml, pyttsx3, pydantic.

## 실행

### CLI 모드 (OpenCV 창)

```bash
python -m backend.main --exercise squat --source 0
```

| 옵션 | 설명 |
|---|---|
| `--exercise {squat, squat_loose, pushup, situp, lunge}` | 운동 종목 |
| `--source 0` / `--source videos/demo.mp4` | 웹캠 인덱스 또는 영상 경로 |
| `--no-display` | OpenCV 창 비활성 (헤드리스) |
| `--no-tts` | TTS 비활성 |
| `--no-calibration` | 캘리브레이션 스킵 |
| `--session-dir logs/` | 세션 저장 위치 |

종료: `q` / `ESC`.

### FastAPI 서버

```bash
# 개발 (Vite 5173 프록시 허용)
python -m backend.app.server --dev --port 8000

# 프로덕션 (frontend/dist를 StaticFiles로 서빙)
python -m backend.app.server --port 8000

# 자동 시작 옵션
python -m backend.app.server --autostart squat --source 0
```

환경 변수 `PEC_DEV_CORS=1` 설정 시 CORS 허용 (`--dev` 플래그와 동일).

## REST / WebSocket API

| Method | Path | 요청 / 응답 |
|---|---|---|
| `GET` | `/api/exercises` | `ExerciseInfo[]` |
| `GET` | `/api/videos` | `VideoInfo[]` (`videos/` 폴더 스캔) |
| `GET` | `/api/control/status` | `{running, exercise, source}` |
| `POST` | `/api/control/start` | `{exercise, source?, calibration_s?}` → `{running, exercise}` |
| `POST` | `/api/control/stop` | `{running:false, saved_log?}` (새로 저장된 세션 파일명) |
| `POST` | `/api/control/switch` | `{exercise}` → `{exercise, count:0}` |
| `GET` | `/api/sessions` | 최근 50개 `SessionListItem[]` |
| `GET` | `/api/sessions/{file}` | `SessionDetail` (`reps[]` 포함) |
| `GET` | `/stream` | MJPEG (`multipart/x-mixed-replace`) |
| `WS` | `/ws` | `LiveSnapshot` 200ms 주기 |

OpenAPI: `http://localhost:8000/docs`

### `source` 보안
`/api/control/start`의 `source`는 정수 문자열(`"0"`) 또는 `videos/` 폴더 **내부** 경로만 허용. 바깥 경로는 400, 없는 파일은 404. (`control.py:_resolve_source`)

## 파이프라인 동작

```
VideoSource → Preprocess → PoseDetector(YOLOv8-pose)
                               ↓
        KeypointSmoother ← LockOn (primary track)
                               ↓
                     compute_all() (관절 각도)
                               ↓
                 RepCounter ── StateMachine (이력현상 UP/DOWN)
                               ↓
                     RepEvent → Rules + Scorer
                               ↓
                        SessionLog (logs/*.json)
                               ↓
                  Overlay (MJPEG) + TTS + WS snapshot
```

- `ExercisePipeline.swap_exercise()`: `counter/rules/scoring/session`만 교체, 모델·카메라·스무더 재사용 → **~50ms** 내 전환 (카운트 0부터)
- `PipelineManager`(싱글톤): `threading.Lock`으로 start/stop/switch 원자성 보장. stop()은 실행 중 생성된 세션 로그만 반환 (이전 세션 섞임 방지)
- `LiveSnapshot`(200ms): `{exercise, count, state, angle, fps, last_score, violations, calibrating, calibration_progress}`

## 운동 추가

`backend/configs/exercises/<name>.yaml` 한 파일로 자동 인식 (`/api/exercises`, CLI 양쪽).

```yaml
name: pushup
angle_key: elbow            # knee | elbow | hip | torso_tilt
up_threshold: 160.0         # UP (펴진) 기준
down_threshold: 90.0        # DOWN (구부린) 기준
hysteresis: 10.0
min_rep_duration_s: 0.5

scoring:
  angle_target_min: 80.0
  angle_target_max: 170.0
  tempo_target_s: 2.0
  tempo_tolerance_s: 0.8

form_rules:
  - id: shallow_rep
    description: "더 깊게 내려가세요"
    check: min_angle
    operator: ">"
    value: 100.0
    severity: warn
```

**임계값 선정 가이드**: 측면 카메라로 부분 신전만 되는 경우 `up_threshold + hysteresis/2`를 **최대 관측 각도보다 작게** 잡을 것. 관측치가 160°인데 165°를 요구하면 rep이 완료되지 않음.

## 세션 로그 포맷

`logs/session_<exercise>_<YYYYMMDD>_<HHMMSS>.json`

```json
{
  "exercise": "squat_loose",
  "started_at": 1776408495.2,
  "ended_at": 1776408521.8,
  "calibration": {"up_mean": 162.1, "down_mean": 85.4, "samples": 90},
  "summary": {"total_reps": 5, "avg_score": 88.4, "avg_duration_s": 2.1},
  "reps": [
    {"rep_index": 1, "duration_s": 2.58, "min_angle": 41.4, "max_angle": 161.9,
     "score_total": 95.2, "score_angle": 100, "score_tempo": 92, "score_rules": 90,
     "violations": [], "timestamp": 1776408498.3}
  ]
}
```

## 테스트

```bash
python -m pytest backend/tests/ -q
```

`tests/verify_pipeline.py` / `verify_overlay.py`는 pytest가 아닌 수동 실행용 E2E 스크립트.

## 기술적 제약

- 단일 사용자 가정 — `PipelineManager`는 전역 인스턴스 1개. 멀티 세션은 리팩토링 필요.
- YOLOv8 가중치는 AGPL-3.0 (ultralytics 라이선스 준수).
- 의료·진단 목적이 아닌 피트니스 보조 도구.
