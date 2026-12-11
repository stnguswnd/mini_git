"""실행: python3 -m unittest -v. 외부 테스트 패키지는 사용하지 않는다."""

from datetime import datetime, timezone
import random
import subprocess
import sys
import unittest
from pathlib import Path

from algorithms import ancestors, merge_sort, shortest_path, topological_order
from main import MiniGitCLI
from mini_git import Commit, InvertedIndex, MiniGitError, Repository


class AlgorithmTests(unittest.TestCase):
    """명령으로 만들 수 없는 다중 부모 DAG도 독립 알고리즘 수준에서 검증한다."""

    def test_merge_sort_boundaries_and_stability(self):
        self.assertEqual(merge_sort([], key=lambda x: x), [])
        self.assertEqual(merge_sort([1], key=lambda x: x), [1])
        records = [(2, "a"), (1, "b"), (2, "c"), (1, "d"), (0, "e")]
        original = list(records)
        self.assertEqual(
            merge_sort(records, key=lambda item: item[0]),
            [(0, "e"), (1, "b"), (1, "d"), (2, "a"), (2, "c")],
        )
        self.assertEqual(records, original)

    def test_merge_sort_varied_sizes_and_keys(self):
        rng = random.Random(52)
        for size in (2, 3, 7, 32, 101, 1000):
            values = list(range(size))
            rng.shuffle(values)
            self.assertEqual(merge_sort(values, key=lambda x: x), list(range(size)))
            self.assertEqual(merge_sort(values, key=lambda x: -x), list(range(size - 1, -1, -1)))
        names = ["Zoe", "Alice", "Bob"]
        self.assertEqual(merge_sort(names, key=lambda x: x), ["Alice", "Bob", "Zoe"])

    def test_topological_order_multi_parent_and_disconnected(self):
        # 삽입 순서나 해시 순서에 의존하지 않고 부모가 먼저 나오는지 확인한다.
        parents = {"merge": ("left", "right"), "right": ("root",),
                   "other": (), "left": ("root",), "root": ()}
        result = topological_order(parents)
        positions = {node: i for i, node in enumerate(result)}
        self.assertEqual(set(result), set(parents))
        for node, previous in parents.items():
            for parent in previous:
                self.assertLess(positions[parent], positions[node])

    def test_topological_cycle_detection(self):
        with self.assertRaisesRegex(ValueError, "Cycle detected"):
            topological_order({"a": ("b",), "b": ("a",)})

    def test_shortest_path_tie_uses_lexicographic_order(self):
        adjacency = {"s": ["b", "a"], "b": ["s", "t"],
                     "a": ["s", "t"], "t": ["b", "a"], "alone": []}
        self.assertEqual(shortest_path(adjacency, "s", "t"), ["s", "a", "t"])
        self.assertEqual(shortest_path(adjacency, "t", "s"), ["t", "a", "s"])
        self.assertEqual(shortest_path(adjacency, "s", "s"), ["s"])
        self.assertIsNone(shortest_path(adjacency, "s", "alone"))

    def test_shortest_path_length_precedes_lexicographic_order(self):
        adjacency = {"s": ["a", "z"], "a": ["s", "b"],
                     "b": ["a", "t"], "z": ["s", "t"], "t": ["b", "z"]}
        self.assertEqual(shortest_path(adjacency, "s", "t"), ["s", "z", "t"])

    def test_path_matches_exhaustive_oracle_on_small_graphs(self):
        rng = random.Random(52)
        nodes = ["0", "01", "2", "3", "4", "5"]
        for _ in range(30):
            graph = {node: [] for node in nodes}
            for i, node in enumerate(nodes):
                for other in nodes[i + 1:]:
                    if rng.random() < 0.35:
                        graph[node].append(other)
                        graph[other].append(node)
            # 작은 그래프의 모든 단순 경로를 열거해 독립적인 정답을 만든다.
            paths = []
            stack = [[nodes[0]]]
            while stack:
                path = stack.pop()
                if path[-1] == nodes[-1]:
                    paths.append(path)
                    continue
                for neighbor in graph[path[-1]]:
                    if neighbor not in path:
                        stack.append(path + [neighbor])
            expected = min(paths, key=lambda p: (len(p), "->".join(p))) if paths else None
            self.assertEqual(shortest_path(graph, nodes[0], nodes[-1]), expected)

    def test_ancestors_diamond_and_deep_history(self):
        graph = {"root": (), "left": ("root",), "right": ("root",),
                 "merge": ("left", "right")}
        result = ancestors(graph, "merge")
        self.assertEqual(set(result), {"root", "left", "right"})
        self.assertEqual(len(result), 3)
        self.assertEqual(ancestors(graph, "root"), [])
        deep = {str(i): (str(i - 1),) if i else () for i in range(2500)}
        self.assertEqual(len(ancestors(deep, "2499")), 2499)


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repository()
        self.repo.initialize("Alice Kim")

    def test_init_branch_switch_commit(self):
        repo = self.repo
        self.assertEqual(repo.branches, {"main": None})
        self.assertIsNone(repo.head)
        self.assertEqual(repo.user, "Alice Kim")
        root = repo.commit("Initial commit")
        repo.branch("feature")
        self.assertEqual(repo.current_branch, "main")
        self.assertEqual(repo.branches["feature"], root.hash)
        repo.switch("feature")
        feature = repo.commit("Add login")
        repo.switch("main")
        main = repo.commit("Add payment")
        self.assertEqual(root.parents, ())
        self.assertEqual(feature.parents, (root.hash,))
        self.assertEqual(main.parents, (root.hash,))
        self.assertEqual(repo.head, main.hash)
        self.assertEqual(repo.branches["feature"], feature.hash)
        self.assertEqual(repo.path(feature.hash, main.hash), [feature.hash, root.hash, main.hash])
        self.assertEqual([c.hash for c in repo.log()], [root.hash, feature.hash, main.hash])

    def test_disconnected_roots(self):
        self.repo.branch("orphan")
        first = self.repo.commit("main root")
        self.repo.switch("orphan")
        second = self.repo.commit("other root")
        self.assertIsNone(self.repo.path(first.hash, second.hash))
        self.assertEqual(len(self.repo.log()), 2)

    def test_uniqueness_and_existing_parents(self):
        for _ in range(1000):
            before = set(self.repo.commits)
            commit = self.repo.commit("Repeated message")
            self.assertNotIn(commit.hash, before)
            self.assertTrue(all(parent in before for parent in commit.parents))
        self.assertEqual(len(self.repo.commits), 1000)

    def test_indexes_duplicate_tokens_and_queries(self):
        first = self.repo.commit("Add LOGIN login feature")
        self.repo.commit("Add payment feature")
        self.assertEqual(self.repo.index.keyword["login"], [first.hash])
        self.assertEqual(self.repo.search("LOGIN"), [first])
        self.assertEqual(self.repo.search("feature login"), [first])
        self.assertEqual(self.repo.search("log"), [])
        self.assertEqual(self.repo.search("login missing"), [])
        self.assertEqual(len(self.repo.search("Alice Kim", by_author=True)), 2)
        self.assertEqual(self.repo.search("alice kim", by_author=True), [])

    def test_search_does_not_scan_commit_store(self):
        commit = self.repo.commit("needle")

        class LookupOnly(dict):
            def __iter__(self):
                raise AssertionError("Full scan")

            def values(self):
                raise AssertionError("Full scan")

            def items(self):
                raise AssertionError("Full scan")

        self.repo.commits = LookupOnly(self.repo.commits)
        self.assertEqual(self.repo.search("needle"), [commit])
        self.assertEqual(self.repo.search("Alice Kim", by_author=True), [commit])

    def test_sort_modes_with_different_authors_and_timestamps(self):
        early = datetime(2024, 1, 1, tzinfo=timezone.utc)
        late = datetime(2024, 1, 2, tzinfo=timezone.utc)
        commits = [Commit("z", "first", "Zoe", late, ()),
                   Commit("a", "second", "Alice", early, ()),
                   Commit("b", "third", "Alice", late, ())]
        self.repo.commits = {commit.hash: commit for commit in commits}
        self.assertEqual([c.hash for c in self.repo.log("date")], ["a", "z", "b"])
        self.assertEqual([c.hash for c in self.repo.log("author")], ["a", "b", "z"])
        index = InvertedIndex()
        for commit in commits:
            index.add(commit)
        self.assertEqual(index.search_author("Alice"), ["a", "b"])

    def test_errors_do_not_change_state(self):
        first = self.repo.commit("first")
        for action, message in (
            (lambda: self.repo.initialize("Bob"), "Repository already initialized"),
            (lambda: self.repo.branch("main"), "Branch already exists: main"),
            (lambda: self.repo.switch("missing"), "Unknown branch: missing"),
            (lambda: self.repo.path(first.hash, "bad"), "Unknown commit: bad"),
            (lambda: self.repo.ancestors("bad"), "Unknown commit: bad"),
            (lambda: self.repo.commit("  "), "Invalid args"),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(MiniGitError, message):
                    action()
        self.assertEqual(self.repo.head, first.hash)
        self.assertEqual(self.repo.user, "Alice Kim")
        self.assertEqual(self.repo.commit("second").hash, "c000002")


class CLITests(unittest.TestCase):
    def setUp(self):
        self.cli = MiniGitCLI()

    def test_quoted_arguments_and_case_insensitive_commands(self):
        self.assertIn("Alice Kim", self.cli.execute('iNiT "Alice Kim"'))
        self.assertIn("c000001", self.cli.execute('cOmMiT "Add login feature"'))
        self.assertIn("Found 1", self.cli.execute('SeArCh "LOGIN feature"'))
        self.assertIn("Found 1", self.cli.execute('SEARCH --author="Alice Kim"'))
        self.assertIn("c000001", self.cli.execute("LoG --sort-by=date"))
        self.assertIn("c000001", self.cli.execute("LOG --sort-by=author"))
        self.assertEqual(self.cli.execute("PATH c000001 c000001"), "Path: c000001")
        self.assertEqual(self.cli.execute("ANCESTORS c000001"), "No commits")

    def test_invalid_arguments(self):
        self.cli.execute("INIT Alice")
        for line in ('INIT', 'COMMIT unquoted words', 'COMMIT "', 'COMMIT "  "',
                     'SEARCH --author=', 'SEARCH --bad=value', 'LOG --sort-by=hash',
                     'LOG --sort-by=date extra', 'PATH one', 'SWITCH', 'BRANCH',
                     'ANCESTORS', 'exit extra', 'SEARCH ""'):
            with self.subTest(line=line):
                self.assertEqual(self.cli.execute(line), "Invalid args")
        self.assertEqual(len(self.cli.repository.commits), 0)

    def test_uninitialized_empty_unknown_and_exit(self):
        self.assertEqual(self.cli.execute("LOG"), "Repository not initialized")
        self.assertEqual(self.cli.execute(""), "")
        self.assertEqual(self.cli.execute("wat"), "Unknown command: WAT")
        self.assertIsNone(self.cli.execute("QUIT"))
        self.assertIsNone(self.cli.execute("exit"))
        self.cli.execute("INIT Alice")
        self.assertEqual(self.cli.execute("LOG"), "No commits")
        self.assertIn("Found 0", self.cli.execute("SEARCH missing"))
        self.assertEqual(self.cli.execute("SWITCH missing"), "Unknown branch: missing")
        self.assertEqual(self.cli.execute("PATH bad worse"), "Unknown commit: bad")

    def test_no_path_output(self):
        for command in ('INIT Alice', 'BRANCH empty', 'COMMIT one',
                        'SWITCH empty', 'COMMIT two'):
            self.cli.execute(command)
        self.assertEqual(self.cli.execute("PATH c000001 c000002"), "No path")

    def test_repl_subprocess_exit_and_eof(self):
        for ending in ("quit\n", ""):
            result = subprocess.run(
                [sys.executable, "main.py"],
                input='init "Alice Kim"\ncommit "Initial commit"\nlog\n' + ending,
                text=True, capture_output=True, cwd=Path(__file__).parent, check=True,
            )
            self.assertIn("mini-git>", result.stdout)
            self.assertIn("[main c000001] Initial commit", result.stdout)
            self.assertIn("commit c000001 (Alice Kim,", result.stdout)
            self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
