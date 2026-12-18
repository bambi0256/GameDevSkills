# 초기에 정할 기술 결정

추천은 1인·소규모 PC 게임 기준이다.

| 항목 | 추천 | 정할 때 볼 것 |
|---|---|---|
| 엔진 | Unity 최신 LTS, URP, Input System | 설치된 에디터 버전, 쓰려는 패키지의 지원 버전 |
| 숫자 자료형 | 정수 수치 `int`/`long`, 공식 계산 `double` | 예상 최대 수치(`int`는 약 21억에서 넘친다) |
| 시간 | 규칙은 고정 틱, 화면은 보간 | 배속·재현이 필요 없으면 프레임 시간도 된다 |
| 난수 | 시드를 받는 자체 난수를 Core에 | 같은 시드로 버그를 재현할 수 있다 |
| 저장 | `persistentDataPath` 아래 JSON, 설정은 별도 파일 | **형식 버전 번호를 처음부터** 넣는다. 옛 저장을 버릴지 옮길지, 자동 저장 시점 |
| 회사·제품 이름 | 출시 이름으로 일찍 확정 | 저장 폴더 경로가 여기에 묶인다. 나중에 바꾸면 저장과 클라우드가 끊긴다 |
| 수치 데이터 | `Resources/Balance/balance.json` 한 파일 | 디자이너가 에디터에서 만지면 ScriptableObject |
| 로컬라이징 | 문구가 적으면 언어별 `키=값` 텍스트, 많으면 Unity Localization | 출시 언어 수, CJK 글꼴 라이선스와 크기, 없는 키의 대체 순서 |
| 외부 SDK | 인터페이스 뒤에 두고, 없으면 아무것도 안 하는 구현으로 계속 | 스팀 없이도 에디터·개발 실행이 돼야 한다 |
| 역할 | 구현과 통합을 나눌지 | `templates/VERSIONING.md` 2장 |

## 도구
Unity Hub·에디터, Git + Git LFS, .NET SDK, Python 3.10 이상. 경로와 버전은 `local/connections.md`에 적는다.

## Unity 패키지
아래는 실제 프로젝트(Unity 6000.3·6000.4)에서 쓰는 것이다. 버전은 설치된 에디터에 맞춰 Package Manager에서 고르고, `manifest.json`과 `packages-lock.json`을 함께 커밋한다.

| 패키지 | 용도 |
|---|---|
| `com.unity.render-pipelines.universal` | URP |
| `com.unity.inputsystem` | 입력 |
| `com.unity.test-framework` | EditMode 테스트 |
| `com.unity.nuget.newtonsoft-json` | JSON 데이터·저장 |
| `com.rlabrecque.steamworks.net` | 스팀(출시 준비 때). `https://github.com/rlabrecque/Steamworks.NET.git?path=/com.rlabrecque.steamworks.net#<버전 태그>`로 버전을 고정한다 |

유료 에셋이나 새 외부 패키지는 사용자 승인 뒤에 넣는다.
