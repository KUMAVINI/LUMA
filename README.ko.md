# LUMA

[English](README.md) · [라이선스](LICENSE)

Windows x64에서 로컬 음원을 재생하는 음악 플레이어입니다. 앨범을 탐색하고 대기열을 편집하면서 32밴드 파라메트릭 EQ를 조절할 수 있습니다. C++17 엔진이 WASAPI 출력과 DSP 처리를 담당하고, 데스크톱 화면은 Python, Tk, Pillow로 구성했습니다.

![예시 음악을 표시한 홈 위젯 화면](docs/home.png)

## 처음 사용하기

1. 아래 방법으로 빌드한 `LUMA.exe`를 실행하거나 소스에서 직접 실행합니다. **설정**에서 한국어와 영어를 바꿀 수 있으며 선택한 언어는 저장됩니다. 창이 넓으면 상단에서도 바꿀 수 있습니다. 원격 화면은 별도로 언어를 선택하기 전까지 PC의 언어를 따릅니다.
2. **음악 추가**에서 파일이나 폴더를 선택합니다. 새 음원을 자동으로 등록하려면 **폴더 자동 수집**을 선택합니다.
3. **홈 → 위젯 편집**에서 내 라이브러리, 최근 활동, 바로가기, 자주 듣는 곡의 순서와 표시 여부를 바꿉니다.
4. 곡을 우클릭하면 다음 곡으로 지정하거나 대기열 끝에 추가할 수 있습니다. **대기열**에서 순서를 바꿀 수 있고, **전체 재생**을 누르면 선택한 목록으로 대기열을 교체합니다.

재생 바의 **신호 경로**를 누르면 현재 화면에서 음원, 처리 형식, DSP, 앱 볼륨, WASAPI 스트림과 출력 장치를 확인할 수 있습니다. 좁은 창에서는 색상 점으로 표시됩니다. 초록은 DSP 켜짐, 파랑은 DSP 우회, 보라는 Direct, 회색은 대기 또는 연결 끊김입니다. 이 색상으로 비트 퍼펙트 여부를 확인할 수는 없습니다.

하단 재생 바는 왼쪽에 재생 버튼, 가운데에 곡 정보와 진행 막대, 오른쪽에 DSP·출력·볼륨을 배치했습니다. 하단 또는 왼쪽 출력 이름을 누르면 현재 장치가 표시된 목록이 열립니다. 클릭하거나 방향키와 Enter로 전환합니다. 추가 옵션은 목록 아래의 **출력 상세 설정**을 선택하세요. 빠른 전환 전에는 Direct를 해제하세요.

## 사운드 스튜디오

![EQ 설정 예시와 주파수 응답 그래프](docs/eq.png)

- **사운드 → 파라메트릭 EQ**에서 점을 끌어 주파수와 게인을 바꾸고, 그래프 위에서 휠로 Q를 조절합니다. 각 항목을 누르면 수치를 입력할 수 있습니다. 그래프에는 선택한 채널의 EQ와 프리앰프 응답만 표시됩니다. A/B로 현재 세션에서 두 EQ와 프리앰프 설정을 비교할 수 있습니다.
- **컨볼루션**에서 WAV 임펄스 응답이나 지원되는 CFG·ZIP 패키지를 불러옵니다. 채널과 샘플레이트에 맞는 필터를 선택하며 원래 이득이 유지되므로 낮은 볼륨에서 시작하세요.
- **채널 설정**에서 채널 매핑, 게인, 지연, 위상 반전, 스테레오 크로스피드를 조절합니다. **신호 경로**에서 음원, 처리, 장치 형식을 비교합니다.
- **설정**에서 WASAPI 장치, 공유·독점 모드, 원본 샘플레이트 처리, 최대 8채널 출력을 선택합니다. 공유 모드는 Windows에서 다시 변환될 수 있습니다. 무중단 재생은 처리 형식이 호환되는 곡 사이에서 지원합니다.

