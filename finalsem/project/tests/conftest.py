"""Keep test runs out of the real log file."""
import os
import tempfile

os.environ.setdefault("WELLNESS_LOG_PATH", os.path.join(tempfile.mkdtemp(prefix="wellness-test-"), "app.log"))
