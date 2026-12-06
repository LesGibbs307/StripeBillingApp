"""Regenerates the RepRise C4 diagrams into the parent folder: python3 build.py [name-filter ...]"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c4render, specs_l12, specs_l3, specs_l4
OUT = os.path.dirname(HERE)
SPECS = [('01-L1-system-context', specs_l12.L1), ('02-L2-containers', specs_l12.L2)] + specs_l3.SPECS + specs_l4.SPECS
which = sys.argv[1:]
for name, spec in SPECS:
    if which and not any(w in name for w in which):
        continue
    c4render.render(spec, os.path.join(OUT, name + '.png'))
    print('rendered', name)
