# 하늘덱 (Haneul Deck)

안 쓰는 **아이폰 XR**을 **Windows 11**용 애니메이션 스트림덱으로 바꾸는 프로그램입니다.

[하늘탭 (Haneul Tabs)](https://github.com/hairuhi/haneul-tabs)의 하늘/반투명 유리 디자인과 **네온 글로우** 테마를 버튼 하나로 전환해서 쓸 수 있습니다. 아이폰 XR은 OLED가 아닌 LCD 화면이라 하루 종일 켜 두고 써도 번인 걱정이 없습니다.

## 할 수 있는 일

- **두 가지 애니메이션 테마 (실시간 동기화):**
  - **하늘탭 디자인:** 지금 시각에 맞춰 **새벽 · 낮 · 노을 · 밤**으로 흐르는 하늘 위에 우윳빛 반투명 유리 버튼을 얹고, 누르거나 켜진 버튼만 밤하늘색(`#111A33`)으로 칠합니다. 구름이 천천히 흐르고 밤에는 별이 반짝입니다.
  - **네온 글로우 디자인:** 어두운 배경 위 네온 테두리가 숨 쉬며, 버튼을 누를 때 퍼지는 네온 파동(리플) 효과를 보여 줍니다.
- **3D 탄성 & 탭틱 진동:** 손가락이 닿는 즉시 스프링처럼 쫀득하게 눌리며 아이폰 XR 탭틱 엔진 진동으로 반응합니다.
- **Windows 11 제어:**
  - **미디어 & 시스템:** 이전/다음 곡, 재생·일시정지, 음소거, 실시간 양방향 볼륨 슬라이더, 영역/전체 캡처, 화면 잠금, 바탕화면, 모니터 끄기
  - **윈도우 11 업무:** 가상 데스크톱 전환/추가, 작업 보기, 창 왼쪽·오른쪽 스냅, 스냅 레이아웃, 복사/붙여넣기/클립보드 내역, 작업 관리자, 터미널
  - **앱 & AI 런처:** Claude, ChatGPT, Gemini, YouTube, Naver, GitHub, 메모장, 계산기, 그림판, Excel, 다운로드/문서 폴더, 디스코드, 스포티파이, VS Code
  - **방송 & 디스코드:** 디스코드 마이크/헤드셋 토글, OBS 방송·녹화·장면 전환, 게임 바/녹화
- **큰 화면에서 편집, 작은 화면에서 터치:** PC 프로그램에서 버튼 이름·아이콘·색상·동작을 저장하면 연결된 아이폰 XR 화면이 즉시 바뀝니다.
- **실시간 PC 상태:** CPU · RAM 사용량 게이지와 시계가 상단 바에 표시됩니다.

---

## 설치 방법

### 1. 파일 받기

[최신 릴리스](../../releases/latest)에서 아래 두 파일을 받습니다.

- **`HaneulDeck.exe`** — Windows 11용 서버 및 버튼 편집기
- **`HaneulDeck.ipa`** — 아이폰 XR용 순수 SwiftUI 앱

### 2. Windows 11 실행 (`HaneulDeck.exe`)

1. 받은 `HaneulDeck.exe`를 실행합니다. *(코드 서명이 없는 개인 빌드라 처음 실행할 때 Windows SmartScreen 경고가 나오면 **추가 정보 → 실행**을 누르세요.)*
2. Windows 방화벽 허용 창이 뜨면 **개인 네트워크**를 허용합니다. *(나중에 안 될 때는 **📱 아이폰 연결 QR → 방화벽 포트(8765/8766) 자동 허용**을 누르면 됩니다.)*
3. 오른쪽 위 **📱 아이폰 연결 QR**을 눌러 연결용 QR 코드를 띄워 둡니다.

> 소스로 직접 실행하려면 `windows/run_windows.bat`을 더블 클릭하면 됩니다.

### 3. 아이폰 XR에 `HaneulDeck.ipa` 설치 (맥북 불필요)

Windows 11에서 아래 두 도구 중 편한 쪽으로 설치합니다.

#### 방법 A. Sideloadly (가장 빠른 2분 USB 설치)

1. Windows에 **Sideloadly**를 설치하고 실행합니다. *(Apple 계정이 필요하며, 무료 계정으로도 설치됩니다.)*
2. 아이폰 XR을 USB 케이블로 PC에 연결하고 **이 컴퓨터 신뢰**를 누릅니다.
3. Sideloadly에 `HaneulDeck.ipa`를 끌어다 놓고, Apple ID를 입력한 뒤 **Start**를 누릅니다.
4. 아이폰 홈 화면에 **하늘덱** 아이콘이 생기면 아이폰에서 아래 두 가지를 한 번만 켭니다.
   - `설정 > 일반 > VPN 및 기기 관리 > 개발자 앱 > 신뢰`
   - `설정 > 개인정보 보호 및 보안 > 개발자 모드 > 켬` *(재시동 후 다시 확인)*

> 무료 Apple 계정은 **7일**마다 Sideloadly로 다시 서명해야 합니다.

#### 방법 B. SideStore (설치 후 PC 없이 Wi-Fi로 갱신)

1. Windows에서 [SideStore 공식 안내](https://docs.sidestore.io/docs/installation/install)에 따라 아이폰 XR에 **SideStore**를 한 번 설치합니다.
2. 아이폰에서 `HaneulDeck.ipa`를 내려받아 SideStore의 **My Apps → `+`** 로 설치합니다.
3. 이후에는 7일이 되기 전에 아이폰 SideStore에서 **Refresh All**만 누르면 됩니다.

---

## 연결 및 사용 팁

1. 아이폰 XR과 Windows 11 PC가 **같은 Wi-Fi**에 연결되어 있는지 확인합니다.
2. 아이폰에서 **하늘덱**을 열고 왼쪽 위 **데모 모드 · PC 연결** 알약을 누른 뒤 PC 화면의 QR 코드를 스캔합니다. *(또는 **자동 PC 찾기** 버튼을 누르거나 IP 주소를 직접 입력해도 됩니다.)*
3. 상단 오른쪽 **하늘 / 네온** 버튼으로 언제든 테마를 바꿀 수 있으며, PC 화면과 아이폰에 동시에 반영됩니다.
4. **아이폰 XR 거치 팁:**
   - `설정 > 디스플레이 및 밝기 > 자동 잠금 > 안 함`
   - `설정 > 손쉬운 사용 > 사용 시간 제한`을 켜고 측면 버튼을 3번 눌러 고정하면 터치할 때 실수로 앱이 내려가지 않습니다.

---

## 프로젝트 구조

- `ios/` — 순수 SwiftUI 아이폰 XR 앱 (`XcodeGen` `project.yml`, iOS 16.0+, Swift 5.9, 외부 의존성 없음)
- `windows/` — Windows 11 호스트 서버(`aiohttp` WebSocket + UDP 자동 탐색), 제어 엔진(`SendInput`, `pycaw`, `psutil`), 듀얼 테마 GUI(`customtkinter`, `pystray`)
- `scripts/generate_assets.py` — iOS/Windows 앱 아이콘 생성기
- `.github/workflows/build.yml` — `macos-latest`(`HaneulDeck.ipa`) + `windows-latest`(`HaneulDeck.exe`) 클라우드 빌드 및 Release 자동 배포