**Direct 모드는 앱 볼륨과 DSP를 우회합니다. 먼저 앰프 볼륨을 낮추세요.** Direct PCM은 호환되는 16·24비트 PCM WAV용입니다. 스테레오 DSF의 DoP 전송은 호환 DAC가 필요한 실험 기능입니다. 실제 DAC 출력은 별도 검증이 필요합니다. ASIO와 Native DSD는 지원하지 않습니다.

주요 형식은 WAV, FLAC, MP3입니다. 그 외 형식은 Windows Media Foundation 코덱에 따라 지원 여부가 달라지며, 이 경로는 곡당 디코딩 결과가 384 MiB 이하여야 합니다. [세부 제한과 사용법](Studio.md)도 참고하세요.

## 소스에서 빌드하기

Windows x64, Tk가 포함된 Python 3.14 x64, Visual Studio 2022 Community의 C++ 데스크톱 개발 도구와 Windows SDK가 필요합니다. Visual Studio 설치 위치가 다르면 [build.cmd](Studio/build.cmd)의 `vcvars64.bat` 경로를 수정하세요.

저장소 루트에서 PowerShell을 열고 실행합니다.

```powershell
Set-Location Studio
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\build.cmd
.\.venv\Scripts\python.exe LumaApp.py
```

플레이어를 종료한 뒤 아래 명령으로 콘솔 창이 없는 단일 실행 파일 `Studio\dist\LUMA.exe`를 만듭니다. 저장소에는 빌드된 실행 파일을 포함하지 않습니다.

```powershell
.\.venv\Scripts\python.exe release.py
.\.venv\Scripts\python.exe validate.py
```

## 검증

같은 환경의 `Studio` 폴더에서 실행합니다. 일부 테스트는 Windows 기본 공유 출력을 무음으로 열고, 창 테스트는 잠시 화면에 표시됩니다.

```powershell
foreach ($test in 'verify.py','verify_ux.py','verify_views.py','verify_remote.py','verify_language.py','window_test.py') {
    .\.venv\Scripts\python.exe $test
    if ($LASTEXITCODE) { throw $test }
}
```

합성 PCM, DoP 프레임, FIR 라우팅, EQ 응답, 위젯, 대기열, 로컬 원격제어, 창 조작을 검사합니다. 외부 DAC의 실제 출력은 이 테스트에 포함되지 않습니다.

## 단축키

| 동작 | 단축키 |
|---|---|
| 검색 / 첫 결과 재생 | Ctrl+F / Enter |
| 파일 / 폴더 추가 | Ctrl+O / Ctrl+Shift+O |
| 재생과 일시 정지 / 음소거 | Space / Ctrl+M |
| 이전 곡 / 다음 곡 | Ctrl+← / Ctrl+→ |
| 대기열 / 목록 저장 | Ctrl+Q / Ctrl+S |
| 뒤로 / 전체 화면 | Alt+← / F11 |

## 데이터와 원격제어

라이브러리 DB와 설정은 `%LOCALAPPDATA%\LumaStudio`에 저장됩니다. 폴더 자동 수집은 45초마다 새 파일을 확인합니다. 삭제된 파일의 기록은 자동으로 제거하지 않습니다. 동기화 가사는 음원 옆에 같은 이름의 UTF-8 `.lrc` 파일을 둡니다.

PC와 휴대폰에 Tailscale을 별도로 설치한 후 **사운드 → 원격 제어**에서 켭니다. 신뢰하는 Tailscale 네트워크에서만 사용하세요. 휴대폰 브라우저로 화면에 표시된 주소에 접속하고 세션 코드를 입력합니다. PC의 Tailscale IPv4 주소와 8765 포트를 사용하며, 대기열 앞 1,500곡까지 표시합니다. 음악은 PC에서 재생되고 Direct 모드에서는 원격 일시 정지만 가능합니다. 앱을 닫으면 서버도 종료됩니다.

## 라이선스

자체 소스는 [MIT](LICENSE), 포함된 miniaudio 헤더는 MIT-0입니다. [외부 라이브러리 고지](THIRD_PARTY_NOTICES.txt)를 참고하세요. 패키징된 앱에서 LUMA 로고를 누르면 런타임 라이선스를 확인할 수 있습니다.
