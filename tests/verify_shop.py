"""Run only after inspecting the candidate code in a disposable environment."""
import runpy
import sys
import copy

def verify(purchase):
    state = dict(coins=10, items=0, seen=set())
    for key,price,expected in [('A',0,False),('A',-1,False),('A',11,False),
                               ('A',4,True),('A',4,True),('B',6,True),('B',6,True)]:
        before = copy.deepcopy(state)
        if purchase(state,key,price) is not expected:
            raise ValueError(f'wrong status for {key} at {price}')
        if not expected or key in before['seen']:
            if state != before:
                raise ValueError('unexpected mutation')
    if state != dict(coins=0,items=2,seen={'A','B'}):
        raise ValueError('wrong final state')
    print('PASS')

if __name__ == '__main__':
    verify(runpy.run_path(sys.argv[1])['purchase'])
