# Mini Git — 미션 5-2

Python으로 직접 구현한 메모리 기반 Mini Git입니다. 커밋 메타데이터를 DAG로 관리하고, 브랜치·로그·경로 탐색·역색인 검색·직접 구현한 병합 정렬을 제공합니다.

필수 기능만 구현했습니다. Diff, Merge 명령, 정렬 성능 비교는 포함하지 않습니다. 실제 파일 내용 추적, 네트워크 통신, 디스크 저장도 하지 않습니다. 프로그램을 종료하면 데이터가 사라집니다.

## 실행 및 테스트

Python 3.10 이상이 필요하며 외부 패키지 설치는 필요 없습니다. 파일들이 있는 폴더에서 실행합니다.

```bash
python main.py
```

`python` 명령이 없는 환경에서는 다음을 사용합니다. 현재 작업 환경은 Python 3.10.12로 검증했습니다.

```bash
python3 main.py
python3 -m unittest -v
```

`mini-git>`에서 명령을 입력하고 `exit` 또는 `quit`로 종료합니다. EOF(Ctrl+D)와 Ctrl+C로도 종료할 수 있습니다. `HELP`로 명령 목록을 확인합니다.

## 파일 구성

| 파일 | 책임 |
| --- | --- |
| `main.py` | 엔트리 포인트, REPL, 따옴표 파싱, 인자 검증, 결과 출력 |
| `mini_git.py` | 불변 커밋 모델, 저장소·브랜치·HEAD, 역색인 |
| `algorithms.py` | 병합 정렬, Kahn 위상 정렬, BFS 최단 경로, 반복형 DFS |
| `test_mini_git.py` | 알고리즘·저장소·CLI 및 실제 프로세스 실행 테스트 |
| `EVALUATION.md` | 평가 문항별 답변, 복잡도, 설계 선택과 확장 방안 |

엔트리 포인트는 `main.py` 하나입니다. 실행에 필요한 `mini_git.py`와 `algorithms.py`도 같은 폴더에 함께 제출합니다.

## 명령 문법

명령어 이름은 대소문자를 구분하지 않습니다. 옵션 이름·값, 브랜치 이름, 작성자 이름, 커밋 해시는 대소문자를 구분합니다. 공백이 있는 인자는 작은따옴표 또는 큰따옴표로 감쌉니다. 빈 문자열이나 공백만 있는 인자는 거절합니다.

| 명령 | 동작 |
| --- | --- |
| `INIT "Alice Kim"` | 사용자 설정, 빈 `main` 생성, HEAD를 `main`에 연결 |
| `BRANCH feature` | 현재 HEAD를 가리키는 브랜치 생성. 자동 전환하지 않음 |
| `SWITCH feature` | 현재 브랜치 전환 |
| `COMMIT "Add login feature"` | 현재 HEAD를 부모로 새 커밋 생성 후 브랜치 포인터 이동 |
| `LOG` | 모든 브랜치를 포함한 전체 커밋을 부모부터 출력 |
| `LOG --sort-by=date` | timestamp 오름차순 출력 |
| `LOG --sort-by=author` | 작성자 이름의 Python 문자열 비교 기준 오름차순 출력 |
| `PATH c000001 c000003` | 부모 연결을 무방향으로 본 최단 경로 출력 |
| `ANCESTORS c000003` | 자신을 제외한 모든 조상 출력, 중복 제거 |
| `SEARCH login` | 대소문자를 무시한 완전한 토큰 일치 검색 |
| `SEARCH "login feature"` | 두 토큰을 모두 포함하는 커밋 검색(AND) |
| `SEARCH --author="Alice Kim"` | 작성자 이름이 정확히 일치하는 커밋 검색 |
| `HELP` | 명령 목록 |
| `EXIT` / `QUIT` | 종료 |

평가표 일부의 `author=...`, `sort-by=...` 생략 표기 대신, 미션의 **CLI 문법 표준**인 `--author=...`, `--sort-by=...`를 사용합니다.

### 명시적으로 정한 동작

- `INIT`은 세션당 한 번만 허용합니다. 다시 입력하면 `Repository already initialized`를 출력하고 기존 상태를 유지합니다. 사용자를 바꾸는 별도 명령은 없으므로 일반 CLI 세션의 커밋 작성자는 모두 같습니다. 정렬 함수와 역색인은 여러 작성자도 처리하며 테스트에서는 별도의 커밋 데이터로 검증합니다.
- 빈 브랜치의 HEAD는 `None`입니다. 첫 커밋은 부모가 없습니다. 첫 커밋 전에 만든 별도 브랜치에서 커밋하면 연결되지 않은 루트도 생성할 수 있습니다.
- 해시는 `c000001`, `c000002`, … 형태의 증가 카운터를 16진수로 표현한 식별자입니다. 암호학적 해시가 아닙니다. 같은 메시지로 여러 번 커밋해도 서로 다른 해시를 받습니다. 최소 6자리이며 범위를 넘으면 자릿수가 늘어납니다.
- timestamp는 시간대가 포함된 UTC 시각입니다. 출력의 `+00:00`은 UTC를 의미합니다.
- 기본 `LOG`는 Kahn 위상 정렬을 사용합니다. 동시에 출력 가능한 커밋은 큐에 들어온 순서를 따릅니다. 날짜·작성자 정렬은 안정 정렬이므로 같은 키에서는 생성 순서를 보존합니다. 명시적 정렬에서는 부모 우선 조건을 별도로 보장하지 않습니다.
- `PATH`는 간선 수가 가장 적은 경로를 선택합니다. 동률이면 `hash1->hash2->...` 전체 문자열이 사전순으로 가장 작은 경로를 선택합니다. 같은 커밋으로 가는 경로는 자기 자신 하나이며, 서로 연결되지 않았으면 `No path`입니다.
- `ANCESTORS`는 반복형 DFS 방문 순서이며 자신을 제외합니다. 부모 우선 출력이나 날짜순 출력은 요구하지 않습니다.
- 검색 토큰은 메시지에 `lower().split()`을 적용해 만듭니다. 부분 문자열 검색은 하지 않으므로 `log`로 `login`을 찾을 수 없습니다. 구두점도 보존하므로 `login!`과 `login`은 다른 토큰입니다.
- 공백이 포함된 키워드는 같은 규칙으로 나누어 AND 검색합니다. 연속된 구문이나 단어의 순서까지 일치할 필요는 없습니다. 결과는 생성 순서를 유지하며 같은 커밋은 한 번만 나옵니다.
- `--`로 시작하는 검색 인자는 옵션으로 예약합니다. 정의하지 않은 옵션은 `Invalid args`입니다.

