# Intentionally empty.
#
# Its only job is to sit at the top of the service/ directory so pytest
# adds this directory to sys.path when it collects tests, which lets
# service/tests/test_pricing.py do a plain `from pricing import ...`
# without any packaging or path setup. Nothing to configure here.
