# Resource Sync files

Komodo reads these TOML files and keeps its resources matching them. One file per resource, so a single stack can be
brought under the live sync on its own.

- **Server names** are generic labels (`server-a`, `server-b`, `server-c`); the Komodo servers carry the same names.
  Servers themselves are created in Komodo, not here, because their addresses are private.
- **`[[NAME]]`** is a Komodo variable. Secret variables are write-only in the Komodo UI and never enter this repo.
  [docs/VARIABLES.md](../docs/VARIABLES.md) lists every name; CI fails on a name that isn't listed.
- **Git-backed stacks**: Komodo clones this repo and runs compose from the stack's `run_directory`, so a merged pull
  request is the only way a stack's definition changes.
- **Two syncs read this folder**: `komodo-stacks-preview` reads all of it and is only ever viewed (its Pending tab is
  the full difference between the repo and Komodo); `komodo-stacks` is the live one and lists only the files of stacks
  that have been cut over. See [docs/GO-LIVE.md](../docs/GO-LIVE.md).
