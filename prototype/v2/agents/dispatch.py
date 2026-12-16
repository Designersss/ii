"""Research-only bounded process delegation of independent register-plan branches."""
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"multistep"))
import learn
import branches

def worker(job):
    return branches.solve_branch(job, DELTA, PAIR)

def init(delta,pair):
    global DELTA,PAIR
    DELTA,PAIR=delta,pair
    DELTA.flags.writeable=False
    PAIR.flags.writeable=False

def estimated_work(job):
    _,p,_,cs,_,_,_,_=job
    slots={t for _,a,b in p for t in (a,b) if t.startswith("v")}
    return len(slots)*len(cs)

class Dispatcher:
    """One bounded pool per lab session. No recursive spawning or shared writes."""
    def __init__(self,model,pair,workers=2,threshold=120):
        if not 1<=workers<=4 or threshold<0:
            raise ValueError("invalid dispatch budget")
        self.model=model
        self.pair=pair
        self.threshold=threshold
        self.pool=None
        self.workers=workers
        self.delegated=0
        self.inline=0
    def __enter__(self):
        if self.workers>1:
            self.pool=ProcessPoolExecutor(max_workers=self.workers,
                mp_context=mp.get_context("fork"),initializer=init,
                initargs=(self.model[2],self.pair))
        return self
    def __exit__(self,*exc):
        if self.pool:
            self.pool.shutdown(wait=True,cancel_futures=True)
            self.pool=None
    def predict(self,row):
        jobs=branches.prepare_branches(row,self.model,"beam")
        if not jobs:
            return []
        if self.pool and len(jobs)>1 and sum(map(estimated_work,jobs))>=self.threshold:
            self.delegated+=1
            # map preserves input order; stable score ties keep original ranking.
            groups=list(self.pool.map(worker,jobs))
        else:
            self.inline+=1
            groups=[branches.solve_branch(job,self.model[2],self.pair) for job in jobs]
        return branches.merge_branches(groups)
