#!/usr/bin/env bash
# Clones BookStack v25.11.6 into ./bookstack (it isn't stored in this repo), writes its local .env,
# and starts its own development containers at http://localhost:8080.
#   tools/bootstrap-bookstack.sh          (from the repo root; uses Podman if present, else Docker)
# Then, for the tests: see e2-correctness/README.md.
set -euo pipefail
cd "$(dirname "$0")/.."
TAG=v25.11.6

[ -d bookstack ] || git clone --depth 1 --branch "$TAG" https://github.com/BookStackApp/BookStack.git bookstack
cd bookstack
[ "$(git describe --tags)" = "$TAG" ] || { echo "bookstack/ is not at $TAG" >&2; exit 1; }

if [ ! -f .env ]; then
  key=$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32)
  sed -e "s/^APP_KEY=.*/APP_KEY=$key/" -e "s/^APP_ENV=.*/APP_ENV=local/" .env.example > .env
fi

if command -v podman >/dev/null; then
  # Build with Podman directly: compose would otherwise try BuildKit through the Docker API.
  podman image exists bookstack-app || podman build -t bookstack-app -f dev/docker/Dockerfile .
  podman compose up -d db app
else
  docker compose up -d --build db app
fi

# The app container installs PHP packages and migrates the database before Apache starts.
curl -s -o /dev/null --retry 60 --retry-delay 5 --retry-connrefused --retry-all-errors http://localhost:8080/login
echo "BookStack $TAG is up at http://localhost:8080 (local dev admin: see BookStack's dev/docs/development.md)"
