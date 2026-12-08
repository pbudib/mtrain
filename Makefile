# Convenience targets; see README.md for what each step does.
PREFIX ?= $(HOME)/.local

.PHONY: install app helper test

install: helper app

# The mtrain command, installed in its own environment and linked on PATH.
# The install is "editable": it runs the code in this checkout.
app:
	uv tool install --force --editable .

# The typesetting helper needs Go to build, and latex + dvipng to render.
# Without it mtrain still works in text mode.
helper:
	mkdir -p $(PREFIX)/bin
	cd mathrender && go build -trimpath -ldflags "-s -w" -o $(PREFIX)/bin/mtrain-math .
	$(PREFIX)/bin/mtrain-math --check

test:
	uv run --extra dev python -m pytest -q
	@if command -v go >/dev/null 2>&1; then cd mathrender && go test ./...; fi
