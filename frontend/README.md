# Frontend — Pose Exercise Counter

실시간 카운팅 대시보드와 세션 히스토리 차트를 제공하는 React SPA.

## 기술 스택

| 영역 | 선택 |
|---|---|
| 런타임 | React 18 + TypeScript 5 |
| 번들러 | Vite 5 (dev: HMR + 백엔드 프록시 / build: `dist/`) |
| 스타일 | Tailwind CSS 3 (panel/border/accent 커스텀 색상) |
| 상태 관리 | Context API (`AppContext`) |
| 라우팅 | react-router-dom v6 |
| 차트 | recharts |
| 서버 통신 | `fetch` + 수작업 타입 (`api/client.ts`) + WebSocket (`useLiveState`) |

## 디렉토리 구조

```
frontend/
├── index.html
├── package.json
├── vite.config.ts                    # /api, /stream, /ws → :8000 프록시
├── tailwind.config.js                # panel/border/accent 색상
├── tsconfig.json                     # @/* → src/* 경로 alias
└── src/
    ├── main.tsx, App.tsx             # AppProvider + BrowserRouter + Nav
    ├── index.css                     # Tailwind 지시자
    ├── api/
    │   ├── types.ts                  # backend/app/schemas.py와 1:1 수작업 동기화
    │   └── client.ts                 # fetch 래퍼 (타입 안전 메서드)
    ├── context/AppContext.tsx        # exercises/videos/status/live + 액션
    ├── hooks/
    │   ├── useLiveState.ts           # WS /ws 연결 (자동 재연결)
    │   └── useSessions.ts            # useSessions + useSessionDetail
    ├── components/
    │   ├── VideoStream.tsx           # <img src="/stream">
    │   ├── ControlBar.tsx            # 운동/소스 셀렉터 + 시작/정지/전환
    │   ├── StatsPanel.tsx            # count / state / angle / fps / 점수
    │   ├── CalibrationBar.tsx        # 캘리브레이션 진행도
    │   ├── ViolationList.tsx         # 실시간 폼 위반
    │   └── RepChart.tsx              # RepScoreChart / RepAngleChart / ViolationBar
    └── pages/
        ├── LivePage.tsx              # 실시간 대시보드
        └── SessionsPage.tsx          # 세션 목록 + 선택 세션 상세 차트
```

## 설치

```bash
cd frontend
npm install
```

## 실행

### 개발 모드 (HMR)

터미널 1 — backend (`--dev`로 CORS 활성):
```bash
python -m backend.app.server --dev --port 8000
```

터미널 2 — Vite:
```bash
cd frontend && npm run dev
```

브라우저 `http://localhost:5173` 접속. `vite.config.ts`가 `/api`, `/stream`, `/ws`를 `:8000`으로 프록시.

### 프로덕션 빌드

```bash
cd frontend && npm run build
```

`dist/` 생성 후 FastAPI가 StaticFiles로 서빙 (`backend/app/server.py` 참고):
```bash
python -m backend.app.server --port 8000   # 브라우저 http://localhost:8000
```

## 페이지

### `/` — Live
- **VideoStream**: `<img src="/stream">` (MJPEG)
- **ControlBar**:
  - 운동 셀렉터 (`exercises` from `/api/exercises`)
  - 소스 셀렉터: 웹캠(0) / `videos/` 폴더 파일 목록 (`/api/videos`, `↻`로 재스캔)
  - 시작 버튼은 상태에 따라 **"시작" / "<운동>로 전환" / "정지"** 로 레이블 전환
- **StatsPanel**: count / state / current angle / fps / last score (분야별 바)
- **CalibrationBar**: 캘리브레이션 진행률 (0 → 1)
- **ViolationList**: 실시간 폼 위반 (warn/error 색상)

### `/sessions` — Sessions
- `/api/sessions`에서 최근 50개 세션 리스트
- 행 클릭 시 `/api/sessions/{file}` 상세 호출
  - **RepScoreChart**: rep별 total/angle/tempo/rules 추이 (LineChart)
  - **RepAngleChart**: rep별 min/max 각도 (LineChart)
  - **ViolationBar**: 위반 id별 빈도 (BarChart)

## 상태 흐름

```
AppProvider
  ├── useEffect: GET /api/exercises + /api/videos + /api/control/status
  ├── useLiveState: new WebSocket("/ws") → 200ms LiveSnapshot
  └── actions: start / stop / switchExercise / refreshVideos / refreshStatus

Live 컴포넌트들 → useApp() → AppContext 값 구독
```

WebSocket 연결은 `useLiveState.ts`가 관리하며 네트워크 단절 시 지수 백오프로 자동 재연결.

## 백엔드와의 타입 동기화

`api/types.ts`는 `backend/app/schemas.py`의 Pydantic 모델과 **수작업**으로 1:1 동기화합니다. 스키마 변경 시 양쪽을 함께 수정해야 합니다. 자동 생성(예: openapi-typescript)은 의도적으로 도입하지 않음 — 스키마 표면이 작고(10개 남짓), 빌드 파이프라인을 단순하게 유지하기 위해.

**동기화 대상 모델** (backend ↔ frontend):

| `schemas.py` | `types.ts` |
|---|---|
| `LiveSnapshot` | `LiveSnapshot` |
| `ExerciseInfo` | `ExerciseInfo` |
| `VideoInfo` | `VideoInfo` |
| `ControlStatus`, `ControlStart/Switch/StopRequest/Response` | 동일명 |
| `RepRecordOut` | `RepRecord` |
| `SessionSummary`, `SessionListItem`, `SessionDetail` | 동일명 |

## 주요 관습

- **절대 임포트**: `import { api } from "@/api/client"` (tsconfig `paths`)
- **타입 import**: `import type` 사용 (verbatimModuleSyntax 호환)
- **액션은 Context**: 컴포넌트에서 직접 `fetch` 금지, `useApp()` 훅 경유
- **스타일**: Tailwind 유틸리티 클래스 + `bg-panel`, `border-border`, `bg-accent` 프리셋

## 제약

- 단일 사용자 가정: 동일 WebSocket 상태를 공유하므로 여러 탭/세션 동시 접속 시 동작 미보장.
- `/stream`은 MJPEG (단일 클라이언트 최적) — 멀티 뷰어가 필요하면 WebRTC 전환 검토.
