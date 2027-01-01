# Home Assistant Synthetic Home Agent Guidelines

Repository-specific conventions for `allenporter/home-assistant-synthetic-home`. For environment, lint, and test scripts, see `.agent/skills/developer/SKILL.md`.

## Testing Conventions

- **One behavior per test method; parametrize variations.** Split independent scenarios and service actions into separate `test_*` functions, and use `@pytest.mark.parametrize` for input/option matrices rather than combining multiple unrelated assertions into one long test method.
- **Test observable Home Assistant behavior, not internals.** Assert entity states, attributes, and service effects through `hass.states` / `hass.services`. Do not add tests that inspect internal storage (`hass.data`, `config_entry.runtime_data`), re-check `manifest.json` metadata already enforced by `hassfest`, duplicate `tests/test_init.py::test_all_platforms_registered`, or add synthetic plumbing/thread-recording assertions with low bug-finding ROI.
- **Prefer `unittest.mock.patch` over pytest `monkeypatch`** in new and updated tests.
- **Keep YAML test helpers and fixtures concise and realistic.** Prefer simple `"""` multiline string templates with `.format(...)` over verbose list/dict builders. When adding a new fixture under `tests/fixtures/`, verify it matches what `synthetic_home.build_inventory()` actually generates; when reusing a broader fixture (e.g. `alarm-system-example.yaml`), state why in the PR description or use minimal inline YAML when simpler.

## Home Assistant Platform & Code Conventions

- **Config entry storage**: Access parsed home data via typed `entry.runtime_data` (`SyntheticHomeConfigEntry`), never `hass.data`.
- **Modern HA entity contracts**:
  - Use non-deprecated native entity APIs (`_attr_native_*`, `DeviceInfo(suggested_area=...)`, `**kwargs` where HA entity methods accept them).
  - Verify against the installed `homeassistant.components.<platform>` base class whether the platform inherits from `RestoreEntity` or `Entity`, and verify how base entity methods behave on initial `state: unknown`, `None`, or out-of-range attribute values (e.g. `SelectEntity.select_next`/`select_previous` when `current_option` is not in `options`).
  - Keep blocking file I/O off the event loop via `hass.async_add_executor_job`.
- **Small touched-file cleanups**: Fix obvious small typos (e.g. docstrings) noticed inside files you are already editing instead of deferring them as review notes.
