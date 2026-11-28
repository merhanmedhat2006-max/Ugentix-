import os
import tempfile

# The API tests assert the DEMO engine's behaviour; engine tests use the real engine explicitly.
os.environ.setdefault("ENGINE_MODE", "demo")
# Never touch the developer's ugentix.db: tests get a throw-away database (so they can be re-run).
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(prefix="ugentix-test-"), "test.db")
