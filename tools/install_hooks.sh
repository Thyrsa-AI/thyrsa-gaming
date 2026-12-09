#!/usr/bin/env bash
# install_hooks.sh - make leak_check.sh run before every commit and every push in this clone. Maintainers: THYRSA_REQUIRE_DENYLIST=1
set -e; cd "$(dirname "$0")/.."
for h in pre-commit pre-push; do
  printf '#!/usr/bin/env bash\nexec "$(git rev-parse --show-toplevel)/tools/leak_check.sh"\n' > .git/hooks/$h; chmod +x .git/hooks/$h
done
echo "hooks installed: pre-commit, pre-push -> tools/leak_check.sh"
