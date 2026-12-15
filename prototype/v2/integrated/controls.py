"""Model boundaries and immutable runtime controls."""
import subprocess,sys,tempfile,shutil
from pathlib import Path
binary,snapshot,models=sys.argv[1:]
def chat(path,question,ok=True):
 p=subprocess.run([binary,"chat",snapshot,str(path)],input=question+"\nexit\n",text=True,capture_output=True)
 assert (p.returncode==0)==ok,(p.returncode,p.stderr)
 return p.stdout
for q in ["what is 7 divided by 3 ?","calculate 7 / 4","what is 1.5 plus 2 ?","add 1 and 2 or 3","what is 1000000001 plus 2 ?","what is 1 + 2 ? what is 3 + 4 ?"]:
 assert chat(models,q).startswith("unsupported\t"),q
with tempfile.TemporaryDirectory() as d:
 d=Path(d);src=Path(models)
 for filename in ["semantic.tsv","labels.tsv","skills.tsv","world.tsv"]:
  shutil.copyfile(src/filename,d/filename)
 p=d/"skills.tsv";old=p.read_text();p.write_text("II-SKILL-1\nskill_quote\t1\t8\t5\ta +\n")
 chat(d,"shipping quote for 2 and 3",False);p.write_text(old)
 p=d/"semantic.tsv";old=p.read_text();p.write_text("II-SEM-2\n");chat(d,"what is 2 plus 3 ?",False);p.write_text(old)
 p=d/"world.tsv";old=p.read_text();p.write_text("\n".join(l for l in old.splitlines() if not l.startswith("east\t"))+"\n")
 r=subprocess.run([binary,"world-plan",str(d)],input="4 4 0 0 3 3 1000 0\nexit\n",text=True,capture_output=True,check=True)
 assert r.stdout.startswith("unknown\t")
print("additional input/model controls=9 PASS")
