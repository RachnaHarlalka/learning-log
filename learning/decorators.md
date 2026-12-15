# Decorators: from first principles to interview level (Python)

> **Scope:** functions as values, closures, writing decorators, the `@` shortcut, **read time vs call time**, `functools.wraps`, decorators with arguments, where to keep state, stacking decorators, common mistakes, real-world decorators. Not covered: class decorators and decorators written as classes.
> **Source:** written from general knowledge, built around your mistakes in [Test 1](../tests/test-01-python-dec-mid-month.ipynb) (Q4, Q5) and [Test 2](../tests/test-02-python-weak-topics.ipynb) (Q3, Q4). Every code output below was checked by running it.

**TL;DR**
- A **decorator** is a function that takes a function and returns a new function (the **wrapper**) that adds extra behaviour around the original.
- `@deco` above `def f` is just shorthand for **`f = deco(f)`**. With arguments, `@deco(x)` means **`f = deco(x)(f)`**.
- There are two moments. **Read time:** when Python reaches the `def` and runs the decorator **once**. **Call time:** every later `f(...)` runs only the **wrapper**.
- Inside the wrapper, `func` is always the **original** function. The wrapper must `return func(...)`'s result and should use `@functools.wraps(func)`.
- State: a **local variable** inside `wrapper` belongs to **one call**. An attribute on `wrapper` (or a `nonlocal` variable) belongs to **every call**, for the program's whole life.

