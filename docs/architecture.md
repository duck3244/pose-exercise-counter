# Architecture

Pose Exercise Counter의 시스템 구조, 런타임 데이터 흐름, 동시성·설정·배포 모델을 정리한다.

## 1. 시스템 개요

사용자의 운동 자세 영상(웹캠 또는 파일)에서 **YOLOv8-pose**로 17개 COCO 키포인트를 추출하고, 관절 각도 기반 상태머신으로 rep을 계수하며, 규칙 기반 폼 위반 감지와 스코어링을 거쳐 **세션 JSON**으로 저장한다. 프론트엔드(React)는 FastAPI를 경유해 **실시간 프레임(MJPEG)**과 **상태 스냅샷(WebSocket)**을 받아 대시보드로 시각화한다.

## 2. 레이어 구성

```
┌─────────────────────────────────────────────────────────────────┐
│ Presentation (frontend/)                                        │
│ React SPA — LivePage, SessionsPage                              │
│ ├── VideoStream   → <img src="/stream"> (MJPEG)                 │
│ ├── ControlBar    → POST /api/control/{start,stop,switch}       │
│ ├── StatsPanel    → WS /ws (200ms LiveSnapshot)                 │
│ └── RepChart      → GET /api/sessions[/{file}]                  │
└─────────────────────────────┬───────────────────────────────────┘
                              │ HTTP / WS
┌─────────────────────────────┴───────────────────────────────────┐
│ Interface (backend/app/)                                        │
│ FastAPI 서버 — schemas ↔ routes ↔ PipelineManager               │
│ ├── routes/stream.py      → /stream, /ws                        │
│ ├── routes/control.py     → start/stop/switch/status (+ 경로 검증)│
│ ├── routes/exercises.py   → /api/exercises                      │
│ ├── routes/videos.py      → /api/videos                         │
│ ├── routes/sessions.py    → /api/sessions[/{file}]              │
│ ├── schemas.py            → Pydantic 요청/응답 모델             │
│ └── lifecycle.py          → PipelineManager 싱글톤 + Lock       │
└─────────────────────────────┬───────────────────────────────────┘
                              │ Python API
┌─────────────────────────────┴───────────────────────────────────┐
│ Application (backend/app/pipeline.py)                           │
│ ExercisePipeline — 스레드 기반 프레임 루프                      │
│ ├── 조립: PoseDetector + Smoother + LockOn + RepCounter + Rules │
│ ├── 동작: VideoSource.frames() → … → SessionLog                 │
│ └── 제어: start / stop / swap_exercise / get_jpeg / snapshot    │
└─────────────────────────────┬───────────────────────────────────┘
                              │ 사용
┌─────────────────────────────┴───────────────────────────────────┐
│ Domain (backend/core/)                                          │
│ 순수 로직 (FastAPI/OpenCV 창/IO 프레임워크 비의존)              │
│ ├── pose/       → PoseDetector, KeypointSmoother, SubjectLockOn │
│ ├── features/   → compute_all (knee/elbow/hip/torso_tilt)       │
│ ├── counter/    → StateMachine, RepCounter, Rules, Scorer       │
│ ├── feedback/   → overlay (OpenCV 렌더), tts (pyttsx3)          │
│ └── io/         → VideoSource, Letterbox, Calibrator, SessionLog│
└─────────────────────────────────────────────────────────────────┘
```

**경계 규칙**:
- `core/`는 FastAPI나 경로 구성에 무지하다 — 파라미터로 필요한 값을 받는다.
- `app/pipeline.py`가 조립(assembly)을 담당하며 YAML을 읽어 `core` 컴포넌트를 구성한다.
- `app/routes/`는 얇은 어댑터 — Pydantic ↔ `PipelineManager` 호출만 한다.
- 프론트엔드는 REST/WS만 통해 통신하며 내부 타입은 `schemas.py`와 **수작업 1:1** 동기화.

## 3. 런타임 데이터 흐름 (프레임 1개 기준)

