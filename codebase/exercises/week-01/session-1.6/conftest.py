# Intentionally empty.
#
# Its only job is to sit at the repository root so pytest adds this
# directory to sys.path when it collects tests, which lets
# tests/test_greet.py do a plain `from greet import greet` without any
# packaging or path setup. Nothing to configure here.
