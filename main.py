"""실행: python main.py (Python 3.10 이상, 외부 패키지 불필요)."""

import shlex

from mini_git import Commit, MiniGitError, Repository


HELP = """INIT <user_name>
BRANCH <branch_name>
SWITCH <branch_name>
COMMIT <message>
LOG [--sort-by=date|author]
PATH <commit1> <commit2>
ANCESTORS <commit_hash>
SEARCH <keyword>
SEARCH --author=<name>
HELP
EXIT / QUIT
공백을 포함한 인자는 따옴표로 감싸세요."""


def format_commits(commits: list[Commit]) -> str:
    """로그·조상·검색이 공유하는 출력 형식."""
    return "\n".join(
        f"commit {commit.hash} ({commit.author}, {commit.timestamp.isoformat(timespec='microseconds')})\n"
        f"  {commit.message}"
        for commit in commits
    ) or "No commits"


class MiniGitCLI:
    """따옴표를 지원하는 명령 파서. execute는 출력 문자열 또는 종료 시 None을 반환한다."""

    def __init__(self) -> None:
        self.repository = Repository()

    def execute(self, line: str) -> str | None:
        """입력 오류를 표준 메시지로 바꾸며, REPL 없이도 명령을 실행할 수 있다."""
        try:
            tokens = shlex.split(line)
        except ValueError:
            return "Invalid args"
        if not tokens:
            return ""
        command, args = tokens[0].upper(), tokens[1:]
        try:
            return self._dispatch(command, args)
        except MiniGitError as error:
            return str(error)

    def _dispatch(self, command: str, args: list[str]) -> str | None:
        """문법을 검증한 뒤 저장소 메서드로 실행을 위임한다."""
        counts = {
            "INIT": 1, "BRANCH": 1, "SWITCH": 1, "COMMIT": 1,
            "PATH": 2, "ANCESTORS": 1, "SEARCH": 1,
            "HELP": 0, "EXIT": 0, "QUIT": 0,
        }
        if command == "LOG":
            if not args:
                return format_commits(self.repository.log())
            if len(args) == 1 and args[0] in ("--sort-by=date", "--sort-by=author"):
                return format_commits(self.repository.log(args[0].split("=", 1)[1]))
            raise MiniGitError("Invalid args")
        if command not in counts:
            return f"Unknown command: {command}"
        if len(args) != counts[command] or any(not arg.strip() for arg in args):
            raise MiniGitError("Invalid args")
        repo = self.repository
        if command in ("EXIT", "QUIT"):
            return None
        if command == "HELP":
            return HELP
        if command == "INIT":
            repo.initialize(args[0])
            return f"Initialized repository.\nCurrent branch: main\nCurrent user: {repo.user}"
        if command == "BRANCH":
            repo.branch(args[0])
            return f"Created branch: {args[0]}"
        if command == "SWITCH":
            repo.switch(args[0])
            return f"Switched to branch: {args[0]}"
        if command == "COMMIT":
            commit = repo.commit(args[0])
            return f"[{repo.current_branch} {commit.hash}] {commit.message}"
        if command == "PATH":
            path = repo.path(*args)
            return "No path" if path is None else "Path: " + "->".join(path)
        if command == "ANCESTORS":
            return format_commits(repo.ancestors(args[0]))
        if command == "SEARCH":
            query = args[0]
            by_author = query.startswith("--author=")
            if by_author:
                query = query.split("=", 1)[1]
            elif query.startswith("--"):
                raise MiniGitError("Invalid args")
            matches = repo.search(query, by_author=by_author)
            return f"Found {len(matches)} commit(s):\n" + format_commits(matches)
        raise AssertionError("Unhandled command")


def main() -> None:
    """한 프로세스에서 저장소를 유지하며 EOF, Ctrl+C, exit/quit로 종료한다."""
    cli = MiniGitCLI()
    print("Mini Git — HELP로 명령어를 확인하세요.")
    while True:
        try:
            line = input("mini-git> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        result = cli.execute(line)
        if result is None:
            break
        if result:
            print(result)


if __name__ == "__main__":
    main()
