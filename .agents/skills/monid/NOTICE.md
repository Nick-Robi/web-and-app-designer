# Upstream Attribution & License Notice

- **Skill:** `monid`
- **Upstream Repository:** https://github.com/monid-ai/monid
- **Upstream Subpath:** `README.md` (with `https://monid.ai/SKILL.md` workflow reference)
- **Pinned Commit:** `210ad135e6cad93174aa8c0f1a0ba847f72a3dbc`
- **License:** MIT (see `LICENSE`)
- **Studio Adaptation:** Authored a security-hardened studio playbook wrapping the pinned `tools/web-ecosystem/monid` connector repository and Monid's `discover`/`inspect`/`run` workflow. Removed upstream self-overwrite instructions (`monid skill get -o ...`) and automatic global `npm install -g` commands, gated paid `run` calls and remote MCP on explicit owner budget approval, enforced `PRODUCTION.md` Autonomy Mode on gen-AI media connectors, and added the `Studio Craft Framing` blockquote (`Raw Starting Material`, `Unprompted Expert Practices`, `Exact Methods & Tools`, `External Ground-Truth Oracles`) for `scripts/check_repository.py` compliance.
