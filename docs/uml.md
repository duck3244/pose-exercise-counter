# UML Diagrams

Mermaid 기반 시스템 구조·동작·상태 다이어그램.
GitHub / VS Code / IntelliJ 등 대부분의 Markdown 뷰어에서 렌더링됩니다.

## 1. 컴포넌트 다이어그램

```mermaid
flowchart LR
    subgraph Browser["Browser (React SPA)"]
        UI[LivePage / SessionsPage]
        CTX[AppContext]
        WS_C[useLiveState]
        API_C[api/client.ts]
        IMG["&lt;img src=/stream&gt;"]
        UI --> CTX
        CTX --> API_C
        CTX --> WS_C
        UI --> IMG
    end

    subgraph Backend["FastAPI backend"]
        subgraph Routes["app/routes"]
            R_CTRL[control.py]
            R_STREAM[stream.py]
            R_EX[exercises.py]
            R_VID[videos.py]
            R_SES[sessions.py]
        end
        MGR[PipelineManager]
        PIPE[ExercisePipeline thread]
        subgraph Core["backend/core"]
            DET[PoseDetector]
            SMO[KeypointSmoother]
            LOCK[SubjectLockOn]
            COUNT[RepCounter + StateMachine]
            RULES[Rules]
            SCORE[Scorer]
            LOG[SessionLog]
            CAM[VideoSource]
        end
    end

    subgraph Storage["Filesystem"]
        YAML_EX[configs/exercises/*.yaml]
        YAML_APP[configs/app.yaml]
        MODEL[models/yolov8n-pose.pt]
        VIDEOS[videos/*.mp4]
        LOGS[logs/*.json]
    end

    API_C -->|HTTP /api/*| R_CTRL
    API_C -->|HTTP /api/*| R_EX
    API_C -->|HTTP /api/*| R_VID
    API_C -->|HTTP /api/*| R_SES
    WS_C  -->|WS /ws| R_STREAM
    IMG   -->|MJPEG /stream| R_STREAM

    R_CTRL --> MGR
    R_STREAM --> MGR
    MGR --> PIPE
    PIPE --> DET & SMO & LOCK & COUNT & RULES & SCORE & LOG & CAM

    PIPE --> YAML_EX
    PIPE --> YAML_APP
    DET --> MODEL
    CAM --> VIDEOS
    LOG --> LOGS
    R_VID --> VIDEOS
    R_SES --> LOGS
    R_EX --> YAML_EX
```

## 2. 도메인 클래스 다이어그램

```mermaid
classDiagram
    class PoseDetector {
        +weights: str
        +conf_threshold: float
        +iou_threshold: float
        +imgsz: int
        +infer(frame, use_tracker) list~PoseResult~
        +pick_primary(persons, shape)$ PoseResult
    }

    class PoseResult {
        +keypoints: np.ndarray
        +confidences: np.ndarray
        +bbox: np.ndarray
        +bbox_conf: float
        +track_id: int
    }

    class KeypointSmoother {
        +min_cutoff: float
        +beta: float
        +d_cutoff: float
        +conf_min: float
        +smooth(kps, confs) np.ndarray
    }

    class SubjectLockOn {
        +locked_id: int
        +select(persons, shape) PoseResult
    }

    class ExerciseConfig {
        +name: str
        +angle_key: str
        +up_threshold: float
        +down_threshold: float
        +hysteresis: float
        +min_rep_duration_s: float
    }

    class ExerciseStateMachine {
        +state: str
        +reps: int
        +update(angle) RepEvent
        +reset()
    }

    class RepCounter {
        +config: ExerciseConfig
        +history: list~RepEvent~
        +update(angles) RepEvent
        +count: int
        +state: str
    }

    class RepEvent {
        +rep_index: int
        +duration_s: float
        +min_angle: float
        +max_angle: float
        +reached_end: bool
    }

    class Rule
    class Violation {
        +rule_id: str
        +description: str
        +severity: str
    }

    class ScoringConfig {
        +angle_target_min: float
        +angle_target_max: float
        +tempo_target_s: float
        +tempo_tolerance_s: float
    }

    class RepScore {
        +total: float
        +angle: float
        +tempo: float
        +rules: float
    }

    class VideoSource {
        +source: int|str
        +frames() Iterator~ndarray~
        +release()
    }

    class Calibrator {
        +duration_s: float
        +done: bool
        +progress: float
        +result: dict
        +feed(kps, confs, knee_angle)
    }

    class SessionLog {
        +exercise: str
        +add_rep(event, score, violations)
        +close()
        +save(dir) Path
        +set_calibration(result)
    }

    class ExercisePipeline {
        +detector: PoseDetector
        +smoother: KeypointSmoother
        +lock_on: SubjectLockOn
        +counter: RepCounter
        +rules: list~Rule~
        +scoring: ScoringConfig
        +calibrator: Calibrator
        +session: SessionLog
        +state: PipelineState
        +start()
        +stop()
        +swap_exercise(name)
        +get_jpeg() bytes
        +snapshot_state() dict
    }

    class PipelineManager {
        -_pipeline: ExercisePipeline
        -_lock: Lock
        +start(exercise, source, calibration_s)
        +stop() Path
        +switch(exercise) int
        +status() dict
        +snapshot() dict
        +latest_jpeg() bytes
    }

    class PipelineState {
        +exercise: str
        +count: int
        +state: str
        +angle: float
        +fps: float
        +last_score: RepScore
        +violations: list
        +calibrating: bool
        +calibration_progress: float
    }

    PoseDetector --> PoseResult : returns
    SubjectLockOn --> PoseResult : selects
    RepCounter o-- ExerciseConfig
    RepCounter *-- ExerciseStateMachine
    RepCounter --> RepEvent : emits
    Rule ..> RepEvent : evaluates
    Rule --> Violation : produces
    ScoringConfig ..> RepEvent : used by score_rep
    ScoringConfig --> RepScore
    SessionLog ..> RepEvent
    SessionLog ..> RepScore
    SessionLog ..> Violation

    ExercisePipeline *-- PoseDetector
    ExercisePipeline *-- KeypointSmoother
    ExercisePipeline *-- SubjectLockOn
    ExercisePipeline *-- RepCounter
    ExercisePipeline *-- ScoringConfig
    ExercisePipeline *-- Calibrator
    ExercisePipeline *-- VideoSource
    ExercisePipeline *-- SessionLog
    ExercisePipeline *-- PipelineState

    PipelineManager o-- ExercisePipeline
```

