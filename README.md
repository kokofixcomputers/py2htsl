# py2htsl
For lazy bums who don't wanna learn HTSL or just don't have the time to.

# py2htsl

`py2htsl.py` lets you write a **Python‑flavoured DSL** that compiles to **HTSL for Hypixel Housing**. You get:

- Python syntax (variables, `if`, `for`, `print`, function calls).
- Conversion to valid HTSL (`var`, `globalvar`, `teamvar`, `if and (...) {}`, `loop`, `random {}`, etc.).
- IDE‑friendly stubs so `team.red.gold`, `isFlying`, `applyLayout(...)` don’t raise “undefined name” errors.

Made for lazy bums who don't wanna learn HTSL, people who just don't have the time to or you just have better things to do in life :)

***

## 1. How to Use

### 1.1 Running the Converter

```bash
python py2htsl.py input.py output.htsl
```

`output.htsl` will start with:

```hstl
// This file is converted with py2htsl.py. DO NOT EDIT BY HAND
```

### 1.2 Importing in Your Python Files

In your **game script** (the one you will transpile), import from `py2htsl` for IDE support:

```python
from py2htsl import team, player, isFlying, hasTeam, applyLayout, applyPotion, ht_random
```
OR
```python
from py2htsl import *
```

The names you import are **stubs** only; they are never executed at runtime. They only exist so your editor/pyright/mypy doesn’t complain.

***

## 2. Supported Python Subset

The converter requires **valid Python syntax**. It supports:

- Top‑level statements: assignments, `if/elif/else`, `for`, `print`, function‑like calls.
- `for` loops with `enumerate(N)` only.
- `if`, `elif`, `else` chains.
- `print()` and `print(f"...")`.
- Simple function calls corresponding to HTSL actions.
- `ht_random([...])` for `random { ... }` blocks.

What it does **not** support:

- Arbitrary Python expressions/statements.
- Invalid Python operators like `=<`, `=>` (these are not valid in Python at all).
- Arbitrary nested blocks inside `ht_random` lambdas (see section 9).

***

## 3. Variables & Stats

### 3.1 Player Variables (default)

Any **bare variable name** (no prefix, no `team.`) is treated as a **player variable**.

```python
testvar = 2
testvar += 1
```

Generated HTSL:

```hstl
var testvar set 2 false
var testvar increment 1 false
```

> The last `false` is the “auto‑unset” flag from Hypixel docs.

### 3.2 Global Variables (`global_` prefix)

Prefix the Python name with `global_` to get a **globalvar** in HTSL:

```python
global_gold = 1
global_gold -= 1
```

Generated HTSL:

```hstl
globalvar gold set 1 false
globalvar gold decrement 1 false
```

- The converter strips `global_` from the actual HTSL variable name.

### 3.3 Team Variables (`team.<name>.<var>`)

Use attribute access on the `team` stub:

```python
team.blue.kills = 10
team.red.kills += 3
```

Generated HTSL:

```hstl
teamvar kills blue set 10 false
teamvar kills red increment 1 false
```

- Team name is the first attribute after `team.`.

### 3.4 Tuple Assignment for Flags

You can use a **tuple** to set value and flag:

```python
gold = 1, False
```

Generated:

```hstl
var gold set 1 false
```

- 2nd element is interpreted as a boolean flag when present; otherwise `false`.

***

## 4. Chat & `print`

### 4.1 Basic `print`

```python
print("Hello World!")
```

Generated:

```hstl
chat "Hello World!"
```

- Works anywhere: top‑level, inside `if`, inside `for`, inside `ht_random` lambdas.

### 4.2 f‑strings & Placeholders

The converter maps **f‑string expressions** to HTSL **stat placeholders**, not stat expressions:

- Player stat: `%stat.player/<name>%`
- Global stat: `%stat.global/<name>%`
- Team stat: `%stat.team/<var> <teamName>%`

Examples:

```python
print(f"Score: {testvar}")
print(f"Global: {global_testvar}")
print(f"Team kills: {team.blue.kills}")
```

Generated HTSL (inside a `chat { ... }` block):

```hstl
chat {"Score: %stat.player/testvar%"}
chat {"Global: %stat.global/testvar%"}
chat {"Team kills: %stat.team/kills blue%"}
```

> Rule of thumb:
> - In **chat text**, variables become `%stat...%` placeholders.
> - In **conditions**, variables become `stat/globalstat/teamstat` expressions (see next section).

***

## 5. Conditions & `if/elif/else`

### 5.1 If / Elif / Else Structure

Standard Python:

```python
if testvar == 2:
    print("cool")
elif testvar > 5:
    print("high")
else:
    print("low")
```

Becomes:

