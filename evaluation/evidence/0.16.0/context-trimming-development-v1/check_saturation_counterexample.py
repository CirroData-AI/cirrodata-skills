from pathlib import Path
import importlib.util
import sys
import unittest

ROOT = Path('/Users/kingstar158/workspace/llm-agents/cirrodata-skills')
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tests import test_context_relevance_trimming

spec = importlib.util.spec_from_file_location('old_weak_context_pruner', BASE / 'development-control-v2/scripts/context_pack.py')
old = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = old
spec.loader.exec_module(old)
test_context_relevance_trimming.context_pack = old
suite = unittest.TestSuite([test_context_relevance_trimming.ContextRelevanceTrimmingTest(
    'test_index_reference_survives_manifest_score_saturation')])
result = unittest.TextTestRunner(verbosity=2).run(suite)
assert len(result.failures) == 1 and not result.errors, 'Old pruner must reproduce the dropped competitor'
print('Expected old-pruner failure preserved; final implementation keeps the competing index reference.')
