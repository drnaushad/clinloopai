import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import json
from pathlib import Path
p=Path(__file__).parent
d=json.loads((p/'results.json').read_text())
fig,ax=plt.subplots(figsize=(9,4.8))
arms=['lead','rag','second','catalogue','guarded','extended','hybrid']
names=['Language lead','Lead + retrieval','Second reader','Original catalogue','Guarded catalogue','Expanded rules','Verified hybrid']
for j,k in enumerate(arms):
 r=d['results'][k]['all']
 for y,m,color in [(j-.16,'tp','#006D77'),(j+.16,'fp','#B44021')]:
  ax.barh(y,r[m],height=.29,color=color,label={'tp':'Matched','fp':'Unmatched'}[m] if not j else None)
  ax.text(r[m]+.4,y,str(r[m]),va='center',fontsize=9)
ax.set_yticks(range(len(arms)),names);ax.invert_yaxis();ax.set_xlim(0,37)
ax.spines[['top','left','right']].set_visible(False);ax.tick_params(length=0)
ax.legend(frameon=False,loc='upper right')
ax.set_title('Evidence selection in 48 synthetic reports',loc='left',weight='bold',pad=14)
ax.set_xlabel('Source mentions   •   34 reference mentions across 24 bilingual pairs')
fig.tight_layout()
fig.savefig(p/'figure.pdf')
fig.savefig(p/'figure.png',dpi=180)
