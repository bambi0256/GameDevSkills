---
name: project-setup
description: 새 게임 프로젝트 레포의 초기 세팅을 한다. 지침서(CLAUDE.md·AGENTS.md)와 docs 구조, 폴더·어셈블리 구조, .gitignore·.gitattributes·LFS, 패키지, 버전 관리·커밋 규칙, 주석·문서 규칙, 나중에 바꾸기 어려운 기술 결정을 정리한다. "새 프로젝트 시작해", "레포 구성 잡아 줘", "CLAUDE.md 만들어 줘", "gitignore 넣어 줘", "커밋 규칙 정해 줘" 같은 요청에 쓴다.
---

# 새 프로젝트 준비

## 목표
코드를 쓰기 전에 **나중에 바꾸기 비싼 결정**을 정하고, 사람과 에이전트가 같은 규칙으로 일하게 한다.

## 절차
1. **확인**: 이미 있는 파일과 기획 문서를 읽는다. 장르·플랫폼·지원 언어를 모르면 `game-concept`부터 권한다. 있는 파일은 덮어쓰지 않고 합친다.
2. **결정 묻기**: [references/early-decisions.md](references/early-decisions.md)에서 빈 항목만 추천과 함께 묻는다. 스팀에 낼 게임이면 `steam-launch-prep`의 "처음부터 정할 것"도 함께 묻는다.
3. **git 준비 (첫 커밋 전)**
   - `.gitignore`: Unity는 `templates/unity.gitignore` + `templates/common.gitignore`를 이어 붙인다. 다른 엔진은 [github/gitignore](https://github.com/github/gitignore)의 해당 파일 + common.
   - `.gitattributes`: Unity는 `templates/unity.gitattributes`(이미지·모델·오디오가 LFS로 간다). **바이너리를 처음 커밋하기 전에** 넣고 `git lfs install`을 한 번 실행한다.
   - 확인: `git check-ignore Library local/x secrets.env`가 셋 다 출력하면 된다.
4. **지침서와 문서**: 아래 "문서 구조"에서 필요한 것만 만든다.
5. **폴더와 패키지**: 아래 "권장 구조"를 프로젝트에 맞게 줄여 `docs/ARCHITECTURE.md`에 적는다. 폴더·asmdef는 사용자가 Unity 프로젝트를 만든 뒤 만든다.
6. **보고**: 만든 파일, 정한 것, 미결정 사항, 사람이 할 일(Unity 프로젝트 생성, 원격 저장소 생성·push)을 짧게 알린다. 첫 커밋은 사용자 확인 뒤에 한다.

## 문서 구조
| 파일 | 언제 | 만드는 법 |
|---|---|---|
| `CLAUDE.md` | 항상 | [templates/CLAUDE.md](templates/CLAUDE.md)를 복사해 채운다 |
| `AGENTS.md` | 항상 | "작업 규칙은 CLAUDE.md를 따른다" 한 줄 |
| `docs/GDD.md` | 항상 | `game-concept` |
| `docs/SPEC.md`, `docs/BALANCE.md` | 규칙·수치가 많아질 때 | `game-concept` |
| `docs/ARCHITECTURE.md` | 코드를 시작할 때 | 환경, 폴더, 의존 방향, 초기 결정 결과 |
| `docs/VERSIONING.md` | 항상 | [templates/VERSIONING.md](templates/VERSIONING.md)를 따른다고 적고 `<...>` 자리와 다른 점만 |
| `docs/STEAM.md` | 스팀 작업을 시작할 때 | `steam-launch-prep` |

주석·문서 규칙은 [templates/DOCS.md](templates/DOCS.md)를 가리키기만 한다. 계정·앱 ID·도구 경로는 GameDevSkills의 `local/connections.md`에서 찾는다. 에이전트가 이 PC 밖에서 일하거나 협업자가 있으면, 가리키는 대신 문서를 복사한다.

## 권장 구조 (Unity)
```
Assets/_Project/
  Scripts/Core/      <Game>.Core     순수 C# 규칙(asmdef noEngineReferences), C# 9까지
  Scripts/Runtime/   <Game>.Runtime  화면·입력·연출. 규칙을 두지 않는다
  Scripts/Editor/    <Game>.Editor   에디터 메뉴와 도구
  Tests/EditMode/                    Core 규칙 테스트
  Resources/                         수치 데이터, 문구 파일
Tools/                               Unity 밖 도구(빌드·업로드 스크립트)
docs/
```
- 의존 방향은 `Core ← Runtime ← Editor`. 외부 에셋과 섞이지 않게 직접 만든 것은 모두 `_Project` 아래에 둔다.
- 빈 폴더는 만들지 않는다.

## 판단 기준
- **바꾸기 비싼 순서로 정한다**: 저장 형식·회사/제품 이름 > 숫자 자료형 > 어셈블리 경계 > 로컬라이징 > 나머지.
- **규칙은 짧게, 이유와 함께**: CLAUDE.md 규칙은 10개 이하. 이유가 없으면 예외 상황에서 잘못 판단한다.
