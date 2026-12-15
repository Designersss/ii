"""Integration parity, model gate and boundary tests."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
w,ext,gate,integrated=map(Path,sys.argv[1:])
def run(args,data="",ok=True):
 p=subprocess.run([str(x) for x in args],input=data,text=True,capture_output=True)
 assert (p.returncode==0)==ok,(p.returncode,p.stderr)
 return p.stdout
assert run([w/"ii","program-control"])=="program controls=5 PASS\n"
run([w/"ii","control"])
run([w/"ii","import",integrated.parents[2]/"experiments/R06-6d/projection.tsv",w/"snapshot"])
q="what is 128 plus 256 ?\nIs Palace Bridge an instance of metal bridge ?\nfind twice the sum of 2 and 3\nat 12 , 14 predict moving east on free ground\nexit\n"
r=run([w/"ii","chat",w/"snapshot",integrated/"models"],q)
assert [l.split("\t")[2] for l in r.splitlines()]==["384","supported","10","13,14"]
assert run([w/"ii","word-problem",gate],"How much is 3 times 4?\nexit\n")=="unsupported\t-\tsemantic-gate-failed\n"
with tempfile.TemporaryDirectory() as d:
 d=Path(d);p=d/"gate.tsv";p.write_text("II-PROGRAM-GATE-1\ndiagnostic mixed-retrieval\npromoted yes\n")
 run([w/"ii","word-problem",p],"",False)
 p=d/"bad.bin";p.write_bytes(b"II-RET-1")
 run([w/"ii","research-word-problem",p,gate],"",False)
for name in ("gsm","svamp"):
 if name=="gsm":questions=[" ".join(json.loads(l)["question"].split()) for l in (ext/"gsm-test.jsonl").read_text().splitlines()]
 else:questions=[" ".join((r["Body"]+" "+r["Question"]).split()) for r in json.loads((ext/"svamp.json").read_text())]
 data="\n".join(questions)+"\nexit\n"
 a=run([w/"retrieval","predict",w/"retrieval.bin"],data)
 b=run([w/"ii","research-word-problem",w/"retrieval.bin",gate],data)
 assert a==b
 c=run([w/"ii","word-problem",gate],data)
 assert c.splitlines()==["unsupported\t-\tsemantic-gate-failed"]*len(questions)
 print("integrated parity",name,len(questions),hashlib.sha256(a.encode()).hexdigest(),"gated all")
print("integration controls PASS")
