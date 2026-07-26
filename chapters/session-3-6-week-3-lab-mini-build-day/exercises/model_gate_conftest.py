# Intentionally empty.
#
# Its only job is to sit at the top of the model_gate/ directory so
# pytest adds this directory to sys.path when it collects tests, which
# lets model_gate/tests/test_classifier.py do a plain
# `from classifier import ...` without any packaging or path setup.
# Nothing to configure here.
