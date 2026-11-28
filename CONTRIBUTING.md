# Contributing

Bug reports, notes about file formats and pull requests are welcome.

## Run from source

```
pip install pytest numpy
python -m pytest tests
node --test tests/*.test.mjs
```

Python 3.10 or newer. Tests that need your own copy of the game skip themselves unless `FH1_GAME` points at a game folder (see the README).

## Pull requests

- Keep one change per pull request and say how you checked it.
- Add or update a test with every fix when the code can be tested without the game.
- GitHub runs the tests on every pull request; please wait for them to pass.
- Never commit game files or anything extracted from them.

## Reporting problems

Use the bug report form under *Issues*. For security problems see [SECURITY.md](SECURITY.md).
