# GameDevSkills

새 게임 프로젝트를 시작할 때 필요한 **기본 규칙·문서 틀·에이전트 스킬**과, 이 PC에서 쓰는 **외부 연결 정보**를 한곳에 두는 도구. 게임 코드와 특정 게임의 기획·수치는 두지 않는다.

## 무엇이 어디에 있나
| 필요한 것 | 위치 |
|---|---|
| 새 프로젝트 시작 절차, 폴더·지침서 구조 | [project-setup](skills/project-setup/SKILL.md) |
| 버전 관리·커밋 규칙 | [VERSIONING.md](skills/project-setup/templates/VERSIONING.md) |
| 주석·문서 수정 규칙 | [DOCS.md](skills/project-setup/templates/DOCS.md) |
| `.gitignore`·`.gitattributes` 틀 | [templates/](skills/project-setup/templates/) |
| 도구·패키지, 초기 기술 결정 | [early-decisions.md](skills/project-setup/references/early-decisions.md) |
| 기획 문서 작성과 적용 | [game-concept](skills/game-concept/SKILL.md) |
| 시장 조사, 레퍼런스 검색, 보고서 규칙 | [steam-market-research](skills/steam-market-research/SKILL.md) |
| 스팀 출시 준비 | [steam-launch-prep](skills/steam-launch-prep/SKILL.md) |
| 이정표 단위로 맡기기, 위임, 점검 | [autonomous-workflow](skills/autonomous-workflow/SKILL.md) |
| 계정·연결 정보, API 키, 조사 자료 | `local/` (git 제외, 이 PC에만 있음) |

보통 순서: `steam-market-research` → `game-concept` → `project-setup` → 개발(`autonomous-workflow`) → `steam-launch-prep`. 스팀에 낼 게임이면 `steam-launch-prep`의 "처음부터 정할 것"은 개발 전에 본다.

## 새 프로젝트에서 쓰기
프로젝트 폴더에서 에이전트에게 이렇게 요청한다.
> `C:\Users\bambi\Unity\GameDevSkills\skills\project-setup\SKILL.md`대로 이 프로젝트를 준비해 줘.

스킬을 자동으로 쓰게 하려면 프로젝트에 연결한다(정션이라 관리자 권한이 필요 없다).
```powershell
$s = 'project-setup'   # 쓸 스킬 이름
New-Item -ItemType Directory -Force .claude\skills | Out-Null
New-Item -ItemType Junction -Path ".claude\skills\$s" -Target "C:\Users\bambi\Unity\GameDevSkills\skills\$s"
```

## 로컬 정보 (`local/`)
| 파일 | 내용 |
|---|---|
| `local/connections.md` | 서비스·계정 이름, 앱 ID, 도구 경로, 연결 상태. 비밀 값은 적지 않는다 |
| `local/secrets.env` | API 키·토큰(`이름=값`) |
| `local/market-research/` | 시장 조사 원본 데이터와 보고서 |

- 새 PC에서는 `local.example/`을 `local/`로 복사해 채운다.
- 로그인 비밀번호와 2단계 인증 코드는 여기에도 적지 않는다. 비밀번호 관리자를 쓰고, 필요할 때 사람이 직접 입력한다.
- **git이 백업하지 않는다.** 따로 백업하고, 이 레포에서 `git clean -x`를 쓰지 않는다(`local/`이 지워진다).

키를 현재 터미널의 환경 변수로 불러오기:
```powershell
Get-Content C:\Users\bambi\Unity\GameDevSkills\local\secrets.env | ForEach-Object { if ($_ -match '^\s*(\w+)=(.+)$') { Set-Item "env:$($Matches[1])" $Matches[2].Trim() } }
```
