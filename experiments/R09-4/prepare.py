import json,sys,subprocess
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
assert subprocess.check_output(["git","hash-object",str(src)],text=True).strip()=="06244bd10b37eac73cba7aca6c336e96011ace58"
rows=[json.loads(l) for l in src.read_text(encoding="utf-8").splitlines()]
assert len(rows)==204
with dst.open("w",encoding="utf-8",newline="\n") as f:
 for r in rows:
  for role,s in [("P",p) for p in r["premises"]]+[("C",r["conclusion"])]:
   assert not any(c in s for c in "\t\r\n")
   f.write(role+"\t"+s+"\n")
