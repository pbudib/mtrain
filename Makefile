# Convenience targets; see README.md for what each step does.
PREFIX ?= $(HOME)/.local

.PHONY: install app helper helper-termtex test

install: helper app

# The mtrain command, installed in its own environment and linked on PATH.
# The install is "editable": it runs the code in this checkout.
app:
	uv tool install --force --editable .

# Keep the installed runtime independent of the source checkout.
helper:
	mkdir -p "$(PREFIX)/libexec/mtrain-mathjax" "$(PREFIX)/bin"
	cp mathrender/package*.json mathrender/helper.cjs "$(PREFIX)/libexec/mtrain-mathjax/"
	cd "$(PREFIX)/libexec/mtrain-mathjax" && npm ci --ignore-scripts --no-audit --no-fund
	"$(PREFIX)/libexec/mtrain-mathjax/helper.cjs" --check
	ln -sf ../libexec/mtrain-mathjax/helper.cjs "$(PREFIX)/bin/mtrain-mathjax"

helper-termtex:
	mkdir -p "$(PREFIX)/bin"
	cd mathrender/termtex && go build -trimpath -ldflags "-s -w" -o "$(abspath $(PREFIX))/bin/mtrain-math-termtex" .
	"$(PREFIX)/bin/mtrain-math-termtex" --check

test:
	cd mathrender && npm ci --ignore-scripts --no-audit --no-fund
	node --test mathrender/helper.test.cjs
	uv run --extra dev python -m pytest -q
