import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import cirrodata_skills
import scripts.build_repo_index as index_module
build_index = index_module.build_index
assert Path(cirrodata_skills.__file__).resolve().is_relative_to(Path(sys.argv[4]))
assert Path(index_module.__file__).resolve().is_relative_to(Path(sys.argv[1]))
print(json.dumps(build_index(Path(sys.argv[2]),Path(sys.argv[3]),512,False,[],True)))
