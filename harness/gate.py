"""Strict pass or fail. No judgment calls: every decision here is arithmetic on recorded results."""
import math
def reliability(passes,conf=.95):
 """Lowest true pass rate still consistent with this many passes in a row and no failure (exact one-sided bound). 8 give 69%, 59 give 95%."""
 return (1-conf)**(1/passes) if passes else 0.
def better(before,after):
 """Exact paired test on the same briefs (one-sided McNemar): chance of this many fixes over breaks by luck."""
 fixed=sum(b<a for b,a in zip(before,after));broke=sum(b>a for b,a in zip(before,after));n=fixed+broke
 return dict(fixed=fixed,broke=broke,p=sum(math.comb(n,k) for k in range(fixed,n+1))/2**n if n else 1.)
def accept(dev,held,regressions,alpha=.05):
 """A change is accepted only if nothing that passed before fails on either split, and the gain on held-out briefs is unlikely to be luck."""
 if regressions:return False,f'{regressions} result(s) that passed before now fail'
 if dev['broke'] or held['broke']:return False,'breaks briefs that passed before'
 if held['p']>=alpha:return False,f"not proven on held-out briefs (p={held['p']:.3g})"
 return True,f"fixes {held['fixed']} held-out briefs, breaks 0 (p={held['p']:.2g})"
def two_groups(a,na,b,nb):
 """Fisher exact, one-sided: is a/na higher than b/nb? For agents working with and without the context pack."""
 t=a+b;return sum(math.comb(na,k)*math.comb(nb,t-k) for k in range(a,min(na,t)+1) if t-k<=nb)/math.comb(na+nb,t)
