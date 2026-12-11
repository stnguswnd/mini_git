"""커밋 모델, 역색인, 메모리 저장소. CLI와 독립적으로 사용할 수 있다."""

from dataclasses import dataclass
from datetime import datetime, timezone

from algorithms import ancestors, merge_sort, shortest_path, topological_order


class MiniGitError(Exception):
    """CLI에서 traceback 대신 사용자에게 표시할 입력·상태 오류."""


@dataclass(frozen=True)
class Commit:
    """생성 후 변경하지 않는 커밋 메타데이터. parents는 부모 해시의 튜플이다."""

    hash: str
    message: str
    author: str
    timestamp: datetime
    parents: tuple[str, ...]


class InvertedIndex:
    """토큰/작성자를 키로, 생성 순서를 유지하는 해시 목록을 값으로 저장한다."""

    def __init__(self) -> None:
        self.keyword: dict[str, list[str]] = {}
        self.author: dict[str, list[str]] = {}

    def add(self, commit: Commit) -> None:
        """커밋 생성 직후 등록한다. 메시지의 반복 토큰은 한 번만 등록한다."""
        for token in dict.fromkeys(commit.message.lower().split()):
            self.keyword.setdefault(token, []).append(commit.hash)
        self.author.setdefault(commit.author, []).append(commit.hash)

    def search_keyword(self, query: str) -> list[str]:
        """완전한 토큰 일치 검색. 여러 토큰은 AND 조건으로 교집합을 구한다."""
        tokens = list(dict.fromkeys(query.lower().split()))
        if not tokens:
            return []
        postings = [self.keyword.get(token, []) for token in tokens]
        if any(not posting for posting in postings):
            return []
        # 가장 짧은 목록을 후보로 삼고, 전체 커밋 저장소는 순회하지 않는다.
        smallest = min(range(len(postings)), key=lambda i: len(postings[i]))
        membership = [set(posting) for i, posting in enumerate(postings) if i != smallest]
        return [value for value in postings[smallest] if all(value in group for group in membership)]

    def search_author(self, name: str) -> list[str]:
        """작성자 이름을 대소문자까지 정확히 일치시킨다."""
        return list(self.author.get(name, []))


class Repository:
    """브랜치 포인터, HEAD, 커밋 저장소, 그래프 인접 목록을 관리한다."""

    def __init__(self) -> None:
        self.commits: dict[str, Commit] = {}
        self.branches: dict[str, str | None] = {}
        self.current_branch: str | None = None
        self.user: str | None = None
        self.index = InvertedIndex()
        self.parents: dict[str, tuple[str, ...]] = {}
        self.adjacency: dict[str, list[str]] = {}
        self._next_id = 1

    @staticmethod
    def _validate_text(value: str) -> None:
        if not value.strip():
            raise MiniGitError("Invalid args")

    def _require_initialized(self) -> None:
        if self.current_branch is None:
            raise MiniGitError("Repository not initialized")

    def _require_commit(self, commit_hash: str) -> None:
        if commit_hash not in self.commits:
            raise MiniGitError(f"Unknown commit: {commit_hash}")

    @property
    def head(self) -> str | None:
        """HEAD는 현재 브랜치를 통해 해석한다. 빈 브랜치의 HEAD는 None이다."""
        self._require_initialized()
        return self.branches[self.current_branch]

    def initialize(self, user: str) -> None:
        """main과 사용자를 설정한다. 재초기화는 기존 이력을 보존하며 거절한다."""
        self._validate_text(user)
        if self.current_branch is not None:
            raise MiniGitError("Repository already initialized")
        self.user = user
        self.branches["main"] = None
        self.current_branch = "main"

    def branch(self, name: str) -> None:
        """현재 HEAD를 가리키는 브랜치를 만들되 현재 브랜치는 바꾸지 않는다."""
        self._require_initialized()
        self._validate_text(name)
        if name in self.branches:
            raise MiniGitError(f"Branch already exists: {name}")
        self.branches[name] = self.head

    def switch(self, name: str) -> None:
        """현재 브랜치를 전환한다."""
        self._require_initialized()
        if name not in self.branches:
            raise MiniGitError(f"Unknown branch: {name}")
        self.current_branch = name

    def commit(self, message: str) -> Commit:
        """새 커밋, 그래프, 역색인을 등록하고 현재 브랜치의 포인터를 이동한다."""
        self._require_initialized()
        self._validate_text(message)
        previous = self.head
        parents = () if previous is None else (previous,)
        # Python 정수는 고정 폭 오버플로가 없고, 카운터는 절대 재사용하지 않는다.
        commit_hash = f"c{self._next_id:06x}"
        self._next_id += 1
        commit = Commit(commit_hash, message, self.user, datetime.now(timezone.utc), parents)
        self.commits[commit.hash] = commit
        self.parents[commit.hash] = parents
        self.adjacency[commit.hash] = list(parents)
        for parent in parents:
            self.adjacency[parent].append(commit.hash)
        self.index.add(commit)
        self.branches[self.current_branch] = commit.hash
        return commit

    def log(self, sort_by: str | None = None) -> list[Commit]:
        """전체 저장소를 위상 순서 또는 명시된 키의 오름차순으로 반환한다."""
        self._require_initialized()
        if sort_by is None:
            return [self.commits[value] for value in topological_order(self.parents)]
        if sort_by == "date":
            return merge_sort(list(self.commits.values()), key=lambda commit: commit.timestamp)
        if sort_by == "author":
            return merge_sort(list(self.commits.values()), key=lambda commit: commit.author)
        raise MiniGitError("Invalid args")

    def path(self, start: str, goal: str) -> list[str] | None:
        """존재하는 두 커밋의 무방향 최단 경로를 반환한다."""
        self._require_initialized()
        self._require_commit(start)
        self._require_commit(goal)
        return shortest_path(self.adjacency, start, goal)

    def ancestors(self, commit_hash: str) -> list[Commit]:
        """조상을 DFS 방문 순서로 반환한다. 현재 커밋 자신은 제외한다."""
        self._require_initialized()
        self._require_commit(commit_hash)
        return [self.commits[value] for value in ancestors(self.parents, commit_hash)]

    def search(self, query: str, *, by_author: bool = False) -> list[Commit]:
        """역색인이 반환한 해시로만 커밋을 조회한다."""
        self._require_initialized()
        self._validate_text(query)
        hashes = self.index.search_author(query) if by_author else self.index.search_keyword(query)
        return [self.commits[value] for value in hashes]
