"""Additive exact two-stage complete-information research semantics, not EPV assurance."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from types import MappingProxyType
from typing import Mapping
from epv.eir import DeterministicDirectMechanism, exact

Pair=tuple[F,F]
@dataclass(frozen=True)
class StageRow:
    winner:int
    transfers:Pair
    # Utility for each bidder and declared true type, captured once from EIR.
    utilities:tuple[tuple[F,...],tuple[F,...]]

@dataclass(frozen=True)
class Stage:
    domain:tuple[F,...]
    table:Mapping
    agents:tuple[str,str]

    @classmethod
    def freeze(cls,m:DeterministicDirectMechanism):
        if not isinstance(m,DeterministicDirectMechanism) or len(m.agents)!=2:
            raise ValueError("requires a two-agent EIR mechanism")
        ids=tuple(a.id for a in m.agents)
        if len(set(ids))!=2:raise ValueError("distinct ordered agents required")
        d=m.domain.type_spaces[0]
        if any(s!=d for s in m.domain.type_spaces+m.domain.report_spaces):
            raise ValueError("equal declared type/report domains required")
        if not (1<=len(d)<=8 and len(set(d))==len(d) and all(v.denominator==1 for v in d)):
            raise ValueError("one to eight distinct integer domain values required")
        table={}
        for r in product(d,repeat=2):
            o=m.outcome(r);q=o.allocation.quantities
            if q not in ((F(1),F(0)),(F(0),F(1))) or m.feasible(o.allocation) is not True:
                raise ValueError("each stage must assign one item to exactly one bidder")
            # This is the explicit single-item quasi-linear model, not arbitrary callbacks.
            utilities=tuple(tuple(m.utility(i,t,o) for t in d) for i in range(2))
            if any(utilities[i][k]!=t*q[i]-o.transfers[i] for i in range(2) for k,t in enumerate(d)):
                raise ValueError("unsupported utility semantics")
            table[r]=StageRow(0 if q[0] else 1,o.transfers,utilities)
        return cls(d,MappingProxyType(table),ids)

    def row(self,i:int,own:F,opp:F)->StageRow:
        return self.table[(own,opp) if i==0 else (opp,own)]

    def payoff(self,i:int,true:F,own:F,opp:F)->F:
        return self.row(i,own,opp).utilities[i][self.domain.index(true)]

@dataclass(frozen=True)
class Policy:
    first:F
    after0:F
    after1:F

@dataclass(frozen=True)
class Comparison:
    truthful:F
    optimal:F
    truthful_state:int
    optimal_state:int
    first_report:F
    second_report:F
    @property
    def gain(self):return self.optimal-self.truthful

@dataclass(frozen=True)
class TwoStage:
    root:Stage
    branches:tuple[Stage,Stage]

    @classmethod
    def freeze(cls,root,branches):
        if not isinstance(branches,tuple) or len(branches)!=2:
            raise ValueError("exactly two winner-index branches required")
        a=Stage.freeze(root);b=tuple(Stage.freeze(x) for x in branches)
        if any(x.agents!=a.agents or x.domain!=a.domain for x in b):
            raise ValueError("ordered agent identities and domains must match")
        return cls(a,b)

    def compare(self,i,first_type,second_type,policy):
        if type(i) is not int or i not in (0,1) or not isinstance(policy,Policy):
            raise ValueError("tag and complete policy required")
        theta0,theta1=exact(first_type),exact(second_type)
        o0,o1,o2=map(exact,(policy.first,policy.after0,policy.after1));d=self.root.domain
        if any(x not in d for x in (theta0,theta1,o0,o1,o2)):
            raise ValueError("type or report outside declared domain")
        opp=(o1,o2)
        # Backward optimization: calculate best continuation independently of root report,
        # conditional on the publicly announced first-stage winner.
        after=[]
        for j,stage in enumerate(self.branches):
            a=max(((stage.payoff(i,theta1,x,opp[j]),x) for x in d),key=lambda p:p[0])
            after.append(a)
        tr=self.root.row(i,theta0,o0)
        truthful=self.root.payoff(i,theta0,theta0,o0)+self.branches[tr.winner].payoff(i,theta1,theta1,opp[tr.winner])
        values=[]
        for x in d:
            j=self.root.row(i,x,o0).winner
            values.append((self.root.payoff(i,theta0,x,o0)+after[j][0],j,x,after[j][1]))
        val,j,x,y=max(values,key=lambda p:p[0])
        if val<truthful:raise RuntimeError("truthful path missing from alternatives")
        return Comparison(truthful,val,tr.winner,j,x,y)
