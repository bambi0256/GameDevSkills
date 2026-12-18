# <게임 이름> — 작업 규칙

<장르와 한 줄 소개>. <엔진 버전>, <렌더 파이프라인>.

## 문서 지도
| 문서 | 내용 | 언제 읽나 |
|---|---|---|
| [docs/GDD.md](docs/GDD.md) | 게임 디자인, 미결정 사항 | 기능을 만들거나 바꾸기 전 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 폴더·어셈블리, 저장·시간·로컬라이징 방식 | 코드 구조를 건드리기 전 |
| [docs/VERSIONING.md](docs/VERSIONING.md) | 브랜치·커밋·머지·태그 | 커밋·머지 전 |
| `C:\Users\bambi\Unity\GameDevSkills\skills\project-setup\templates\DOCS.md` | 주석·문서 수정 공용 규칙 | 주석·문서를 쓰기 전 |
| `C:\Users\bambi\Unity\GameDevSkills\local\connections.md` | 계정·앱 ID·도구 경로(git에 없음) | 외부 서비스를 쓸 때 |
<!-- 있는 문서만 남긴다: SPEC.md, BALANCE.md, STEAM.md -->

## 반드시 지킬 규칙
1. **언어**: 대화, 주석, 커밋 메시지, 문서는 <언어>로, 식별자는 영어로 쓴다.
2. **수치·문구 하드코딩 금지**: 수치는 <데이터 파일>, 화면 문구는 로컬라이징 키로 둔다. 이유: 코드를 고치지 않고 조정·번역한다. (예외: 수학 상수, 인덱스, 렌더링 설정)
3. **게임 규칙은 Core에**: `Assets/_Project/Scripts/Core`는 `UnityEngine`을 참조하지 않는다. 이유: 에디터 없이 테스트한다.
4. **범위**: 문서에 없는 기능을 넣지 않는다. `미정` 항목은 임의로 정하지 않고 묻는다.
5. **계정 정보**: 비밀번호·키·토큰을 레포에 적지 않는다. 필요한 키는 환경 변수로 읽는다.
6. **보고**: 중요한 설계 결정, QA가 필요한 것, 에디터·외부 사이트에서 사람이 할 일은 사용자에게 알린다.
<!-- 프로젝트 고유 규칙을 이유와 함께 더한다. 모두 10개 이하. -->

## 자주 쓰는 명령
```bash
U="/c/Program Files/Unity/Hub/Editor/<버전>/Editor/Unity.exe"
"$U" -batchmode -quit -projectPath . -logFile Logs/compile.log; grep -c "error CS" Logs/compile.log
"$U" -batchmode -projectPath . -runTests -testPlatform EditMode -testResults Logs/editmode.xml -logFile Logs/test.log
```
에디터가 이 폴더를 열고 있으면 배치 모드가 실패한다. 작업 트리에서 돌리거나 사용자에게 콘솔 확인을 요청한다. 사용자의 에디터를 끄지 않는다.
