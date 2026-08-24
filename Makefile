.PHONY: setup test unit dashboard mutation load security
setup:
	pip install -r requirements.txt
	python -m playwright install --with-deps chromium
test:
	pytest -m "unit or api"
	pytest -m "ui or healing or playwright"
unit:
	pytest -m unit
dashboard:
	python -m scripts.seed_history
	streamlit run dashboard/app.py
mutation:
	mutmut run
load:
	docker run --rm -i grafana/k6 run - < perf/load.js
security:
	sh security/zap-baseline.sh