## 실행 예시

새로 실행한 프로그램에서 아래 명령을 순서대로 입력할 수 있습니다.

```text
mini-git> init "Alice Kim"
Initialized repository.
Current branch: main
Current user: Alice Kim
mini-git> commit "Initial commit"
[main c000001] Initial commit
mini-git> branch feature
Created branch: feature
mini-git> switch feature
Switched to branch: feature
mini-git> commit "Add login feature"
[feature c000002] Add login feature
mini-git> switch main
Switched to branch: main
mini-git> commit "Add payment feature"
[main c000003] Add payment feature
mini-git> path c000002 c000003
Path: c000002->c000001->c000003
mini-git> search "login"
Found 1 commit(s):
commit c000002 (Alice Kim, 2026-12-09T01:00:00.000000+00:00)
  Add login feature
mini-git> quit
```

시각은 예시이며 실제 실행 시각이 출력됩니다. 위 상태에서 `LOG`는 `c000001`, `c000002`, `c000003` 순서이고, `ANCESTORS c000003`은 `c000001`만 출력합니다. `c000002`는 형제 브랜치의 커밋으로 조상이 아닙니다.

`No path`는 **새로 실행한 프로그램**에서 다음처럼 확인합니다.

```text
INIT Alice
BRANCH separate
COMMIT "Main root"
SWITCH separate
COMMIT "Separate root"
PATH c000001 c000002
```

## 오류 처리

오류를 출력한 뒤 REPL은 다음 명령을 계속 받습니다.

| 상황 | 출력 |
| --- | --- |
| 인자 개수, 빈 인자, 따옴표, 옵션 문법 오류 | `Invalid args` |
| 초기화 전에 저장소 기능 호출 | `Repository not initialized` |
| 두 번째 초기화 | `Repository already initialized` |
| 중복 브랜치 생성 | `Branch already exists: <name>` |
| 없는 브랜치로 전환 | `Unknown branch: <name>` |
| 없는 커밋 조회 | `Unknown commit: <hash>` |
| 알 수 없는 명령 | `Unknown command: <COMMAND>` |
| 빈 로그 또는 조상 없음 | `No commits` |
| 검색 결과 없음 | `Found 0 commit(s):` 다음 줄에 `No commits` |

## 구현 핵심

`commits[hash]`로 평균 O(1) 조회하고, `branches[name]`에는 마지막 커밋 해시만 저장합니다. 새 커밋은 기존 커밋만 부모로 참조하고 생성 후 부모를 바꾸지 않아 사이클이 생기지 않습니다. 부모 목록과 무방향 인접 목록은 커밋 생성 시 함께 갱신합니다.

`LOG`는 부모→자식 관점의 Kahn 알고리즘, `ANCESTORS`는 자식→부모 방향의 DFS를 사용합니다. `PATH`는 목적지에서 BFS로 거리를 구한 후, 거리가 1씩 감소하는 이웃 중 문자열 순서가 가장 작은 노드를 차례로 선택합니다. 최단 길이와 사전순 조건을 모두 만족하며 매번 전체 경로를 복사하지 않습니다.

날짜·작성자 정렬은 직접 작성한 반복형 병합 정렬입니다. 평균·최악 O(n log n), 추가 공간 O(n), 안정 정렬입니다. 표준 정렬 API와 그래프 전용 라이브러리를 사용하지 않습니다.

역색인은 `keyword -> 해시 목록`, `author -> 해시 목록`입니다. 단일 토큰/작성자 검색은 평균 O(1)로 목록을 찾고 O(k)로 결과를 가져옵니다. 여러 토큰 검색은 해당 토큰들의 목록만 교차 확인합니다. 전체 커밋을 순회하지 않습니다.

## 테스트 범위

테스트는 브랜치 분기와 HEAD 이동, 고유 해시, 부모 우선 로그, 무방향 경로, 연결되지 않은 루트, 잘못된 입력, 따옴표·명령 대소문자, 검색 인덱스, 다중 작성자·날짜 정렬, 안정성, 깊은 조상 탐색, 실제 REPL 종료를 확인합니다. 검색이 저장소 전체를 순회하면 실패하는 테스트도 포함합니다.

필수 CLI에는 Merge가 없어서 일반적으로 생성되는 그래프는 포리스트입니다. 다중 부모 DAG, 복수 최단 경로 동률, 사이클 감지는 독립 알고리즘에 테스트 그래프를 직접 전달해 검증합니다. 작은 무작위 그래프에서는 모든 단순 경로를 열거한 정답과 `PATH` 결과를 비교합니다.
