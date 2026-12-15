.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara690 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara690 demo

grafico:
	./bin/ara690 grafico assets/grafico.svg

serve:
	./bin/ara690 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara690 grafico /tmp/ara690-grafico-check.svg
	diff assets/grafico.svg /tmp/ara690-grafico-check.svg
	./bin/ara690 demo > /dev/null
	./bin/ara690 relatorio exemplo/carro-exemplo.json > /dev/null

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