## Contents
<!-- toc -->
- [1. Functions are values](#1-functions-are-values)
- [2. Inner functions and closures](#2-inner-functions-and-closures)
- [3. A decorator by hand (no @ yet)](#3-a-decorator-by-hand-no--yet)
- [4. The @ shortcut](#4-the--shortcut)
- [5. Read time vs call time (the key idea)](#5-read-time-vs-call-time-the-key-idea)
- [6. Writing a correct wrapper: args, kwargs and return](#6-writing-a-correct-wrapper-args-kwargs-and-return)
- [7. functools.wraps: keep the original's name](#7-functoolswraps-keep-the-originals-name)
- [8. Decorators with arguments: three levels](#8-decorators-with-arguments-three-levels)
- [9. Where to keep state: per call or across all calls](#9-where-to-keep-state-per-call-or-across-all-calls)
- [10. Stacking decorators](#10-stacking-decorators)
- [11. Common mistakes (most of them from your own tests)](#11-common-mistakes-most-of-them-from-your-own-tests)
- [12. Decorators you'll meet in real code](#12-decorators-youll-meet-in-real-code)
- [13. Summary](#13-summary)
- [14. Key terms](#14-key-terms)
- [15. How this connects](#15-how-this-connects)
- [Self-check](#self-check)
- [My additions](#my-additions)
<!-- /toc -->

---

## 1. Functions are values

**In one line:** in Python, a function is an object like a number or a list, so you can store it in a variable, pass it to another function, and return it from a function.

```python
def greet(name):
    return f"hi {name}"

say = greet              # no brackets: the function itself, not a call
print(say("asha"))       # hi asha

def run_twice(func, arg):
    return [func(arg), func(arg)]

print(run_twice(greet, "ben"))   # ['hi ben', 'hi ben']
```

- `greet` (no brackets) is **the function object**.
- `greet("asha")` (with brackets) **calls** it and gives back its result.

> **Pitfall:** mixing these up is the root of most decorator confusion. A decorator receives `greet`, the function itself, not `greet()`, its result.

## 2. Inner functions and closures

**In one line:** a function can be defined inside another function, and the inner one **remembers** the outer function's variables even after the outer function has finished. That memory is called a **closure**.

```python
def make_greeter(greeting):
    def greeter(name):              # inner function
        return f"{greeting} {name}"  # uses the outer variable
    return greeter                  # return the function, don't call it

hello = make_greeter("hello")
namaste = make_greeter("namaste")
print(hello("asha"))     # hello asha
print(namaste("ben"))    # namaste ben
```

- `make_greeter("hello")` has **finished running**, yet `hello` still remembers `greeting = "hello"`.
- Each call to `make_greeter` creates a **new** inner function with its **own** remembered value. That's why `hello` and `namaste` don't interfere.

Decorators are built entirely from these two ideas: **pass a function in, return an inner function that remembers it.**

## 3. A decorator by hand (no `@` yet)

**In one line:** a decorator takes a function, builds a wrapper function around it, and returns the wrapper.

```python
def shout(func):                        # takes the original function
    def wrapper(name):                  # the new function
        result = func(name)             # call the original
        return result.upper()           # add behaviour, return the result
    return wrapper                      # hand back the new function

def greet(name):
    return f"hi {name}"

greet = shout(greet)    # replace greet with the wrapped version
print(greet("asha"))    # HI ASHA
```

Look closely at `greet = shout(greet)`:
1. The right side runs first: `shout` receives the **original** `greet` and stores it as `func`.
2. `shout` returns `wrapper`.
3. The name `greet` now points to **`wrapper`**. The original is still alive, remembered inside `wrapper` as `func`.

**Figure 1:** what the name `greet` points to, before and after decorating
```mermaid
flowchart LR
  subgraph before["Before"]
    n1([greet]) --> o1[original greet]
  end
  subgraph after["After greet = shout(greet)"]
    n2([greet]) --> w[wrapper]
    w -->|func| o2[original greet]
  end
```
After decorating, calling `greet` reaches `wrapper` first. `wrapper` reaches the original through `func`, the closure from section 2.

## 4. The `@` shortcut

**In one line:** `@shout` on the line above `def greet` means exactly `greet = shout(greet)`, run straight after the function is defined.

```python
@shout
def greet(name):
    return f"hi {name}"

# is identical to:
def greet(name):
    return f"hi {name}"
greet = shout(greet)
```

Whenever a decorator confuses you, **rewrite the `@` line as the assignment**. Every question about decorator order can be answered from that one line.

| You write | Python does |
|---|---|
| `@deco` above `def f` | `f = deco(f)` |
| `@deco(3)` above `def f` | `f = deco(3)(f)` |
| `@a` then `@b` above `def f` | `f = a(b(f))` |

## 5. Read time vs call time (the key idea)

**In one line:** the decorator itself runs **once**, when Python reads the `def`. After that, every call runs **only the wrapper**.

| Moment | When it happens | What runs | How many times |
|---|---|---|---|
| **Read time** (also called decoration or import time) | When Python reaches the `@` line + `def`, top to bottom like any other line | The decorator (`shout(greet)`) | **Once** |
| **Call time** | Every time someone writes `greet(...)` | `wrapper` only, which then calls the original | **Every call** |

Here is the example from Test 2 Q3, with the answer traced step by step:

```python
def announce(msg):
    print("A: announce got", msg)
    def decorator(func):
        print("B: decorating", func.__name__)
        def wrapper(*args, **kwargs):
            print("C: calling", func.__name__)
            return func(*args, **kwargs)
        return wrapper
    return decorator


@announce("hi")
def add(a, b):
    print("D: adding")
    return a + b


print("--- before calls ---")
add(1, 2)
add(3, 4)
```

**Output:**
```text
A: announce got hi
B: decorating add
--- before calls ---
C: calling add
D: adding
C: calling add
D: adding
```

**Why, line by line.** Python runs the file from top to bottom:

1. `def announce(...)`: this only **defines** `announce`. Nothing inside it runs yet, so nothing prints.
2. It reaches `@announce("hi")` + `def add`. This means `add = announce("hi")(add)`, and that runs **now**:
   - `announce("hi")` runs → prints **A** → returns `decorator`
   - `decorator(add)` runs → prints **B** (`func.__name__` is `"add"`) → returns `wrapper`
   - the name `add` now points to `wrapper`
3. `print("--- before calls ---")` → prints the separator. It comes **after A and B**, because the decorating happened at step 2, earlier in the file.
4. `add(1, 2)` → this is really `wrapper(1, 2)` → prints **C** → calls the original `add` → prints **D**
5. `add(3, 4)` → same again: **C**, then **D**. A and B do **not** print again, because the decorator ran only once.

**Figure 2:** the same program on a timeline
```mermaid
sequenceDiagram
  participant P as Python file
  participant An as announce
  participant De as decorator
  participant Wr as wrapper
  participant Ad as original add
  Note over P,Ad: Read time, once
  P->>An: announce("hi") prints A
  An-->>P: decorator
  P->>De: decorator(add) prints B
  De-->>P: wrapper, now named add
  Note over P,Ad: Call time, every add(...)
  P->>Wr: add(1, 2) prints C
  Wr->>Ad: func(1, 2) prints D
  Ad-->>Wr: 3
  Wr-->>P: 3
```
The top half happens once, while the file is being read. The bottom half repeats for every call. `announce` and `decorator` never appear in the bottom half.

**Why C prints `add`, not `wrapper`.** Inside `wrapper`, `func` is the function that was passed into `decorator`, and that was the **original** `add`. Its `__name__` is `"add"`. (`wrapper.__name__` would be `"wrapper"`, but the code asks for `func.__name__`.)

> **Pitfall:** "the decorator runs every time the function is called". It doesn't: the **wrapper** does. The decorator ran once, at read time, to *build* the wrapper. Your Test 1 Q5 answer ("retry runs first every time and checks the counter") mixed these two up.

## 6. Writing a correct wrapper: `*args`, `**kwargs` and `return`

**In one line:** a general-purpose wrapper accepts any arguments, passes them all to the original, and **returns the original's result**.

```python
def log_calls(func):
    def wrapper(*args, **kwargs):          # accept anything
        print(f"calling {func.__name__} with {args} {kwargs}")
        result = func(*args, **kwargs)     # pass everything on
        return result                      # give the result back!
    return wrapper

@log_calls
def add(a, b):
    return a + b

print(add(2, b=3))
# calling add with (2,) {'b': 3}
# 5
```

- `*args` collects positional arguments into a **tuple**: `(2,)`.
- `**kwargs` collects keyword arguments into a **dict**: `{'b': 3}`.
- `func(*args, **kwargs)` unpacks them back out, so the original gets exactly what the caller sent.

> **Pitfall:** forgetting `return result`. The wrapper then returns `None`, so every decorated function suddenly returns `None`. This was Test 1 Q4.

## 7. `functools.wraps`: keep the original's name

**In one line:** `@functools.wraps(func)` copies the original function's name, docstring and other details onto the wrapper, so the decorated function still looks like itself.

```python
import functools

def plain(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

def careful(func):
    @functools.wraps(func)              # on the wrapper, right above def wrapper
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

@plain
def report():
    """Build the report."""

@careful
def summary():
    """Build the summary."""

print(report.__name__, report.__doc__)     # wrapper None
print(summary.__name__, summary.__doc__)   # summary Build the summary.
```

Why it matters: logs, error trackers, debuggers and FastAPI all read `__name__` and `__doc__`. Without `wraps`, every decorated function shows up as `"wrapper"`.

> **Pitfall:** writing `functools.wraps(func)` **without the `@`** on its own line. That line builds a decorator and throws it away, so nothing happens. This was in your first draft of Test 2 Q4.

## 8. Decorators with arguments: three levels

**In one line:** when a decorator needs a setting, like `@retry(3)`, you add one more outer function whose only job is to take that setting and return the actual decorator.

```python
import functools

def retry(times):                          # level 1: takes the setting
    def decorator(func):                   # level 2: takes the function
        @functools.wraps(func)
        def wrapper(*args, **kwargs):      # level 3: runs on every call
            last_error = None
            for attempt in range(times):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_error = e
            raise last_error
        return wrapper
    return decorator


@retry(3)
def fetch_prices():
    ...
```

Rewrite the `@` line: `fetch_prices = retry(3)(fetch_prices)`. Read it **inside out**:

| Step | Code | Runs at | Returns |
|---|---|---|---|
| 1 | `retry(3)` | Read time, once | `decorator` (remembers `times = 3`) |
| 2 | `decorator(fetch_prices)` | Read time, once | `wrapper` (remembers `times` and `func`) |
| 3 | `fetch_prices = wrapper` | Read time, once | — |
| 4 | `fetch_prices()` | Call time, every call | whatever the loop returns |

**Figure 3:** how each level is created by the one above it
```mermaid
flowchart LR
  r["retry(3)"] -->|returns| d[decorator]
  d -->|"decorator(fetch_prices)"| w[wrapper]
  w -->|on every call| f[original fetch_prices]
```
`retry` and `decorator` each run once and disappear from the picture. Only `wrapper` is left behind, and it remembers both the setting (`times`) and the function (`func`).

**Why three levels?** `@` always calls what follows it with **one argument: the function**. `@count_calls` works because `count_calls(func)` already takes the function. `@retry(3)` first runs `retry(3)`, and *its result* must be something that takes the function. So `retry` has to return a decorator: that's the extra level.

> **Pitfall:** `@retry` without brackets on a three-level decorator. Python then runs `retry(fetch_prices)`, so `times` becomes the function, and the code breaks later in a confusing way.

## 9. Where to keep state: per call or across all calls

**In one line:** ask whether the value belongs to **one call** or to **the function's whole life**. That decides where it goes.

| Where the value lives | Created | Lifetime | Use it for | Example |
|---|---|---|---|---|
| **Local variable** inside `wrapper` | Fresh on **every call** | Ends when that call ends | Things about *this* call | `retry`'s attempt counter |
| **Attribute on `wrapper`** (`wrapper.calls`) | Once, at read time | As long as the program runs; readable from outside | Totals across calls that others need to see | `count_calls` → `greet.calls` |
| **`nonlocal` closure variable** | Once, at read time | As long as the program runs; hidden inside | Totals across calls that stay private | a private counter |

```python
# Across all calls, hidden: nonlocal
def count_calls(func):
    count = 0                          # created once, at read time
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        nonlocal count                 # "use the outer count, don't make a new local"
        count += 1
        print(f"call #{count}")
        return func(*args, **kwargs)
    return wrapper
```

Without `nonlocal`, `count += 1` makes Python treat `count` as a brand-new local variable, and you get `UnboundLocalError`. That's the error you hit on your first `count_calls` attempt.

**Your three exercises compared:**

| Decorator | The value | Per call or all calls? | Right place |
|---|---|---|---|
| `retry(times)` | attempts used so far | **Per call**: each call gets fresh attempts | local variable |
| `limit_calls(n)` | calls made so far | **All calls**: the limit is for the program's life | attribute on `wrapper` (or `nonlocal`) |
| `call_once` | "has it run?" + the saved result | **All calls** | attributes on `wrapper` |

> **Pitfall:** storing per-call state on `wrapper`. Your Exercise 6 `retry` kept `wrapper.retry` and then needed resets on every path. One missed reset, and the next call started with its retries already used up. If two threads called it at once, they'd share one counter.

## 10. Stacking decorators

**In one line:** decorators stack **bottom-up when applied** (read time), so the **top** one's wrapper runs **first** when called.

```python
@bold
@italic
def hello():
    print("hello")
# means: hello = bold(italic(hello))
```

Each decorator prints `"decorating with ..."` at read time, and its wrapper prints `before`/`after` around the call. Checked output:

```text
decorating with italic        <- read time: the inner (bottom) one is applied first
decorating with bold
--- calling ---
bold: before                  <- call time: the outer (top) wrapper runs first
italic: before
hello
italic: after
bold: after
```

**Figure 4:** a call travelling through two stacked wrappers
```mermaid
flowchart LR
  c([caller]) --> b[bold wrapper]
  b --> i[italic wrapper]
  i --> h[original hello]
```
Like layers of an onion: the call goes in through the outer layer first, and the result comes back out through it last.

Why the order matters in real code: `@app.get("/users")` above `@login_required` means the route registers the *protected* version. The other way round, the route would register the unprotected function.

## 11. Common mistakes (most of them from your own tests)

| Mistake | What goes wrong | Fix | Where you hit it |
|---|---|---|---|
| No `return` in the wrapper | Decorated function returns `None` | `return func(*args, **kwargs)` | Test 1 Q4 |
| No `@functools.wraps(func)` | Name becomes `"wrapper"`, docstring lost | Add it above `def wrapper` | Test 1 Q4, Ex 6 |
| `functools.wraps(func)` without `@` | Does nothing | Put `@` in front | Test 2 Q4 draft |
| Thinking the decorator runs on every call | Wrong output order, wrong design | Only the wrapper runs per call | Test 1 Q5, Test 2 Q3 |
| `count += 1` on an outer variable | `UnboundLocalError` | `nonlocal count`, or an attribute on `wrapper` | `count_calls` first try |
| Setting `wrapper.x = 0` **above** `def wrapper` | `NameError`: `wrapper` doesn't exist yet | Set it after `def wrapper`, before `return wrapper` | Test 2 Q4 draft |
| Per-call state stored on `wrapper` | Leaks between calls, needs resets | Use a local variable | Ex 6 `retry` |
| Calling `func` but not using its result for the check (`if func(...)`) | Counts only truthy results | Count first, then call | `count_calls` first try |

## 12. Decorators you'll meet in real code

| Decorator | What it does | Kind |
|---|---|---|
| `@functools.cache` / `@functools.lru_cache(maxsize=128)` | Remembers results by arguments | Plain / with arguments |
| `@property` | Lets a method be read like an attribute: `user.full_name` | Plain (on methods) |
| `@staticmethod`, `@classmethod` | Methods that don't need `self` / get the class instead | Plain (on methods) |
| `@dataclass` | Writes `__init__`, `__repr__`, `__eq__` for a class | Class decorator |
| `@app.get("/users")` (FastAPI) | Registers the function as a route at read time | With arguments |
| `@pytest.fixture`, `@pytest.mark.parametrize(...)` | Test setup and running one test with many inputs | Plain / with arguments |

FastAPI's `@app.get(...)` is a good example of read time doing real work: the route table is filled in while your module is being imported, before any request arrives.

## 13. Summary

1. Functions are values: they can be passed in and returned. Inner functions remember outer variables (closures).
2. A decorator takes a function and returns a wrapper around it.
3. `@deco` means `f = deco(f)`. `@deco(x)` means `f = deco(x)(f)`. When in doubt, rewrite the `@` as the assignment.
4. **Read time:** the decorator runs once. **Call time:** only the wrapper runs, every call. Inside the wrapper, `func` is the original function.
5. A correct wrapper takes `*args, **kwargs`, returns the result, and uses `@functools.wraps(func)`.
6. Decorators with arguments need three levels: setting → decorator → wrapper.
7. State: local variable = one call. Attribute on `wrapper` or `nonlocal` = all calls.
8. Stacked decorators are applied bottom-up and run top-down.

## 14. Key terms

| Term | One-line meaning |
|---|---|
| **First-class function** | A function that can be stored, passed and returned like any other value |
| **Closure** | An inner function that remembers variables from the function it was created in |
| **Decorator** | A function that takes a function and returns a new function with extra behaviour |
| **Wrapper** | The new inner function the decorator returns; it runs on every call |
| **Read time** (decoration time) | The moment Python reads the `@` + `def` and runs the decorator, once |
| **Call time** | Each time the decorated function is called; only the wrapper runs |
| **Decorator factory** | The outer function that takes a setting and returns a decorator: `retry(3)` |
| **`nonlocal`** | Tells Python a name refers to the enclosing function's variable, not a new local |
| **`functools.wraps`** | Copies the original's name and docstring onto the wrapper |

## 15. How this connects

- **Practice:** [Day 6 exercises](../revision-week/day-6-intermediate-python/exercises.ipynb), Ex 5 (`count_calls`), 5a–5c (`remember_last`, `record_args`, `call_once`), Ex 6 (`retry`), Ex 7 (`functools.cache`).
- **Tests:** [Test 1](../tests/test-01-python-dec-mid-month.ipynb) Q4–Q6 and [Test 2](../tests/test-02-python-weak-topics.ipynb) Q3–Q4, Q6.
- **Coming up:** Day 8 (`lru_cache` and building an LRU cache yourself, `contextlib`), Day 9 (retries with backoff), Day 10 (FastAPI `Depends`, middleware, which are wrapper ideas at the web level).

## Self-check

Answer without scrolling up, then open the answers.

1. Write the output of this program, in order:
   ```python
   def tag(func):
       print("tagging", func.__name__)
       def wrapper():
           print("before")
           return func()
       return wrapper

   print("start")

   @tag
   def ping():
       print("ping")
       return "pong"

   print("middle")
   print(ping())
   print(ping.__name__)
   ```
2. Rewrite `@cache_for(seconds=60)` above `def get_rate(currency)` as one plain assignment. Which parts run once, and which run on every call?
3. A teammate's decorator makes every decorated function return `None`, and the logs show `"wrapper failed"` instead of the real function name. Name both bugs.
4. You need `@rate_limit(5)`: at most 5 calls **per second**, across all callers. Where should the timestamps of recent calls live: a local variable in `wrapper` or somewhere that survives between calls? Why?
5. `@timer` is above `@retry(3)` on a function that fails twice and then succeeds. Does `timer` report the time of the last attempt only, or of all three attempts? What if you swap their order?
6. Why does `count += 1` inside a wrapper raise `UnboundLocalError`, but `wrapper.calls += 1` doesn't?

<details><summary>Answers</summary>

1. Output:
   ```text
   start
   tagging ping
   middle
   before
   ping
   pong
   wrapper
   ```
   "tagging ping" prints at read time, between "start" and "middle". `ping.__name__` is `wrapper` because there's no `functools.wraps`.
2. `get_rate = cache_for(seconds=60)(get_rate)`. `cache_for(seconds=60)` and the call that passes `get_rate` both run once, at read time. Only the returned wrapper runs on every `get_rate(...)` call.
3. The wrapper doesn't `return` the original's result, and `@functools.wraps(func)` is missing.
4. Somewhere that survives between calls: an attribute on `wrapper` or a `nonlocal` list. The limit is about *all* calls, and a local variable would start empty on every call, so it would never see the earlier calls.
5. With `@timer` on top: `timer`'s wrapper is the outer layer, so it times the whole `retry` wrapper, which is all three attempts. Swapped (`@retry(3)` on top, `@timer` below): `timer` wraps the original directly, so it reports each attempt separately (three timings).
6. `count += 1` assigns to `count`, so Python decides `count` is a new local variable of `wrapper`, and reading it before it has a value fails. `wrapper.calls += 1` changes an attribute *on an object* that already exists. It doesn't create a new local name.
</details>

## My additions

