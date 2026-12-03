# Trading-Algorithm: MM_algo1v2

This repository develops **Algorithm 1, version 2** of the Limit-Order-Book market maker. It contains one quoting strategy: `algo1`. The strategy scores candidate bid/ask prices by estimated fill probability and expected value, then the engine checks resources and submits eligible limit orders. The application includes a demo ledger, dashboard, admin controls, exchange adapter, and automated tests.

## Read the algorithm

- [Numbered pseudocode: one engine round and the quote decision](docs/MM_algo1v2.md)
- [Short illustrated walkthrough](docs/WALKTHROUGH.md)
- [Detailed mathematics and proofs in the base algorithms repository](https://github.com/Alireza77n/Limit-Order-Book/blob/base-algorithms/MM_algo1v2/MATHEMATICS.md)

The source of the decision is [`market_maker/strategy/algo1.py`](market_maker/strategy/algo1.py). [`market_maker/fill_model.py`](market_maker/fill_model.py) estimates fill chances; [`market_maker/engine.py`](market_maker/engine.py) reconciles, sizes, and submits orders. The entry point is [`market_maker/run.py`](market_maker/run.py).

## Start in demo mode

On Linux (or WSL/Docker), install the requirements and run a paper-trading worker against Nobitex market data:

```bash
python -m venv .venv
# Activate .venv, then:
python -m pip install -r requirements.txt
cd market_maker
python run.py --profile usdt --mode demo
```

The local dashboard and admin setup, profile settings, Docker commands, and deployment procedure are in [OPERATIONS.md](OPERATIONS.md). Live mode requires an explicit `--mode real` selection and exchange credentials in an untracked environment file.

## Test changes

```bash
python -m pip install -r requirements-dev.txt
LOB_DISABLE_DOTENV=1 python -m pytest market_maker/tests -q
```

The full suite runs on Linux in GitHub Actions because the application uses the Unix `fcntl` module. The tests use local fixtures and do not place exchange orders.

## Scope and provenance

The starting code is a focused snapshot of the `MM_algo1v2` branch at [`23dc68f`](https://github.com/Alireza77n/Limit-Order-Book/commit/23dc68f51d68217cdfc48294b1dd577c08a2aed5). This repository has an independent history so changes to this strategy can be reviewed and tested without mixing in other algorithm branches. The mathematical reference is linked above; its historical examples may use a later strategy snapshot, so compare a proposed change with the executable tests and current source before treating an example as a runtime contract.