## 3. 시퀀스: 사용자가 운동 시작 → rep 1회 → 정지

```mermaid
sequenceDiagram
    autonumber
    actor User as Browser User
    participant FE as React (ControlBar)
    participant API as FastAPI (/api/control)
    participant MGR as PipelineManager
    participant PIPE as ExercisePipeline (thread)
    participant DET as PoseDetector
    participant SM as StateMachine
    participant LOG as SessionLog
    participant FS as logs/*.json

    User->>FE: 운동/소스 선택 + 시작 클릭
    FE->>API: POST /api/control/start {exercise, source}
    API->>API: _resolve_source (경로 검증)
    API->>MGR: start(exercise, source, calibration_s)
    MGR->>MGR: acquire _lock
    MGR->>PIPE: new ExercisePipeline(...)
    PIPE->>PIPE: yaml 로드, core 컴포넌트 조립
    MGR->>PIPE: pipeline.start()
    PIPE->>PIPE: Thread(_run) 기동
    MGR-->>API: 성공
    API-->>FE: {running: true, exercise}

    loop 프레임 루프 (33ms)
        PIPE->>DET: infer(frame)
        DET-->>PIPE: persons
        PIPE->>PIPE: lock_on.select → smooth → compute_all
        PIPE->>SM: update(angle)
        alt rep 완료 조건
            SM-->>PIPE: RepEvent
            PIPE->>PIPE: evaluate_rules + score_rep
            PIPE->>LOG: add_rep(event, score, violations)
            PIPE->>PIPE: PipelineState 갱신 (lock)
        else 진행 중
            SM-->>PIPE: None (count 불변)
        end
        PIPE->>PIPE: overlay + JPEG 인코딩 → _latest_jpeg
    end

    par 동시 구독
        FE->>API: WS /ws
        loop 200ms
            API->>MGR: snapshot()
            MGR->>PIPE: snapshot_state()
            PIPE-->>MGR: LiveSnapshot dict
            MGR-->>API: dict
            API-->>FE: JSON
        end
    and
        FE->>API: GET /stream
        loop 33ms
            API->>MGR: latest_jpeg()
            MGR-->>API: JPEG bytes
            API-->>FE: multipart boundary + JPEG
        end
    end

    User->>FE: 정지 클릭
    FE->>API: POST /api/control/stop
    API->>MGR: stop()
    MGR->>MGR: 현재 logs/ 스냅샷 before
    MGR->>PIPE: pipeline.stop()
    PIPE->>PIPE: _stop.set, thread.join
    PIPE->>LOG: close()
    alt count > 0
        LOG->>FS: save(logs/session_*.json)
    end
    MGR->>MGR: after - before → 새 파일
    MGR-->>API: Path | None
    API-->>FE: {running: false, saved_log}
```