```hstl
if and (stat testvar == 2) {
    chat "cool"
} else if and (stat testvar > 5) {
    chat "high"
} else {
    chat "low"
}
```

Notes:

- Only single‑condition `if` / `elif` chains are supported (no `if a == b == c`).
- `elif` is generated as `} else if and (...) {`.
- `else` uses `} else {`.

### 5.2 Supported Comparison Operators

Your Python conditions can use:

- `==`, `!=`, `<`, `<=`, `>`, `>=`

The converter cannot support `=<` or `=>` because **Python does not allow them**; they will be syntax errors before AST parsing.

### 5.3 How Variables Become Stats in Conditions

Inside conditions (`if`, `elif`) the converter uses **stat expressions**, not `%stat...%` placeholders.

- Bare name → `stat <name>`
- `global_<name>` → `globalstat <name>`
- `player.<name>` → `stat <name>`
- `team.<team>.<name>` → `teamstat <name> <team>`

Examples:

```python
if testvar == 2:
    ...

if global_testvar >= 10:
    ...

if player.gold > 5:
    ...

if team.blue.kills >= 10:
    ...
```

Generated fragments:

```hstl
stat testvar == 2
globalstat testvar >= 10
stat gold > 5
teamstat kills blue >= 10
```

### 5.4 Raw Condition Names (no `stat` prefix)

The following names are treated as **raw condition tokens** in HTSL, not as stats:

```text
isFlying, isSneaking, doingParkour, canPvp,
blockType, damageAmount, damageCause,
fishingEnv, maxHealth, placeholder,
health, hunger, portal, gamemode,
hasGroup, hasPermission, hasTeam, inRegion
```

Python:

```python
if isFlying:
    print("You are flying")
```

HTSL:

```hstl
if and (isFlying) {
    chat "You are flying"
}
```

### 5.5 Function‑Style Conditions

Some conditions from the Hypixel docs are naturally function‑shaped. Write them as functions in Python:

```python
if hasTeam("Blue"):
    print("Blue team!")

if hasPotion("Speed"):
    print("You have Speed!")
```

HTSL:

```hstl
if and (hasTeam "Blue") {
    chat "Blue team!"
}

if and (hasPotion "Speed") {
    chat "You have Speed!"
}
```

Mechanics:

- Any `Name(...)` call in a condition becomes: `name <arg1> <arg2> ...`
- Each argument is converted with the same rules as constants/stats in conditions.

***

## 6. Loops

### 6.1 Supported Loop Pattern

Only loops of the form:

```python
for i in enumerate(N):
    ...
```

or:

```python
for j in enumerate(N):
    ...
```

are supported.

`i` or `j` is treated as the **index**, mapped to `index` in HTSL.

Example:

```python
for i in enumerate(10):
    print("This will run 10 times")

for j in enumerate(5):
    print(f"Run {j + 1}")
```

HTSL:

```hstl
loop 10 index {
    chat "This will run 10 times"
}

loop 5 index {
    chat {"Run %stat.player/index%"}
}
```

(Exact inner text depends on your f‑string usage; structurally it’s `loop <N> index { ... }`.)

***

## 7. Actions (One‑Line Statements)

These Python function calls become direct HTSL action lines:

### 7.1 Supported Action Names

The converter recognizes these **Python functions** as HTSL actions:

```text
applyLayout, applyPotion, balanceTeam, cancelEvent,
changeHealth, hungerLevel, changePlayerGroup,
clearEffects, closeMenu, actionBar, displayMenu,
title, enchant, exit, failParkour, fullHeal,
xpLevel, giveItem, houseSpawn, kill, parkCheck,
pause, sound, removeItem, resetInventory, chat,
lobby, compassTarget, setTeam, tp, function,
consumeItem, dropItem, changeVelocity, launchTarget,
playerWeather, playerTime, displayNametag
```

### 7.2 Common Action Patterns

**Apply Layout:**
```python
applyLayout("Spawn Layout")
```

→
```hstl
applyLayout "Spawn Layout"
```

**Apply Potion:**
```python
applyPotion("Speed", 100, 3, True, True)
```

→
```hstl
applyPotion "Speed" 100 3 true true
```

**Change Health:**
```python
changeHealth("increment", 20)
```

→
```hstl
changeHealth increment 20
```

**Action Bar:**
```python
actionBar("Hello World!")
```

→
```hstl
actionBar "Hello World!"
```

**Title:**
```python
title("Hello", "World!", 2, 5, 3)
```

→
```hstl
title "Hello" "World!" 2 5 3
```

**Give Item:**
```python
giveItem("Stone", True, "First Slot", False)
```

→
```hstl
giveItem "Stone" true "First Slot" false
```

Every argument is converted as:

- `True` / `False` → `true` / `false`
- Strings → `"Text"`
- Names/attributes → best‑effort stat/identifier, if needed.

***

## 8. Random Blocks

HTSL’s `random { ... }` block is expressed in Python using the helper **`ht_random`**:

### 8.1 Basic Random

```python
ht_random([
    lambda: print("Random A"),
    lambda: print("Random B"),
])
```

HTSL:

```hstl
random {
    chat "Random A"
    chat "Random B"
}
```

### 8.2 Random with Mixed Actions

```python
ht_random([
    lambda: print("You win!"),
    lambda: applyPotion("Speed", 10, 1, True, True),
    lambda: applyLayout("Prize Room"),
])
```

HTSL:

```hstl
random {
    chat "You win!"
    applyPotion "Speed" 10 1 true true
    applyLayout "Prize Room"
}
```

### 8.3 Nested Random Blocks

```python
ht_random([
    lambda: ht_random([
        lambda: print("Deep random A"),
        lambda: print("Deep random B"),
    ]),
    lambda: print("Outer random"),
])
```

HTSL:

```hstl
random {
    random {
        chat "Deep random A"
        chat "Deep random B"
    }
    chat "Outer random"
}
```

**Important constraints:**

- `ht_random` must be called with a **list/tuple** of **lambdas**.
- Each lambda body must be a **single call expression**:
  - `print(...)` or an action like `applyLayout(...)` or a nested `ht_random([...])`.
- Lambdas **cannot** contain full `if` or `for` blocks directly; if you need conditional random logic, structure it outside the random and call `ht_random` only for the block you want randomized.

***

## 9. IDE Stubs & Imports

All the following exist **only to keep your IDE happy**:

- Objects:
  - `team`, `player`
- Conditions:
  - `isFlying`, `isSneaking`, `doingParkour`, `canPvp`,
    `blockType`, `damageAmount`, `damageCause`,
    `fishingEnv`, `maxHealth`, `placeholder`,
    `health`, `hunger`, `portal`, `gamemode`,
    `hasGroup`, `hasPermission`, `hasTeam`, `inRegion`
- Actions:
  - `applyLayout`, `applyPotion`, `balanceTeam`, `cancelEvent`,
    `changeHealth`, `hungerLevel`, `changePlayerGroup`,
    `clearEffects`, `closeMenu`, `actionBar`, `displayMenu`,
    `title`, `enchant`, `exit`, `failParkour`, `fullHeal`,
    `xpLevel`, `giveItem`, `houseSpawn`, `kill`, `parkCheck`,
    `pause`, `sound`, `removeItem`, `resetInventory`, `chat`,
    `lobby`, `compassTarget`, `setTeam`, `tp`, `function`,
    `consumeItem`, `dropItem`, `changeVelocity`, `launchTarget`,
    `playerWeather`, `playerTime`, `displayNametag`
- Helpers:
  - `ht_random`

Example import:

```python
from py2htsl import (
    team, player,
    isFlying, hasTeam, hasPotion,
    applyLayout, applyPotion,
    ht_random,
)
```

***

## 10. Quick Feature Matrix

| Feature                          | Python Surface                     | HTSL Concept                         |
|----------------------------------|------------------------------------|--------------------------------------|
| Player variable                  | `x = 1`                            | `var x set 1 false`                  |
| Global variable                  | `global_x = 1`                     | `globalvar x set 1 false`            |
| Team variable                    | `team.blue.x = 1`                  | `teamvar x blue set 1 false`         |
| Increment / decrement            | `x += 1`, `x -= 1`                 | `var x increment/decrement 1 false`  |
| Print message                    | `print("msg")`                     | `chat "msg"`                         |
| Loop                             | `for i in enumerate(N): ...`       | `loop N index { ... }`               |
| If/elif/else                     | Python `if` chain                  | `if and (...) { ... } else { ... }`  |
| Condition names                  | `isFlying`, `hasTeam("Blue")`      | same tokens in HTSL                  |
| Player stat in condition         | `testvar == 2`                     | `stat testvar == 2`                  |
| Global stat in condition         | `global_testvar > 1`               | `globalstat testvar > 1`             |
| Team stat in condition           | `team.red.kills >= 10`             | `teamstat kills red >= 10`           |
| Player stat in chat              | `{testvar}`                        | `%stat.player/testvar%`              |
| Global stat in chat              | `{global_testvar}`                 | `%stat.global/testvar%`              |
| Team stat in chat                | `{team.red.kills}`                 | `%stat.team/kills red%`              |
| One‑line action                  | `applyLayout("Spawn")`             | `applyLayout "Spawn"`                |
| Random block                     | `ht_random([...])`                 | `random { ... }`                     |