```
 VideoSource.read() ─► Letterbox ─► PoseDetector.infer
                                         │
                                         ▼
                                    persons: list[PoseResult]
                                         │
                                         ▼
                         SubjectLockOn.select  (또는 pick_primary)
                                         │
                                         ▼ primary (keypoints, confidences)
                                  KeypointSmoother.smooth
                                         │
                                         ▼
                                    compute_all  ─► angles dict
                                         │
                         ┌───── calibrating? ─────┐
                         ▼                        ▼
                   Calibrator.feed          RepCounter.update(angles)
                                                  │ RepEvent?
                                                  ▼
                                            Rules.evaluate
                                                  │ violations
                                                  ▼
                                            Scorer.score_rep
                                                  │ RepScore
                                                  ▼
                                          SessionLog.add_rep
                                                  │
                                                  ▼
                                    PipelineState 갱신 (lock)
                                                  │
                         ┌────────── Overlay ──────────┐
                         ▼                              ▼
               draw_panel/skeleton                 JPEG 인코딩
                                                       │
                                               _latest_jpeg (lock)
```

**핵심 포인트**:
- 캘리브레이션 단계에서는 `Calibrator`만 프레임을 소비하고 `RepCounter`는 동작하지 않는다.
- `RepCounter.update`는 `angle_key`(운동별 관심 관절)만 조회해 `StateMachine`에 위임.
- `RepEvent`는 **rep 완료 순간**에만 발행되며, 그때에만 규칙·스코어·세션 저장이 실행된다.
- 최종 프레임은 오버레이 후 JPEG 인코딩되어 `_latest_jpeg`에 저장 → `/stream`에서 소비.
- `PipelineState`는 `/ws`의 200ms 스냅샷으로 직렬화된다.

## 4. 상태 흐름 (ExerciseStateMachine)

```
           angle < up − hys
  START ────────────────────► MIDDLE
     ▲                         │
     │ (rep 완료 / 중단)        │ angle < down − hys/2
     │                         ▼
     │                        END
     │        angle > up + hys/2
     └─────────── rep_complete ◄─┤  (duration ≥ min_rep_duration_s 이면 count++)
                                  │
                                  │  angle > down + hys
                                  └─ END → MIDDLE
```

- **이력현상(hysteresis)**: 경계 근처에서 떨림으로 인한 오카운트 방지.
- **min_rep_duration_s**: 너무 빠른 동작(=오검출)은 rep으로 인정하지 않음.
- **_passed_middle** 플래그로 "UP에서 다시 UP" 사이클(END 미도달)을 무효화.

## 5. 동시성 모델

| 스레드/작업 | 역할 |
|---|---|
| 메인 (uvicorn) | ASGI 이벤트 루프, 라우트 핸들러 |
| `ExercisePipeline._run` | 비동기 블로킹 프레임 루프 (daemon thread) |
| `tts` 내부 스레드 | pyttsx3 음성 출력 (non-blocking 큐) |
| WS `/ws` 태스크 | 200ms 주기로 `manager.snapshot()` 호출 |
| `/stream` 제너레이터 | `manager.latest_jpeg()` polling (33ms) |

**동기화 포인트**:

- `PipelineManager._lock` (`threading.Lock`): `start` / `stop` / `switch` 호출을 직렬화해 **파이프라인이 복수 생성/삭제되는 레이스를 차단**. 
- `ExercisePipeline._lock`: `PipelineState`와 `_latest_jpeg`의 동시 read/write를 보호. 프레임 루프가 쓰기를 수행하고 라우트 핸들러가 읽기를 수행.
- `PipelineManager.stop()`의 **before/after 파일 스냅샷 기법**: 세션 로그가 실행 중 새로 생긴 것만 반환해 **이전 세션 파일명 혼입 방지**.

