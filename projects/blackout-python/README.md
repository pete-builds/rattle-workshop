# Blackout, the Python version

A small tool that hides passwords and keys in text. This half is checked by tests.

## The rule

> Every character of a secret becomes `#`, and every other character stays exactly as it was.

"Secret" means exactly two things here, and nothing else:

1. **The value after a label.** The labels are `password`, `passwd`, `pwd`, `secret`, `token`, `api_key` and `apikey`, in any letter case, followed by `=` or `:`. The value is the next word after it.
2. **A key with a known start.** Anything starting `sk-`, `ghp_`, `xoxb-` or `AKIA`, up to the next space or line break.

```
db password=hunter2 key sk-live123     becomes     db password=####### key ##########
```

## What the tests check

- **Both directions, every time.** Each test checks that the secret is hidden *and* that the text around it is untouched. A test that only checked one direction would pass for a tool that hides nothing, or for one that hides everything.
- **Near misses.** `password_length=12`, `token_type=bearer` and `skip-this` look secret-shaped but are not, under the rule, and must survive.
- **The rule itself, on 4,000 generated texts.** The output is always the same length as the input, and every character is either unchanged or `#`.

## Do the tests actually catch mistakes?

`check_tests_bite.py` runs the tests against 16 deliberately broken versions of the tool: one that hides nothing, one that hides everything, one that returns nothing, one that drops secrets instead of masking them, one that ignores letter case, and one for each forgotten label or key start. The tests catch all 16. The checker was also shown to report a miss when one exists, so a clean result is not an accident of a broken checker.

## What tests can't tell you

Tests check the examples someone thought of, plus a few thousand random ones. They cannot show the rule holds for *every* possible text. That is what the Rattle version is for.

And neither version can tell you whether the rule is the right rule. It misses `mypassword=x`, secrets with spaces in them, and every kind of key not on the list. Those are choices a person has to review.

## Run it

Inside the workshop (`./workshop.sh`), from `/work/blackout-python`:

```
python3 -m unittest -v
python3 check_tests_bite.py
echo "password=hunter2" | python3 blackout.py
```
