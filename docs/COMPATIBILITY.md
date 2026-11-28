# WorkSwarm compatibility record

- Upstream repository: https://github.com/openJiuwen-ai/jiuwenswarm
- Requested tag: `v0.2.7`
- Tag object: `6f69d239f63f2300800cbbf0a16d32c244880fcc`
- Resolved source commit: `2aa7fea7e55fbe1edaae0d468ef666b088c76fa9`
- `pyproject.toml` package version at that tag: `workswarm==0.2.5.beta1` (the tag and package versions differ)
- Declared Python range: `>=3.11,<3.14`; this project uses Python 3.12.
- Declared openJiuwen Core pin: `4fd009e175515775af1d069978d833d7989d5fad` from the official dependency declaration.
- Official Node guidance: Node.js 18+ when building the frontend; prebuilt Python package includes frontend assets.
- The v0.2.7 tag checkout does not include generated `frontend/dist`; official frontend `package-lock.json` is present. Build it using `npm ci` then `npm run build` before installing the Python package from the checkout.
- PyPI has an official `workswarm==0.2.7` wheel with frontend files, but its Core dependency is `openjiuwen==0.1.19`. The requested tag's own declaration instead pins Core Git commit `4fd009e…` (built package reports Core `0.1.18`). We follow the requested source tag and do not silently switch Core versions.
- Official install from the v0.2.7 source tag: build its frontend, then `python -m pip install <source-checkout>`; this installs the exact dependency declaration from that tag.
- Isolated WorkSwarm data directory: project-local `.workswarm` using the documented `JIUWENSWARM_DATA_DIR` variable.

The package installation is performed by `scripts/setup.ps1` in this project's `.venv`. Record `pip show workswarm openjiuwen` after setup before reporting installation success.