## 4. 시퀀스: 실행 중 운동 전환 (swap_exercise)

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant FE as ControlBar
    participant API as /api/control/switch
    participant MGR as PipelineManager
    participant PIPE as ExercisePipeline
    participant OLD_LOG as SessionLog (current)
    participant FS as logs/

    User->>FE: 다른 운동 선택 + "전환" 클릭
    FE->>API: POST /api/control/switch {exercise}
    API->>MGR: switch(exercise)
    MGR->>PIPE: swap_exercise(exercise)
    PIPE->>PIPE: acquire _lock
    alt counter.count > 0
        PIPE->>OLD_LOG: close()
        OLD_LOG->>FS: save (이전 세션 저장)
    end
    PIPE->>PIPE: ex_cfg 재로드<br/>RepCounter/Rules/Scoring/SessionLog 교체<br/>state.count=0
    Note right of PIPE: PoseDetector, VideoSource,<br/>KeypointSmoother는 재사용 (~50ms)
    PIPE->>PIPE: release _lock
    MGR-->>API: count (=0)
    API-->>FE: {exercise, count: 0}
    Note over FE: 프레임 루프는 끊기지 않음<br/>다음 프레임부터 새 운동 규칙 적용
```

## 5. 상태 다이어그램: ExerciseStateMachine

```mermaid
stateDiagram-v2
    [*] --> START

    START --> MIDDLE : angle < up_threshold − hysteresis
    note right of START
        _start_entered_at = now
        _passed_middle = false
    end note

    MIDDLE --> END : angle < down_threshold − hysteresis/2<br/>(_passed_middle ← true)
    MIDDLE --> START : angle > up_threshold + hysteresis/2<br/>(_passed_middle = false → abort)

    END --> MIDDLE : angle > down_threshold + hysteresis
    END --> START : angle > up_threshold + hysteresis/2<br/>(rep 완료 → count++)

    note right of END
        rep 완료 조건:
        duration_s ≥ min_rep_duration_s
        && _passed_middle
        → RepEvent 발행
    end note
```

## 6. 활동 다이어그램: 프레임 1개 처리

```mermaid
flowchart TD
    A[VideoSource.read] --> B{frame 유효?}
    B -->|no| Z[루프 종료]
    B -->|yes| C[Letterbox 적용]
    C --> D[PoseDetector.infer]
    D --> E{persons 있음?}
    E -->|no| N[FPS 갱신<br/>오버레이<br/>JPEG 인코딩]
    E -->|yes| F[LockOn.select]
    F --> G[Smoother.smooth]
    G --> H[compute_all]
    H --> I{calibrating?}
    I -->|yes| J[Calibrator.feed]
    J --> N
    I -->|no| K[RepCounter.update]
    K --> L{RepEvent 발행?}
    L -->|no| N
    L -->|yes| M[Rules.evaluate →<br/>Scorer.score_rep →<br/>SessionLog.add_rep]
    M --> N
    N --> O[PipelineState 갱신<br/>_latest_jpeg 갱신]
    O --> A
```

## 7. 배포 다이어그램

```mermaid
flowchart TB
    subgraph Client["Client (Browser)"]
        B[Chrome/Firefox]
    end

    subgraph Host["Host Machine (Linux)"]
        subgraph UV["Python process (uvicorn)"]
            ASGI[FastAPI app]
            THR[Pipeline Thread]
            TTS[TTS Thread]
        end
        CAM["/dev/video0"]
        FS_CFG["backend/configs/"]
        FS_MDL["backend/models/"]
        FS_VID["videos/"]
        FS_LOG["logs/"]
        FS_DIST["frontend/dist/"]
    end

    B -->|"HTTP :8000 — index.html, /api/*, /stream, /ws"| ASGI
    ASGI --> THR
    THR --> CAM
    THR --> FS_CFG
    THR --> FS_MDL
    THR --> FS_VID
    THR --> FS_LOG
    THR -.->|비동기 큐| TTS
    ASGI -.->|StaticFiles| FS_DIST
```

## 8. 패키지 의존 관계

```mermaid
flowchart LR
    app_server[app/server.py] --> app_routes[app/routes/*]
    app_routes --> app_lifecycle[app/lifecycle.py]
    app_routes --> app_schemas[app/schemas.py]
    app_lifecycle --> app_pipeline[app/pipeline.py]
    app_pipeline --> core_pose[core/pose]
    app_pipeline --> core_features[core/features]
    app_pipeline --> core_counter[core/counter]
    app_pipeline --> core_feedback[core/feedback]
    app_pipeline --> core_io[core/io]
    core_counter --> core_features
    core_feedback --> core_counter

    classDef ext fill:#eef,stroke:#88a
    classDef app fill:#efe,stroke:#8a8
    classDef core fill:#fee,stroke:#a88
    class app_server,app_routes,app_lifecycle,app_pipeline,app_schemas app
    class core_pose,core_features,core_counter,core_feedback,core_io core
```

**의존성 규칙**: `core/`는 `app/`에 의존하지 않음 (순수 도메인). `app/`은 `core/`를 조립하되 그 반대는 금지. 프론트엔드는 `app/` API 표면만 알고 있다.
