import sys; sys.path.insert(0,'/home/claude/orion2809/oscc/tools/portability')
from pathlib import Path
from modpath import am
import matplotlib; matplotlib.use('Agg'); import matplotlib.text as T
o=T.Text.set_text; T.Text.set_text=lambda self,s: o(self, am(s) if isinstance(s,str) else s)
import figures as F
matplotlib.rcParams['font.family']='sans-serif'; matplotlib.rcParams['font.sans-serif']=['Liberation Sans','DejaVu Sans']
F.FIGURES=Path('/home/user/an/figus')
for f in ('fig_benign','fig_method','fig_tiles','fig_share'): getattr(F,f)()
exec(open('fig5.py').read())