```python
before = {f.name for f in log_dir.glob("session_*.json")}
p.stop()
new_files = [f for f in log_dir.glob("session_*.json") if f.name not in before]
return max(new_files, key=lambda f: f.stat().st_mtime) if new_files else None
```

## 6. 설정 (configs/)

| 파일 | 내용 | 로드 시점 |
|---|---|---|
| `backend/configs/app.yaml` | 모델 가중치 경로, conf/iou 임계값, 입력 해상도, OneEuro 계수, 캘리브레이션 | `ExercisePipeline.__init__` |
| `backend/configs/exercises/<name>.yaml` | 관심 관절, up/down 임계값, 이력현상, 스코어링 타겟, 폼 규칙 | `__init__` + `swap_exercise` |

YAML만 추가하면 자동 인식: `/api/exercises`, CLI `--exercise <name>`, 프론트 셀렉터 모두 갱신.

## 7. 세션 로그

`logs/session_<exercise>_<YYYYMMDD>_<HHMMSS>.json`

- `started_at` / `ended_at`: epoch 초
- `calibration`: 캘리브레이션 결과 (없으면 null)
- `summary`: `total_reps`, `avg_score`, `avg_duration_s`, `violation_counts`
- `reps[]`: `RepEvent`(min/max angle, duration) + `RepScore`(총점/분야별) + `violations`

`SessionLog.add_rep`는 각 rep마다 append만 수행 — O(1). `close()`가 summary를 집계.

## 8. 보안 / 입력 검증

- `/api/control/start`의 `source`는 `int` 또는 `"0"` 같은 정수 문자열 또는 `PROJECT_ROOT/videos/` **내부 파일**만 허용 (`control.py:_resolve_source`). 트래버설(`../`) / 절대 경로는 400, 존재하지 않는 파일은 404.
- YAML 로드는 `yaml.safe_load` — 임의 객체 역직렬화 금지.
- WS `/ws`는 인증 미탑재 — 단일 사용자·로컬 호스트 전제. 외부 노출 시 별도 프록시 인증 필요.

## 9. 배포 모드

| 모드 | 구성 | 진입점 |
|---|---|---|
| CLI | 로컬 OpenCV 창 | `python -m backend.main` |
| Dev | FastAPI(8000) + Vite HMR(5173) | `--dev` 플래그로 CORS 허용 |
| Prod | FastAPI 단일(8000) | `frontend/dist/`를 StaticFiles로 서빙 |

`--autostart <exercise> --source <path|idx>`로 서버 부팅과 동시에 파이프라인 구동 가능.

## 10. 확장 포인트

| 요구 | 확장 위치 |
|---|---|
| 새 운동 | `backend/configs/exercises/<name>.yaml` 추가 |
| 새 관절 각도 | `core/features/angles.py`에 함수 + `compute_all`에 등록 |
| 새 폼 규칙 | `core/counter/rules.py` — `check` 필드 dispatch 확장 |
| 새 스코어 항목 | `core/counter/scorer.py`의 `ScoringConfig` + `score_rep` 가중치 |
| 새 소스 타입(RTSP 등) | `core/io/camera.py`는 이미 cv2.VideoCapture이므로 URL도 가능, `_resolve_source`만 확장 |
| 멀티 사용자 | `PipelineManager`를 세션 키 기반 dict로 변경, WS에 세션 ID 추가 |

## 11. 알려진 한계

- **단일 사용자 가정** — 멀티 세션은 설계 변경 필요.
- **MJPEG는 단일 뷰어 최적** — 2개 이상의 탭에서 `/stream`을 동시에 당기면 제너레이터가 분기되어 프레임 드롭 가능. 필요 시 WebRTC 전환.
- **CPU 추론 시 FPS 저하** — `app.yaml`의 `device: auto`는 CUDA 가능 시 GPU 선택. CPU만 있는 환경에서는 `imgsz`를 낮춰야 실시간성 확보.
- **수작업 타입 동기화** — `schemas.py` 변경 시 `frontend/src/api/types.ts`도 같이 수정해야 함.
