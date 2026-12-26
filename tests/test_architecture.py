"""docs/architecture.html must not say anything that the code doesn't do."""

import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).parent.parent
PAGE = (ROOT / "docs" / "architecture.html").read_text("utf-8")
# how the names of Meko's tools begin
MEKO = ("conversation", "memory", "context", "knowledgebase", "artifact", "selflearning")


class Labels(HTMLParser):
    """Every text set in the typeface for code, with the place in the code that it names."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[tuple[str, str]] = []
        self.open: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if "data-code" in a or (tag == "text" and a.get("class") in ("cmd", "call")):
            self.open = a.get("data-code") or ""

    def handle_data(self, data: str) -> None:
        if self.open is not None:
            self.found.append((data, self.open))
            self.open = None


def labels() -> list[tuple[str, str]]:
    reader = Labels()
    reader.feed(PAGE)
    return reader.found


def test_every_label_is_in_the_file_it_names() -> None:
    assert len(labels()) > 40
    for label, place in labels():
        file, _, text = place.partition("|")
        assert text, f"{label} names no place in the code"
        assert text in (ROOT / file).read_text("utf-8"), f"{label}: {text} is not in {file}"
        if re.fullmatch(r"[a-z]+_[a-z_]+", label):
            assert text == f'"{label}"'


def test_no_call_to_meko_is_missing() -> None:
    code = "".join(f.read_text("utf-8") for f in sorted((ROOT / "src" / "shrug").glob("*.py")))
    shown = {label for label, _ in labels()}
    tools = {t for t in re.findall(r'"([a-z]+_[a-z_]+)"', code) if t.split("_")[0] in MEKO}
    tools -= {"conversation_id", "artifact_id"}
    assert len(tools) > 12
    assert tools <= shown
    lists = set(
        re.findall(r"/(?:conversations|artifacts|promoted-memories|knowledge-bases/documents)\b", code)
    )
    assert len(lists) == 4
    for path in lists:
        assert f"GET …{path}" in shown
    assert '"DELETE", f"/promoted-memories/' in code
    assert "DELETE …/promoted-memories/{id}" in shown


def test_the_steps_struck_out_are_those_that_stop_in_the_log() -> None:
    log = (ROOT / "evidence" / "p2b" / "without-meko.log").read_text("utf-8")
    works, stops, new = (
        dict(re.findall(r"^\$ shrug (\w+).*\nexit (\d+)", part, re.M)) for part in log.split("\n# ")[-3:]
    )
    assert works == {"run": "1"} | dict.fromkeys(
        ("wave", "collect", "check", "recheck", "excuse", "why"), "0"
    )
    assert stops == {"send": "0"} | dict.fromkeys(
        ("pool", "prove", "approve", "share", "gaps", "rebuild", "retire", "ask"), "7"
    )
    assert new == {"run": "1", "check": "7", "excuse": "3"}
    struck = re.findall(r'data-stops="(\w+)"', PAGE)
    assert struck == ["pool", "prove", "approve", "check"]
    assert all((stops | {"check": new["check"]})[command] == "7" for command in struck)
    assert "you are on your own for this run" in log
