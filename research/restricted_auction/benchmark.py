from pathlib import Path
from collections import Counter
from itertools import product
from fractions import Fraction
import argparse,csv,json,sys,subprocess,hashlib
root=Path(__file__).resolve().parent
if not __debug__:
 raise RuntimeError('Run without -O; benchmark assertions are required')
parser=argparse.ArgumentParser(description='Restricted two-bidder Lean/EPV differential benchmark')
parser.add_argument('--lean',type=Path,required=True,help='Path to official Lean 4.19.0 binary')
parser.add_argument('--repo',type=Path,default=root.parents[1],help='EPV checkout (defaults to this repository)')
args=parser.parse_args()
repo=args.repo.resolve()
lean_bin=args.lean.resolve()
version=subprocess.check_output([str(lean_bin),'--version'],text=True,timeout=20)
assert 'version 4.19.0,' in version and '6caaee842e94' in version,version
lean_source=root/'RestrictedAuction.lean'
raw=subprocess.check_output([str(lean_bin),'--run',str(lean_source)],text=True,timeout=60)
for theorem in ('utility_translation','witness_translation','finite_property_translation'):
 expected_axiom=f"'EPVRestricted.{theorem}' depends on axioms: [propext, Quot.sound]"
 assert expected_axiom in raw.splitlines(),(theorem,raw[:1000])
rows=[line for line in raw.splitlines() if line[:1].isdigit()]
assert len(rows)==3480
print('Lean:',version.strip())
print('Lean source SHA256:',hashlib.sha256(lean_source.read_bytes()).hexdigest())
print('Fresh Lean output SHA256:',hashlib.sha256(raw.encode()).hexdigest())
sys.path.insert(0,str(repo/'src'))
from epv.epl import parse_epl,elaborate
from epv.compiler import compile_property
from epv.properties import check_dsic
BASE='ffa8f30f3469e3a76e7cfc00b8118b830007ea25'
head=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
print('EPV checkout:',head,'validated baseline:',BASE)
values_by_len={1:[0],3:[-1,0,1],4:[0,1,2,3],7:list(range(-3,4))}
rules=['second_highest','own_report','winner_subsidy_one','zero']
def spec(vals,rule):
 return {'schema':'epv-epl-0.1','protocol':'private finite restricted audit','agents':{'ids':['bidder-0','bidder-1']},'types':{'integer':{'min':min(vals),'max':max(vals)}},'reports':{'integer':{'min':min(vals),'max':max(vals)}},'resource':{'kind':'single_indivisible','capacity':1},'allocation':{'rule':'highest_report','tie_break':'lowest_id'},'payments':{'rule':rule,'sign':'agent_pays_mechanism'},'utility':{'rule':'quasi_linear_private_value'},'feasibility':{'rule':'single_item_capacity'},'outside_option':0,'assumptions':['private_values','quasi_linear'],'verify':['dsic']}
def ref(rule,i,t,b,o,mutant=None):
 # Independent specification uses order sorting with explicit tie priorities.
 bids=[b,o] if i==0 else [o,b]
 order=sorted([0,1],key=lambda j:(-bids[j],-j if mutant=='reverse_tie' else j))
 w,loser=order
 if i!=w:return 0
 pay={'second_highest':bids[loser],'own_report':bids[w],'winner_subsidy_one':-1,'zero':0}[('own_report' if mutant=='wrong_price' and rule=='second_highest' else rule)]
 if mutant=='wrong_sign':pay=-pay
 return (b if mutant=='reported_utility' else t)-pay
expected={}
for d, vals in values_by_len.items():
 for rule in rules:
  for i,t,o,b in product(range(2),vals,vals,vals):
   left,right=ref(rule,i,t,b,o),ref(rule,i,t,t,o)
   expected[(d,rule,i,t,o,b)]=(left,right,left>right)
lean={}
for d,r,i,t,o,b,l,h,v in csv.reader(rows):
 key=(int(d),r,int(i),int(t),int(o),int(b))
 assert key not in lean and v in {'true','false'}
 lean[key]=(int(l),int(h),v=='true')
assert lean==expected
actual={}; v1_counts={}
for d, vals in values_by_len.items():
 for rule in rules:
  mechanism=elaborate(parse_epl(json.dumps(spec(vals,rule))))
  prob=compile_property(mechanism,'dsic')
  assert prob.property_version=='epv.property.dsic.v1'
  for case in prob.cases:
   p=case.payload; i=p['agent']; t=int(p['true_type'])
   truthful=tuple(map(int,p['truthful_reports']))
   deviated=tuple(map(int,p['deviation_reports']))
   assert truthful[i]==t and truthful[1-i]==deviated[1-i]
   key=(d,rule,i,t,truthful[1-i],deviated[i])
   assert key not in actual
   assert case.predicate.op=='>'
   assert case.predicate.lhs.denominator==case.predicate.rhs.denominator==1
   actual[key]=(int(case.predicate.lhs),int(case.predicate.rhs),case.predicate.holds())
  local=[v[2] for k,v in lean.items() if k[:2]==(d,rule)]
  result=check_dsic(mechanism)
  assert result.status.name==('FALSIFIED' if any(local) else 'BOUNDED_VERIFIED')
  v1_counts[(d,rule)]=(len(local),sum(local),result.status.value)
assert actual==lean==expected
print('Current checkout',head,'16 configurations, 3480 DSIC grounded witnesses matched numeric operands, comparison, payload and independent Lean exporter and Python reference; V1 property verdicts match.')
for k,v in v1_counts.items():print(k,v)
for mutant in ['reverse_tie','wrong_price','wrong_sign','reported_utility','weak_comparison','missing_case']:
 mutated={}
 for key,orig in expected.items():
  d,r,i,t,o,b=key
  if mutant=='missing_case' and key==(1,'zero',0,0,0,0):continue
  l,h=ref(r,i,t,b,o,mutant),ref(r,i,t,t,o,mutant)
  mutated[key]=(l,h,l>=h if mutant=='weak_comparison' else l>h)
 diffs=[k for k in set(mutated)|set(expected) if mutated.get(k)!=expected.get(k)]
 assert diffs
 key=sorted(diffs)[0]
 print('MUTANT',mutant,'mismatched keys',len(diffs),'example',key,'expected',expected.get(key),'mutated',mutated.get(key))
print('PASS all 6 deliberate reference/translation mutants detected. No claim of arbitrary mutant coverage.')


# Reuse frozen benchmark to test actual adapters on all 16 exact new configurations.
from epv.solvers import solve_z3, solve_cvc5, SolverStatus
n=0
for size, values in values_by_len.items():
 for rule in rules:
  m=elaborate(parse_epl(json.dumps(spec(values,rule))))
  p=compile_property(m,'dsic')
  violations=[i for i,c in enumerate(p.cases) if c.predicate.holds()]
  for solve in [solve_z3,solve_cvc5]:
   r=solve(p,timeout_ms=10000)
   assert r.status==(SolverStatus.SAT if violations else SolverStatus.UNSAT),(size,rule,r)
   if violations: assert r.case_index in violations
   else: assert r.case_index is None
   print('SOLVER',size,rule,r.backend,r.version,r.status.value,r.case_index)
   n+=1
assert n==32
print('32/32 exact status and returned SAT witness indices matched Lean/Python finite semantics; not proof-certificate validation.')
