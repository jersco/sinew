#!/bin/sh
# save.sh "what changed": commits everything and sends it to GitHub
cd "$(dirname "$0")" && git add -A && { git diff --cached --quiet && echo "nothing new" && exit 0; }
big=$(git diff --cached --name-only --diff-filter=AM -z | xargs -0 du -k 2>/dev/null | awk '$1>8000'); [ -n "$big" ] && { echo "over 8 MB, not saved: $big"; git reset -q; exit 1; }
git diff --cached -U0 | grep -qE '^\+.*(BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{30}|sk-[A-Za-z0-9_-]{30})' && { echo "looks like a secret, not saved"; git reset -q; exit 1; }
git commit -q -m "$1

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>" && git push -q origin main && git log --oneline -1
