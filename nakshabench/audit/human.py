"""Build and score a self-contained human benchmark audit."""
from collections import defaultdict
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from nakshabench.evaluate.parser import parse_answer
from nakshabench.evaluate.runner import dataset_file
from nakshabench.io import read_json, read_jsonl, write_json
from nakshabench.schemas import Task

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>NakshaBench Human Audit</title>
<style>
:root{color:#26352d;background:#f4efe1;font-family:system-ui,sans-serif}
*{box-sizing:border-box}
body{margin:0}
header{border-bottom:1px solid #d8cfbc;background:#fcf8ec}
header div,main{max-width:1350px;margin:auto;padding:22px clamp(16px,4vw,56px)}
header div{display:flex;justify-content:space-between;gap:16px;align-items:center}
h1{font-family:Georgia,serif;font-weight:normal;margin:0;font-size:clamp(1.7rem,4vw,2.6rem)}
h2{font-family:Georgia,serif;font-size:1.55rem;font-weight:normal;margin:0 0 18px}
p{line-height:1.55}
main{display:grid;grid-template-columns:minmax(0,1fr) minmax(275px,.52fr);gap:24px;align-items:start}
figure{margin:0;background:#fcf8ec;border:1px solid #d8cfbc}
img{display:block;width:100%;height:auto;aspect-ratio:1}
section{background:#fffaf0;border:1px solid #d8cfbc;padding:clamp(16px,3vw,28px)}
small{color:#536052}
label{display:block;font-size:.88rem;font-weight:600;margin:21px 0 6px}
input{width:100%;background:#fffdf7;border:1px solid #746f58;padding:.75rem;font:inherit;color:inherit}
button{font:inherit;cursor:pointer;color:#21372b;background:#faf5e7;border:1px solid #928b72;padding:.65rem .9rem}
button:focus-visible,input:focus-visible{outline:3px solid #b65d3d;outline-offset:3px}
button:disabled{opacity:.42;cursor:default}
nav{display:flex;justify-content:space-between;gap:10px;margin:16px 0}
#export{width:100%;background:#285340;color:#fffaf0;border-color:#285340}
#counter{white-space:nowrap;font-variant-numeric:tabular-nums;color:#4c594e}
@media(max-width:760px){main{grid-template-columns:1fr}section{grid-row:1}}
</style>
</head>
<body>
<header><div><h1>NakshaBench Human Audit</h1><span id="counter" aria-live="polite"></span></div></header>
<main>
<figure><img id="map" alt="Synthetic cadastral map for the current question"></figure>
<section aria-labelledby="heading">
<h2 id="heading">Question <span id="number"></span></h2>
<p id="question"></p>
<label for="answer">Your answer</label>
<input id="answer" autocomplete="off" autocorrect="off" spellcheck="false">
<nav aria-label="Question navigation"><button id="previous">Previous</button><button id="next">Next</button></nav>
<p><small>Download the answers JSON after completing every question. Keep this tab open until you download it.</small></p>
<button id="export" disabled>Download answers JSON</button>
</section>
</main>
<script type="application/json" id="audit-data">__DATA__</script>
<script>
const data = JSON.parse(document.querySelector('#audit-data').textContent);
const find = id => document.getElementById(id);
let index = 0;
const answers = new Map();
function remember() {
  const value = find('answer').value.trim();
  const id = data.questions[index].task_id;
  if (value) answers.set(id, value);
  else answers.delete(id);
  find('counter').textContent = answers.size + ' / ' + data.questions.length + ' answered';
  find('export').disabled = answers.size !== data.questions.length;
}
function show() {
  const question = data.questions[index];
  find('number').textContent = index + 1;
  find('question').textContent = question.question;
  find('map').src = data.images[question.image_path];
  find('answer').value = answers.get(question.task_id) || '';
  find('previous').disabled = index === 0;
  find('next').disabled = index === data.questions.length - 1;
  remember();
}
find('answer').addEventListener('input', remember);
find('previous').onclick = () => { remember(); index -= 1; show(); };
find('next').onclick = () => { remember(); index += 1; show(); };
find('export').onclick = () => {
  remember();
  const payload = {version: 1, tasks_sha256: data.tasks_sha256,
    task_ids: data.questions.map(question => question.task_id),
    answers: Object.fromEntries(answers)};
  const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2) + '\\n'],
                                            {type: 'application/json'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'nakshabench-audit-answers.json';
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
};
show();
</script>
</body>
</html>
"""


def build_audit(tasks_path: Path, output: Path, n: int, seed: int) -> list[str]:
    tasks = [Task.model_validate(row) for row in read_jsonl(tasks_path)]
    if not 1 <= n <= len(tasks):
        raise ValueError(f"Audit size must be between 1 and {len(tasks)}")
    by_family: dict[str, list[Task]] = defaultdict(list)
    for task in tasks:
        by_family[task.family].append(task)
    rng = Random(seed ^ 0xA0D17)
    for members in by_family.values():
        rng.shuffle(members)
    sampled = []
    while len(sampled) < n:
        for members in by_family.values():
            if members and len(sampled) < n:
                sampled.append(members.pop())
    rng.shuffle(sampled)
    images = {path: "data:image/png;base64," +
              b64encode(dataset_file(tasks_path.parent, path).read_bytes()).decode("ascii")
              for path in dict.fromkeys(task.image_path for task in sampled)}
    payload = {
        "tasks_sha256": sha256(tasks_path.read_bytes()).hexdigest(),
        "images": images,
        "questions": [{"task_id": task.task_id, "image_path": task.image_path, "question": task.question}
                      for task in sampled],
    }
    encoded = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(PAGE.replace("__DATA__", encoded), encoding="utf-8", newline="\n")
    return [task.task_id for task in sampled]


def score_audit(answers_path: Path, tasks_path: Path, output: Path) -> dict:
    payload = read_json(answers_path)
    fingerprint = sha256(tasks_path.read_bytes()).hexdigest()
    if payload.get("version") != 1 or payload.get("tasks_sha256") != fingerprint:
        raise ValueError("Audit format or dataset version does not match")
    tasks = {row["task_id"]: Task.model_validate(row) for row in read_jsonl(tasks_path)}
    ids = payload["task_ids"]
    answers = payload["answers"]
    if not isinstance(ids, list) or not ids or len(ids) != len(set(ids)) or not set(ids) <= tasks.keys():
        raise ValueError("Audit contains missing, repeated or unknown task IDs")
    if not isinstance(answers, dict) or not answers.keys() <= set(ids):
        raise ValueError("Audit answers do not match the selected task IDs")
    details = []
    for task_id in ids:
        task = tasks[task_id]
        raw = answers.get(task_id)
        if raw is not None and not isinstance(raw, str):
            raise ValueError(f"Human answer must be text for {task_id}")
        answer = parse_answer(raw, task.answer_type) if raw else None
        details.append({"task_id": task_id, "answer": answer, "correct": answer == task.answer,
                        "parse_failure": bool(raw) and answer is None})
    answered = sum(bool(answer.strip()) for answer in answers.values() if isinstance(answer, str))
    correct = sum(item["correct"] for item in details)
    summary = {
        "status": "complete" if answered == len(details) else "partial",
        "tasks_sha256": fingerprint, "correct": correct, "total": len(details), "answered": answered,
        "accuracy": correct / len(details), "parse_failures": sum(item["parse_failure"] for item in details),
        "details": details,
    }
    write_json(output, summary)
    return summary
