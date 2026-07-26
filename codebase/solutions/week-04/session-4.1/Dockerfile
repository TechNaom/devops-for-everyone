# Session 4.1 exercise -- a deliberately trivial image.
#
# The whole point of this Dockerfile is to run the *exact same*,
# unmodified inspect_isolation.py both on your host and inside a
# container, so any difference in the output is namespaces/cgroups
# doing their job -- not a different code path.

FROM python:3.11-slim

WORKDIR /app

COPY inspect_isolation.py .

# No third-party dependencies -- stdlib only, on purpose.
CMD ["python", "inspect_isolation.py"]
