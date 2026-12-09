PY ?= python3
STORY ?= examples/manul-chick/story.yaml
OUT ?= out/manul-chick.mp4

.PHONY: install test plan video qc
install:
	$(PY) -m venv .venv && .venv/bin/pip install -e ".[dev]"
test:
	.venv/bin/python -m pytest -q
plan:
	.venv/bin/make_video plan $(STORY)
video:
	.venv/bin/make_video render $(STORY) -o $(OUT)
qc:
	.venv/bin/make_video qc $(OUT)
