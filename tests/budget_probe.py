"""Independent boundary observation for the repository's own release checks."""
from decimal import Decimal
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skill'))
import guard

# A $0.37 reservation leaves exactly $0.12 of a $1 reference allowance.
account=(Decimal('1'),Decimal('0.37'),set())
def preview(amount):
    return guard.hold(None,'trial','next','feature',account,Decimal(amount),commit=False)

print(json.dumps(dict(check='budget-boundary',actual=preview('0.12')+'/'+preview('0.120001'))))
