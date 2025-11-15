.DEFAULT_GOAL := run

run:
	python -m src.main

test_joint:
	python -m src.tests.testJoint
