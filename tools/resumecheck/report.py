"""Collects results from every stage and prints them."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

LEVELS = ("FAIL", "WARN", "INFO", "PASS")


@dataclass
class Result:
    stage: str
    level: str   # FAIL blocks the upload, WARN costs you, INFO is context, PASS is fine
    code: str    # stable id, e.g. "contact.phone"; pass it to --ignore to silence a check you've decided on
    msg: str
    detail: list[str] = field(default_factory=list)


class Report:
    def __init__(self, ignore: set[str]):
        self.results: list[Result] = []
        self.ignore = ignore
        self.ignored = 0
        self.stage = ""

    def add(self, level: str, code: str, msg: str, detail: list[str] | None = None) -> None:
        assert level in LEVELS, level
        if code in self.ignore or code.split(".")[0] in self.ignore:
            self.ignored += 1
            return
        self.results.append(Result(self.stage, level, code, msg, list(detail or [])))

    def count(self, level: str) -> int:
        return sum(r.level == level for r in self.results)

    def print(self, titles: dict[str, str], quiet: bool) -> None:
        for stage, title in titles.items():
            rows = [r for r in self.results if r.stage == stage and not (quiet and r.level in ("PASS", "INFO"))]
            if not rows:
                continue
            print(f"\n== {stage}: {title}")
            for r in rows:
                print(f"  {r.level:<4}  {r.msg}  [{r.code}]")
                for d in r.detail:
                    print(f"          {d}")
        tail = f", {self.ignored} ignored" if self.ignored else ""
        print(f"\n{self.count('FAIL')} FAIL, {self.count('WARN')} WARN{tail}")

    def as_json(self) -> list[dict]:
        return [asdict(r) for r in self.results]
