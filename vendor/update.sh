#!/usr/bin/env bash
# rpcbin is a copy: Blood takes a package from inside the workspace or from Git, and Git has no
# login for our Forge on every machine. Never change it here, change it in blood_oschema.
#   vendor/update.sh          takes what is committed in ../blood_oschema
#   vendor/update.sh check    fails when that is something else than the copy
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
from=$here/../../blood_oschema
rev=$(git -C "$from" rev-parse HEAD)
# The folder is on its way from rpcbin/ to lib/rpcbin/.
at=rpcbin; git -C "$from" cat-file -e HEAD:lib/rpcbin 2>/dev/null && at=lib/rpcbin
if [ "${1:-}" = check ]; then
    for f in $(git -C "$from" ls-tree -r --name-only "HEAD:$at"); do
        git -C "$from" show "HEAD:$at/$f" | cmp - "$here/rpcbin/$f" || { echo "rpcbin/$f differs from blood_oschema $rev" >&2; exit 1; }
    done
    echo "rpcbin is that of blood_oschema $rev"
else
    mkdir -p "$here/rpcbin"
    git -C "$from" archive "HEAD:$at" | tar -x -C "$here/rpcbin"
    echo "rpcbin taken from blood_oschema $rev"
fi
