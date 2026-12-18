# 게이트 명령 (PowerShell)

모든 명령은 Windows PowerShell 5.1 기준이다. 결과물은 레포 밖 작업 폴더(`$out`)에 둔다. "확인" 표시가 없는 것은 제안이다(아직 돌려 보지 않음).

```powershell
$out = Join-Path $env:TEMP "gate-$(Get-Date -Format yyyyMMdd-HHmm)"   # 또는 프로젝트별 작업 폴더
New-Item -ItemType Directory -Force $out | Out-Null
$unity = 'C:\Program Files\Unity\Hub\Editor\<버전>\Editor\Unity.exe'
$proj = (Get-Location).Path   # 게임 레포 루트
```

게임 레포에 아래 이름의 에디터 정적 함수를 두고 `-executeMethod`로 부르는 것을 제안한다. 함수 이름은 게임 레포 CLAUDE.md에서 바꿔도 된다(우선순위 2).

```powershell
function Invoke-UnityGate([string]$method, [string]$name) {
  & $unity -batchmode -nographics -quit -projectPath $proj -executeMethod $method -logFile "$out\$name.log" | Out-Null
  "$name exit=$LASTEXITCODE"   # 0 이면 통과. 함수는 실패 시 EditorApplication.Exit(1)
}
```

## 컴파일·테스트 (확인: LodestarStory에서 같은 인자를 Git Bash로 돌림. 아래 PowerShell 형태는 아직 안 돌려 봄)
```powershell
& $unity -batchmode -quit -projectPath $proj -logFile "$out\compile.log" | Out-Null
(Select-String -Path "$out\compile.log" -Pattern 'error CS').Count      # 0 이어야 통과
& $unity -batchmode -projectPath $proj -runTests -testPlatform EditMode `
  -testResults "$out\editmode.xml" -logFile "$out\test.log" | Out-Null
([xml](Get-Content "$out\editmode.xml")).'test-run' | Select-Object result,total,passed,failed
```
- `| Out-Null`을 붙여야 PowerShell이 Unity 종료를 기다린다. `-quit`은 `-runTests`와 함께 쓰지 않는다.
- 에디터가 그 폴더를 열고 있으면 배치 모드가 실패한다. 다른 작업 트리에서 돌리거나 사용자에게 콘솔 확인을 부탁한다. 사용자의 에디터를 끄지 않는다.
- 화면 캡처가 필요한 함수는 `-nographics` 없이 부른다.

## 로컬라이징
```powershell
Invoke-UnityGate 'Gates.Localization' 'loc'      # 기준 언어 키 중 다른 언어에 없는 키를 로그에 나열, 누락 0 이면 통과
```

## 세이브 호환
직전 이정표 빌드로 만든 세이브를 `Tests/SaveFixtures/<버전>.json`에 커밋해 두고, EditMode 테스트가 그 파일을 읽어 값 비교한다.
```powershell
& $unity -batchmode -nographics -projectPath $proj -runTests -testPlatform EditMode `
  -testFilter 'SaveCompat' -testResults "$out\save.xml" -logFile "$out\save.log" | Out-Null
```

## 에셋 검사
```powershell
Invoke-UnityGate 'Gates.Assets' 'assets'          # Missing 참조·스크립트, 빌드 씬에 포함된 tmp_/_Temp 에셋
```

## Windows 빌드·스크린샷
```powershell
Invoke-UnityGate 'Gates.BuildWindows' 'build'     # $out\build\<게임>.exe
$exe = Get-ChildItem "$out\build" -Filter *.exe | Select-Object -First 1
# 게임이 -screenshot 인자를 받으면 첫 화면을 찍고 종료하도록 만든다(제안)
& $exe.FullName -screen-width 1920 -screen-height 1080 -screenshot "$out\shot.png" | Out-Null
Test-Path "$out\shot.png"
```
