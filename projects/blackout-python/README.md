# Blackout, the Python version

A small tool that hides passwords and keys in text. This half is checked by tests.

## The rule

> Every byte of a secret becomes `#`, and every other byte stays exactly as it was.

A **secret** is the value after a label, and nothing else. A label is `password`, `passwd`, `pwd`, `secret`, `token`, `api_key` or `apikey`, in any letter case, directly followed by `=` or `:`, and not glued to a letter, digit or `_` in front. The value starts after any spaces or tabs, and runs to the next space, tab, line break or the end of the text.

```
user=bob password=hunter2 host=db     becomes     user=bob password=####### host=db
```

This is the same rule the Rattle version proves. Both work on bytes, so a letter like `é` (two bytes) inside a secret becomes `##`.

## What the tests check

- **Both directions.** The suite checks that secrets are hidden *and* that the text around them is untouched. A test that only checked one direction would pass for a tool that hides nothing, or for one that hides everything.
- **Near misses.** `password_length=12`, `token_type=bearer` and `mypassword=x` look secret-shaped but are not, under the rule, and must survive.
- **The rule's edge.** A bare key like `sk-live123` is outside the rule, and a test pins that, so nobody mistakes it for coverage.
- **Three properties on 4,000 generated texts.** The output is always the same length as the input, every byte is either unchanged or `#`, and text with no label is never changed.

## Do the tests actually catch mistakes?

`check_tests_bite.py` runs the tests against 13 deliberately broken versions of the tool: one that hides nothing, one that hides everything, one that returns nothing, one that drops secrets instead of masking them, one that ignores letter case, one that lets a secret run past a line break, and one for each forgotten label. The tests catch all 13. `python3 check_tests_bite.py --control` feeds the checker the correct tool dressed up as a broken one, and it must report a miss, so a clean result is not an accident of a broken checker.

## What tests can't tell you

Tests check the examples someone thought of, plus a few thousand random ones. They cannot show the rule holds for *every* possible text. That is what the Rattle version is for.

And neither version can tell you whether the rule is the right rule. See `../blackout-rattle/RULE.md`, "What the rule does not cover".

## Run it

Inside the workshop (`./workshop.sh`), from `/work/blackout-python`:

```
python3 -m unittest -v
python3 check_tests_bite.py
echo "password=hunter2" | python3 blackout.py
```
