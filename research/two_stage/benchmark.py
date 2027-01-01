"""Independent reference and exact benchmark for the additive private research fragment."""
from fractions import Fraction as F
from itertools import product
from collections import Counter
from pathlib import Path
import hashlib,json,sys
if not __debug__:raise RuntimeError("Run without -O; assertions required")
from epv.benchmarks import second_price_auction,first_price_auction,always_agent_zero_mechanism,double_allocation_mechanism
from epv.eir import Agent,Allocation,Outcome,DeterministicDirectMechanism,VerificationDomain
from composition import TwoStage,Policy
DOMAINS=((0,1),(0,1,2),(0,1,2,3))
FAMILIES={
 "independent_sp":("sp","sp","sp"),
 "contingent_sp_fixed0":("sp","sp","fixed0"),
 "independent_fp":("fp","sp","sp"),
 "independent_fixed0":("sp","fixed0","fixed0"),
}
construct={"sp":second_price_auction,"fp":first_price_auction,"fixed0":always_agent_zero_mechanism}

# Independent direct formula, deliberately does not call EIR source or DP.
def arithmetic(rule,agent,theta,own,opp,mutant=None):
    reports=(own,opp) if agent==0 else (opp,own)
    # Sort by descending bid then ascending bidder identity.
    ranks=sorted(enumerate(reports),key=lambda x:(-x[1],x[0]))
    winner=0 if rule=="fixed0" else ranks[0][0]
    if winner!=agent:return winner,F(0)
    pay=F(0) if rule=="fixed0" else (ranks[1][1] if rule=="sp" else ranks[0][1])
    if mutant=="transfer_sign":pay=-pay
    if mutant=="report_value":theta=own
    return winner,theta-pay

def reference(rules,d,i,t0,t1,pol,mutant=None):
    root,branch0,branch1=rules; branches=(branch0,branch1);opp=(pol.after0,pol.after1)
    ts,u=arithmetic(root,i,t0,t0,pol.first,mutant)
    truthful=u+arithmetic(branches[ts],i,t1,t1,opp[ts],mutant)[1]
    vals=[]
    for x in (d[1:] if mutant=="omit_first_root" else d):
        j,z=arithmetic(root,i,t0,x,pol.first,mutant)
        if mutant=="ignore_transition":j=ts
        for y in ((t1,) if mutant=="second_truthful_only" else d):
            val=z+arithmetic(branches[j],i,t1,y,opp[j],mutant)[1]
            vals.append((val,j,x,y))
    best=max(vals,key=lambda a:a[0])
    return (truthful,*best)

def validate_stage(m,d):
    count=0;violations=0
    for i,t,opp,dev in product((0,1),d,d,d):
        rp=(t,opp) if i==0 else (opp,t)
        dp=(dev,opp) if i==0 else (opp,dev)
        u=m.utility(i,t,m.outcome(rp));v=m.utility(i,t,m.outcome(dp))
        violations+=v>u;count+=1
    return count,violations

def main():
    by={};mutants=Counter();witnesses={};stagechecks=0;total=0;enum_paths=0
    stage_mutants=("ignore_transition","second_truthful_only","transfer_sign","omit_first_root","report_value")
    for values in DOMAINS:
        d=tuple(map(F,values))
        for name,rules in FAMILIES.items():
            ms=tuple(construct[r](values) for r in rules)
            model=TwoStage.freeze(ms[0],ms[1:])
            stage=tuple(validate_stage(m,d) for m in ms);stagechecks+=sum(c for c,v in stage)
            count=viol=stationary_opp_count=stationary_opp_viol=0;mx=F(0);first=None
            for i,t0,t1,o0,o1,o2 in product((0,1),d,d,d,d,d):
                p=Policy(o0,o1,o2);a=model.compare(i,t0,t1,p);b=reference(rules,d,i,t0,t1,p)
                assert (a.truthful,a.optimal,a.optimal_state,a.first_report,a.second_report)==b,(name,values,i,t0,t1,p,a,b)
                count+=1;enum_paths+=len(d)**2;total+=1
                if o1==o2:
                    stationary_opp_count+=1;stationary_opp_viol+=a.gain>0
                if a.gain>0:
                    viol+=1;mx=max(mx,a.gain)
                    if first is None:first=[i,str(t0),str(t1),[str(x) for x in (o0,o1,o2)],str(a.truthful),str(a.optimal),str(a.first_report),str(a.second_report)]
                for mutant in stage_mutants:
                    z=reference(rules,d,i,t0,t1,p,mutant)
                    if z[:2]!=b[:2]:
                        mutants[mutant]+=1
                        if mutant not in witnesses:witnesses[mutant]=[name,list(values),i,str(t0),str(t1),[str(x) for x in (o0,o1,o2)],str(b[:2]),str(z[:2])]
            key=name+":"+str(values)
            by[key]={"comparisons":count,"positive_gains":viol,"max_gain":str(mx),"stagewise_cases_and_violations":stage,"first_witness":first,"state_independent_opponent_cases":stationary_opp_count,"state_independent_opponent_violations":stationary_opp_viol}
            if name in ("independent_sp","independent_fixed0"):assert stationary_opp_viol==0 and all(v==0 for c,v in stage)
            if name=="independent_fixed0":assert viol==0
            if name=="contingent_sp_fixed0":assert all(v==0 for c,v in stage)
    assert total==10392
    d=(0,1,2,3)
    m=TwoStage.freeze(second_price_auction(d),(second_price_auction(d),always_agent_zero_mechanism(d)))
    a=m.compare(0,2,2,Policy(F(1),F(3),F(3)))
    assert a.truthful==1 and a.optimal==2 and a.gain==1 and a.first_report==0
    # Unsupported structural cases (no assertion of arbitrary stateful callback validity).
    bad=0
    for args in [
        (double_allocation_mechanism(d),(second_price_auction(d),second_price_auction(d))),
        (second_price_auction(d),(double_allocation_mechanism(d),second_price_auction(d))),
        (second_price_auction(d),(second_price_auction((0,1)),second_price_auction(d))),
        (second_price_auction(d),(second_price_auction(d),)),
        (second_price_auction(d),[second_price_auction(d),second_price_auction(d)]),
    ]:
        try:TwoStage.freeze(*args)
        except ValueError:bad+=1
        else:raise AssertionError("unsupported structure admitted")
    for args in [(True,1,1,Policy(F(0),F(0),F(0))),(2,1,1,Policy(F(0),F(0),F(0))),(0,4,1,Policy(F(0),F(0),F(0))),(0,1,1,Policy(F(0),F(4),F(0))),(0,1,1,(0,0,0)),(0,1.0,1,Policy(F(0),F(0),F(0)))]:
        try:m.compare(*args)
        except (ValueError,TypeError):bad+=1
        else:raise AssertionError("invalid comparison admitted")
    assert bad==11
    print(json.dumps({"domains":DOMAINS,"families":FAMILIES,"source_hashes":{"composition":hashlib.sha256((Path(__file__).parent/"composition.py").read_bytes()).hexdigest(),"benchmark":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},"comparisons":total,"exhaustive_deviation_pairs":enum_paths,"single_stage_comparisons":stagechecks,"by_family_domain":by,"mutant_detected_cases":{k:mutants[k] for k in stage_mutants},"mutant_first_witness":witnesses,"malformed_refusals":bad,"explicit_counterexample":{"truth":str(a.truthful),"best":str(a.optimal),"gain":str(a.gain),"reports":[str(a.first_report),str(a.second_report)]}},sort_keys=True,indent=2))
if __name__=="__main__":main()
