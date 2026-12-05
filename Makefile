ifeq ($(OS),Windows_NT)
PYTHON ?= D:/Tools/miniconda3/python.exe
else
PYTHON ?= python3
endif
export PYTHONIOENCODING := utf-8

.PHONY: check check-security coverage bench
coverage bench:
	"$(PYTHON)" -m tools.merge_gate $@

.DEFAULT_GOAL := check
check:
	"$(PYTHON)" -m tools.merge_gate check

check-security:
	"$(PYTHON)" -m tools.merge_gate check-security
