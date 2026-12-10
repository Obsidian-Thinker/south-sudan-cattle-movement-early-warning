PYTHON ?= .venv/bin/python
.PHONY: check
check:
	$(PYTHON) scripts/render_gee_config.py --check
	$(PYTHON) scripts/render_gee_config.py --panel --check
	node --check gee/cattle_movement_risk_model.js
	node --check gee/environmental_research_v2.js
	node --check gee/state_month_panel.js
	$(PYTHON) -m unittest discover -s tests -v
