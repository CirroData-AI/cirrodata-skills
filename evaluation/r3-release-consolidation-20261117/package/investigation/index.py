import json,sys
from pathlib import Path
sys.path.append(sys.argv[1])
import cirrodata_skills
from scripts.build_repo_index import build_index
assert Path(cirrodata_skills.__file__).resolve().is_relative_to(Path(sys.argv[4]))
print(json.dumps(build_index(Path(sys.argv[2]),Path(sys.argv[3]),512,False,[],True)))
