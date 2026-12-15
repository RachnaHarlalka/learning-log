# Tests

Timed self-tests on what I've practised. One notebook per test: questions are shown as text, and I type answers in the cells right under them. Claude marks it afterwards.

Name files `test-NN-<topic>-<when>.ipynb`, e.g. `test-02-ddia-ch3.ipynb`.

## How to take a test

1. Open the test notebook in VS Code and pick any Python kernel (the `.venv` one is fine).
2. Close the exercise notebooks, notes and PDFs. No searching.
3. Run the **⏱ Start** cell. It prints the start time and the time it ends, and shows a countdown that turns orange at 10 minutes and red at 5.
4. Type each answer in the grey cell under its question. Don't run the answer cells.
5. When you're done, or when time is up, run the **🏁 Finish** cell, save with Cmd+S, and ask Claude to mark it.

## After marking

Claude fills in the **Marking** section at the end of the notebook:

- ✅ correct, 🟡 partly right, ❌ wrong, with what was missing
- the score and the time used
- the topics to practise again, which feed into the next test

## Making a new test

Write the questions as Markdown (one `### Q` section per question, separated by `---`, each followed by `**Your answer:**` and empty ```` ```python ```` or ```` ```text ```` blocks), then build the notebook:

```bash
python3 tools/make_test_notebook.py questions.md tests/test-02-ddia-ch3.ipynb 40   # 40 = minutes
```

## Tests

| # | File | Covers | Date | Score |
|---|---|---|---|---|
| 1 | [test-01-python-dec-mid-month.ipynb](test-01-python-dec-mid-month.ipynb) | Python: data handling, comprehensions, generators, decorators, caching | 15 Dec 2026 | 12.5 / 30 |
| 2 | [test-02-python-weak-topics.ipynb](test-02-python-weak-topics.ipynb) | Python: duplicate keys, single-use generators, decorator order and state, `.get()` and `extend`, choosing a cache | 15 Dec 2026 | 19 / 28 |
