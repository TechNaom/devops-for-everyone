"""Builds the written exams and the roadmap page. Run it again after a change:   python tools/exams.py

In:  tools/exams.json, docs/curriculum/CURRICULUM_MAP.md
Out: assessments/written-exams/week-NN-exam.html and .md, assessments/answer-keys/week-NN/week-NN-exam-answers.md,
     docs/curriculum/index.html
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = "Forty points, about 60 minutes. Write your own answer first, on paper or in a file. Then open the answer and give yourself points. From 28 points on you can go to the next week. Below that, read once more the sessions where you lost points."
POINTS = {"shorts": 4, "sits": 7, "task": 6}


def soft(text: str) -> str:
    return re.sub(r"\*(\w[^*]*)\*", r"<em>\1</em>", text)


def md(text: str) -> str:
    return html.unescape(re.sub(r"</?code>", "`", text))


def page(title: str, about: str, body: str) -> str:
    """The frame of every page, taken from a lesson, so that it never looks different."""
    lesson = next(ROOT.glob("chapters/session-1-1-*/quiz.html")).read_text(encoding="utf-8")
    head, rest = lesson.split('<main class="page">')
    foot = rest[rest.index("</main>"):].replace('<script src="../../assets/quiz-engine.js"></script>\n', "")
    head = re.sub(r"<title>[^<]*", f"<title>{title} — DevOps for Everyone", head)
    head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m[1] + about, head)
    head = re.sub(r'data-active-chapter="[^"]*"', 'data-active-chapter=""', head)
    return f'{head}<main class="page">\n{body}\n{foot}'


def answer(items: list[str], points: int) -> str:
    rows = "\n".join(f"        <li>{soft(i)}</li>" for i in items)
    return f'''    <details class="go-deeper">
      <summary>Show the answer ({points} points)</summary>
      <ul>
{rows}
      </ul>
    </details>'''


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def exam(n: int, w: dict) -> None:
    title = html.escape(w["title"], quote=False)
    name = f"week-{n:02}"
    lesson = next(ROOT.glob(f"chapters/session-{n}-6-*")).name
    card = lambda head, text, items, points: f'''  <div class="task-card">
    <h3>{head}</h3>
{text}
{answer(items, points)}
  </div>'''
    short = [card(f'<span class="task-num">{i}</span> {soft(q)}', "", a, 4) for i, (q, a) in enumerate(w["shorts"], 1)]
    sits = [card(f'<span class="task-num">{i}</span> {soft(ask)}', f"    <p>{soft(story)}</p>", a, 7) for i, (story, ask, a) in enumerate(w["sits"], 6)]
    task, good = w["task"]
    nxt = f'<a href="week-{n + 1:02}-exam.html">Week {n + 1} exam &rarr;</a>' if n < 13 else '<a href="../../index.html">All sessions &rarr;</a>'
    body = f'''
  <p><a href="../../index.html">&larr; Back to all sessions</a></p>

  <div class="page-meta">
    <span class="chapter-badge">Week {n} &middot; Written exam</span>
    <span class="reading-time">about 60 min</span>
  </div>
  <h1>Week {n} Exam: {title}</h1>
  <p>{RULES}</p>

  <h2>Part A: Five short questions</h2>
  <p>4 points each, 20 together. One question for each of the sessions {n}.1 to {n}.5, in that order.</p>
{chr(10).join(short)}

  <h2>Part B: Two situations</h2>
  <p>7 points each, 14 together. Give reasons. The reason counts more than the word.</p>
{chr(10).join(sits)}

  <h2>Part C: Make something</h2>
  <p>6 points.</p>
{card('<span class="task-num">8</span> ' + soft(task), "", good, 6)}

  <div class="chapter-nav">
    <a href="../../chapters/{lesson}/interview-questions.html">&larr; Interview questions of week {n}</a>
    {nxt}
  </div>
'''
    write(ROOT / f"assessments/written-exams/{name}-exam.html", page(f"Week {n} Exam", f"Written exam for week {n}, {html.escape(w['title'])}: five short questions, two situations and one task, with answers and points.", body))
    a, b = [f"# Week {n} Written Exam: {w['title']}", "", RULES, "", f"Answers: [`{name}-exam-answers.md`](../answer-keys/{name}/{name}-exam-answers.md) · [Web page]({name}-exam.html)", "", "## Part A: Five short questions (4 points each)", ""], [f"# Week {n} Written Exam: Answers", "", f"Questions: [`{name}-exam.md`](../../written-exams/{name}-exam.md)", ""]
    line = lambda items: [f"- {md(x)}" for x in items] + [""]
    for i, (q, x) in enumerate(w["shorts"], 1):
        a += [f"**{i}.** {md(q)}", ""]
        b += [f"**{i}.** ({POINTS['shorts']} points)", ""] + line(x)
    a += ["## Part B: Two situations (7 points each)", ""]
    for i, (story, ask, x) in enumerate(w["sits"], 6):
        a += [f"**{i}.** {md(story)}", "", f"*{md(ask).replace('*', '')}*", ""]
        b += [f"**{i}.** ({POINTS['sits']} points)", ""] + line(x)
    a += ["## Part C: Make something (6 points)", "", f"**8.** {md(task)}", ""]
    b += [f"**8.** ({POINTS['task']} points)", ""] + line(good)
    write(ROOT / f"assessments/written-exams/{name}-exam.md", "\n".join(a))
    write(ROOT / f"assessments/answer-keys/{name}/{name}-exam-answers.md", "\n".join(b))


def roadmap() -> None:
    text = (ROOT / "docs/curriculum/CURRICULUM_MAP.md").read_text(encoding="utf-8")
    weeks = re.findall(r"^## Week (\d+) — ([^\n]+)\n(.*?)(?=^## |^---$|\Z)", text, re.S | re.M)
    esc = lambda x: re.sub(r"`([^`]+)`", r"<code>\1</code>", re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(x.strip(), quote=False)))
    parts = []
    for n, title, body in weeks:
        rows = re.findall(r"^\| (\d+)\.(\d+) \| ([^|]+) \| ([^|]+) \|", body, re.M)
        items = "\n".join(f'    <li><a href="../../{next(ROOT.glob(f"chapters/session-{a}-{b}-*")).relative_to(ROOT).as_posix()}/lesson.html"><strong>{a}.{b} {esc(t)}</strong></a><br>{esc(core)}</li>' for a, b, t, core in rows)
        parts.append(f'  <h2 id="week-{n}">Week {n}: {esc(title)}</h2>\n  <ul>\n{items}\n    <li><a href="../../assessments/written-exams/week-{int(n):02}-exam.html"><strong>Written exam of week {n}</strong></a></li>\n  </ul>')
        if len(rows) != 6:
            raise ValueError(f"week {n} has {len(rows)} sessions in the map")
    if len(weeks) != 13:
        raise ValueError(f"{len(weeks)} weeks in the map")
    toc = "\n".join(f'    <a href="#week-{n}">{n}. {esc(t)}</a>' for n, t, _ in weeks)
    body = f'''
  <p><a href="../../index.html">&larr; Back to all sessions</a></p>

  <h1>The full roadmap</h1>
  <p>
    13 weeks, 78 sessions. Every session has a lesson, a quiz, exercises and interview questions, and most have a project.
    Each week ends with a build day and a written exam.
  </p>

  <nav class="page-toc" aria-label="On this page">
    <span class="toc-label">Weeks</span>
{toc}
  </nav>

{chr(10).join(parts)}

  <p>The same map as text: <a href="CURRICULUM_MAP.md">CURRICULUM_MAP.md</a></p>
'''
    write(ROOT / "docs/curriculum/index.html", page("The full roadmap", "All 13 weeks and 78 sessions of DevOps for Everyone, with one line about each session.", body))


if __name__ == "__main__":
    data = json.loads((ROOT / "tools/exams.json").read_text(encoding="utf-8"))
    for number, week in data.items():
        exam(int(number), week)
    roadmap()
    print(len(data), "exams and the roadmap")
