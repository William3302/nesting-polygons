.DEFAULT_GOAL := run

run:
	python src/main.py

test_joint:
	python -m src.tests.testJoint