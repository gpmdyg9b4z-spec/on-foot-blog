#!/usr/bin/env bash
# Rebuild the site from the newest main and push it.
#
# Two merges close together start two runs. The second must not build from its own,
# older commit, and a push refused because main moved on must not lose the build.
# So each try starts again from the newest main and rebuilds everything.
#
# Posts written from notes earlier in the run (SLUGS is set) are kept aside and put
# back on every try.
#
# Environment: SLUGS  notes turned into posts in this run, or empty
#              TRIES  how many tries (default 6)
#              PYTHON the Python to use (default python)
set -euo pipefail

build() {
  "${PYTHON:-python}" .github/scripts/make_variants.py
  "${PYTHON:-python}" .github/scripts/build_site.py
  git add _posts/ _data/ images/ index.html seen-in.html about.html sitemap.xml feed.xml robots.txt
}

main() {
  local tries=${TRIES:-6} slugs=${SLUGS:-} kept="" n
  if [ -n "$slugs" ]; then
    kept=$(mktemp -d)
    git ls-files --modified --others --exclude-standard -- _posts _data images | sort -u |
      while IFS= read -r f; do if [ -f "$f" ]; then printf '%s\n' "$f"; fi; done > "$kept/list"
    tar -cf "$kept/posts.tar" -T "$kept/list"
    echo "Kept aside: $(tr '\n' ' ' < "$kept/list")"
  fi
  for n in $(seq "$tries"); do
    git fetch --quiet origin main
    git reset --quiet --hard origin/main
    git clean --quiet -fd -- _posts _data images
    if [ -n "$kept" ]; then tar -xf "$kept/posts.tar"; fi
    build
    if git diff --staged --quiet; then
      echo "Nothing to commit."
      return 0
    fi
    git commit --quiet -m "Build site${slugs:+: generate $slugs}"
    if git push --quiet origin HEAD:main; then
      echo "Pushed on try $n."
      return 0
    fi
    echo "Main moved on during try $n. Starting again from the newest main."
    sleep $((n * 2))
  done
  echo "Could not push after $tries tries. Run this workflow again from the Actions tab."
  return 1
}

# Everything is in functions, so replacing this file mid-run (git reset) is safe.
main; exit
