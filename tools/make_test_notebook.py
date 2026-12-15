"""Turn a tests/*.md test into an interactive notebook: questions as rendered text,
answers in always-editable code cells, a timer cell at the top and a finish cell at the end."""
import json, re, sys

src, dst, minutes = sys.argv[1], sys.argv[2], int(sys.argv[3])
text = open(src, encoding="utf-8").read()


def md(s):
    return {"cell_type": "markdown", "metadata": {}, "source": s.strip("\n").splitlines(keepends=True)}


def code(s):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": s.strip("\n").splitlines(keepends=True)}


sections = text.split("\n---\n")
header, questions = sections[0], sections[1:]

# Header: drop the "Started/Finished" rows (the timer cells record them) and rewrite the how-to.
header = re.sub(r"\| Started at \| \|\n\| Finished at \| \|\n", "", header)
header = header.replace("No notes, notebooks, PDF, running code or searching",
                        "No notes, other notebooks, PDFs or searching. Run only the ⏱ Start and 🏁 Finish cells")
header = re.sub(r"\*\*How to answer:\*\*.*", (
    "**How to take it**\n"
    "1. Run the **⏱ Start** cell below. It records the start time and shows a countdown.\n"
    "2. Type each answer in the grey cell under its question. Code goes in as code; written answers go after the `#`.\n"
    "   Don't run the answer cells: write it as you would on an interview whiteboard.\n"
    "3. When you finish, or when time is up, run the **🏁 Finish** cell at the bottom, save (Cmd+S) and tell Claude."
), header, flags=re.S)

cells = [md(header)]
cells.append(md("## ⏱ Start"))
cells.append(code(f"""# ⏱ Run this cell to start the test.
import datetime, time
from IPython.display import HTML, display

TEST_MINUTES = {minutes}
test_start = datetime.datetime.now()
test_end = test_start + datetime.timedelta(minutes=TEST_MINUTES)
print(f"Started at {{test_start:%H:%M}}. Time is up at {{test_end:%H:%M}} ({{TEST_MINUTES}} minutes).")

display(HTML(f'''
<div id="tw-timer" style="font: 600 28px system-ui; padding: 8px 14px; border-radius: 8px;
     display: inline-block; background: #e8f5e9; color: #1b5e20;">--:--</div>
<script>
  const end = {{int(test_end.timestamp() * 1000)}};
  const box = document.getElementById("tw-timer");
  const tick = () => {{{{
    const left = Math.max(0, Math.round((end - Date.now()) / 1000));
    const m = String(Math.floor(left / 60)).padStart(2, "0"), s = String(left % 60).padStart(2, "0");
    box.textContent = left ? `${{{{m}}}}:${{{{s}}}} left` : "Time is up: run the Finish cell";
    if (left <= 300) {{{{ box.style.background = "#ffebee"; box.style.color = "#b71c1c"; }}}}
    else if (left <= 600) {{{{ box.style.background = "#fff8e1"; box.style.color = "#e65100"; }}}}
    if (left) setTimeout(tick, 1000);
  }}}};
  tick();
</script>
'''))"""))

marking = None
for sec in questions:
    sec = sec.strip("\n")
    if sec.startswith("## Marking"):
        marking = sec
        continue
    if "**Your answer:**" not in sec:
        cells.append(md(sec))
        continue
    question, answer = sec.split("**Your answer:**", 1)
    cells.append(md(question))
    for lang, body in re.findall(r"```(\w+)\n(.*?)```", answer, flags=re.S):
        body = body.strip("\n")
        if lang == "python":
            cells.append(code(body + "\n" if body else "# ✏️ write your code here\n"))
        else:
            labels = [l for l in body.splitlines() if l.strip()]
            if labels:
                lines = []
                for l in labels:
                    lines += [f"# {l}", "# ", ""]
                cells.append(code("# ✏️ Your answer (write after each #)\n\n" + "\n".join(lines)))
            else:
                cells.append(code("# ✏️ Your answer (write after the #, add more # lines as needed)\n# \n"))

cells.append(md("## 🏁 Finish"))
cells.append(code("""# 🏁 Run this cell when you are done (or when time is up), then save with Cmd+S.
import datetime
finished = datetime.datetime.now()
try:
    used = finished - test_start
    print(f"Started {test_start:%H:%M}, finished {finished:%H:%M}. "
          f"Time used: {int(used.total_seconds() // 60)} min (allowed {TEST_MINUTES}).")
except NameError:
    print(f"Finished at {finished:%H:%M}. (The Start cell wasn't run in this session, so time used is unknown.)")"""))
cells.append(md(marking or "## Marking\n\n*Claude fills this in after you finish.*"))

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
for i, c in enumerate(nb["cells"]):
    c["id"] = f"cell-{i:02d}"
with open(dst, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=1, ensure_ascii=False)
    f.write("\n")
print(f"{len(cells)} cells")
