from hashlib import sha256
import json
from pathlib import Path
import re

from nakshabench.audit.human import build_audit, score_audit
from nakshabench.io import write_json, write_jsonl
from nakshabench.schemas import Knobs, Task


def test_self_contained_audit_and_score(tmp_path: Path) -> None:
    tasks_path = tmp_path / "tasks.jsonl"
    task = Task(task_id="fixture", map_id="fixture", family="label_symbol", image_path="map.png",
                scene_path="map.json", question="Which number? <test>", answer_type="plot_id",
                answer=47, knobs=Knobs(plot_count_tier="easy", label_px_tier="large", script="latin",
                                      rotation="none", degradation=0), difficulty_score=0.,
                generator_version="1.0", seed=1)
    (tmp_path / "map.png").write_bytes(b"fixture")
    write_jsonl(tasks_path, [task])
    audit_html = tmp_path / "audit.html"
    assert build_audit(tasks_path, audit_html, 1, 5) == ["fixture"]
    text = audit_html.read_text(encoding="utf-8")
    data = json.loads(re.search(r'id="audit-data">(.*?)</script>', text)[1])
    assert data["questions"] == [{"task_id": "fixture", "image_path": "map.png", "question": "Which number? <test>"}]
    assert data["images"]["map.png"].startswith("data:image/png;base64,")
    answers = tmp_path / "answers.json"
    write_json(answers, {"version": 1, "tasks_sha256": sha256(tasks_path.read_bytes()).hexdigest(),
                         "task_ids": ["fixture"], "answers": {"fixture": "४७"}})
    scored = score_audit(answers, tasks_path, tmp_path / "scored.json")
    assert scored["status"] == "complete"
    assert scored["accuracy"] == 1
