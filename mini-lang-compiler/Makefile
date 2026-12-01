PYTHON ?= python3

.PHONY: test unit e2e grammar demo demo-error clean

test: unit e2e grammar

unit:
	$(PYTHON) -m unittest discover -s tests/unit -v

e2e:
	$(PYTHON) scripts/run_tests.py

grammar:
	$(PYTHON) scripts/ll1_check.py docs/grammar.txt

demo:
	$(PYTHON) scripts/minilangc.py examples/pdf_example.src -o build/demo

demo-error:
	-$(PYTHON) scripts/compile.py tests/programs/s02_type_error.src

clean:
	rm -rf build
	find . -type d -name "__pycache__" -exec rm -rf {} +
