---
name: project_development
description: Use standardized scripts to manage the project environment, testing, and linting.
---

# Project Development Skill

This skill teaches you how to interact with the codebase using standardized scripts, following the "Scripts to Rule Them All" pattern.

## Core Scripts

| Script             | When to use                                                                    |
| :----------------- | :----------------------------------------------------------------------------- |
| `script/bootstrap` | After cloning or when dependencies change.                                     |
| `script/setup`     | Before starting to setup the virtual environment.                              |
| `script/test`      | Before submitting changes or to verify functionality.                          |
| `script/lint`      | Before committing to ensure code style and quality.                            |
| `script/update`    | When looking to sync down changes from the upstream repo.                      |
| `script/server`    | When you need a running server for integration testing or manual verification. |

## Usage Patterns

### Standard Development Flow

1. **Initialize**: `./script/bootstrap`
2. **Pre-requistes**: `./script/setup` to start development
3. **Implement**: Make your changes to the code.
4. **Format & Fast Inner Loop**: Run `uv run --no-project ruff format <files>` and `uv run --no-project ruff check <files>` (plus `./script/test -q <touched_test_file>`) while iterating.
5. **Full Lint & Test**: Run `./script/lint && ./script/test -q` once before committing (formatting first avoids failing the `ruff-format` pre-commit hook).
6. **Verify**: `./script/server` to run an ephemeral server for manual checks.

### Notes

- All scripts are located in the `script/` directory at the project root.
- Scripts are designed to be run from the project root (or the root of your bootstrapped git worktree).
- Always use `uv run --no-project <cmd>` or `.venv/bin/<cmd>` (never bare `uv run`, which can rewrite `uv.lock`). When working inside a bootstrapped git worktree, `cd` into that worktree so `.venv/bin/python` and `custom_components/synthetic_home/` resolve against the worktree rather than an unbootstrapped main checkout.
- The scripts will automatically use `uv` if it is installed, otherwise they will fall back to standard Python tools.
