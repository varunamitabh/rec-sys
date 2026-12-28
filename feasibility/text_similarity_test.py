import json,re,urllib.parse,urllib.request,time,sys
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
T={
'tv':['Game of Thrones','House of the Dragon','The Witcher (TV series)','Vikings (2013 TV series)','Succession (TV series)','Breaking Bad','The Wire','Westworld (TV series)','Black Mirror','Stranger Things','Severance (TV series)','The Expanse (TV series)','Rome (TV series)','Peaky Blinders (TV series)','The Last of Us (TV series)'],
'movie':['The Lord of the Rings: The Fellowship of the Ring','Dune (2021 film)','Gladiator (2000 film)','Braveheart','The Godfather','Blade Runner','The Matrix','Interstellar (film)','Unforgiven','No Country for Old Men','Excalibur (film)','The Northman','Heat (1995 film)','Ex Machina (film)','The Notebook'],
'book':['A Game of Thrones','The Lord of the Rings','The Name of the Wind','The Blade Itself','The Eye of the World','The Last Kingdom (novel)','Dune (novel)','Neuromancer','Blood Meridian','Lonesome Dove','The Pillars of the Earth','Do Androids Dream of Electric Sheep?','Pride and Prejudice','The Road','Assassin\'s Apprentice'],
'game':['Red Dead Redemption 2','Grand Theft Auto V','The Witcher 3: Wild Hunt','The Elder Scrolls V: Skyrim','Crusader Kings III','Elden Ring','Dragon Age: Origins','Cyberpunk 2077','Mass Effect 2','The Last of Us','Disco Elysium','Stardew Valley','Portal 2','God of War (2018 video game)','Kingdom Come: Deliverance']}
items=[(m,t) for m in T for t in T[m]]
def batch(ts):
    p=dict(action='query',prop='revisions',rvprop='content',rvslots='main',redirects=1,titles='|'.join(ts),format='json',formatversion=2,maxlag=5)
    r=urllib.request.Request('https://en.wikipedia.org/w/api.php',data=urllib.parse.urlencode(p).encode(),headers={'User-Agent':'media-graph-feasibility/0.1'})
    d=json.load(urllib.request.urlopen(r,timeout=25))['query']
    mp={x['from']:x['to'] for x in d.get('normalized',[])+d.get('redirects',[])}
    pg={x['title']:x.get('revisions',[{}])[0].get('slots',{}).get('main',{}).get('content','') for x in d['pages']}
    out=[]
    for t in ts:
        u=t
        while u in mp: u=mp[u]
        out.append((u,pg.get(u,'')))
    return out
t0=time.time(); res=[]; ts=[t for _,t in items]
for i in range(0,60,30): res+=batch(ts[i:i+30])
print('fetched in',round(time.time()-t0,1),'s')
def plain(x):
    x=re.sub(r'(?s)<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->',' ',x)
    for _ in range(6): x=re.sub(r'\{\{[^{}]*\}\}',' ',x)
    x=re.sub(r'(?s)\{\|.*?\|\}',' ',x); x=re.sub(r'\[\[(?:File|Image|Category):[^\]]*\]\]',' ',x)
    x=re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]',r'\1',x); return re.sub(r"'{2,}|<[^>]+>",'',x)
full=[plain(x) for _,x in res]
for (m,t),(u,_),x in zip(items,res,full):
    if len(x)<4000 or u!=t: print('  check:',m,t,'->',u,len(x))
def story(x):
    keep=[]
    for sec in re.split(r'\n(?===[^=])',x):
        h=re.match(r'==\s*([^=]+?)\s*==',sec)
        if h and re.search(r'plot|synopsis|premise|story|setting|theme|summary|characters|overview|analysis',h[1],re.I): keep.append(sec)
    return '\n'.join(keep)
st=[story(x) for x in full]
print('no usable plot/theme section:',[t for (_,t),s in zip(items,st) if len(s)<300])
base=[s if len(s)>=300 else f[:3000] for s,f in zip(st,full)]
low=[' '.join(re.findall(r'\b[a-z]{3,}\b',s)) for s in base]
med=np.array([m for m,_ in items]); names=[t for _,t in items]
def sims(tx):
    X=TfidfVectorizer(stop_words='english',sublinear_tf=True,min_df=2,max_df=.5).fit_transform(tx); return (X@X.T).toarray()
for name,tx in [('whole article',full),('plot/theme only',base),('plot/theme, proper nouns removed',low)]:
    S=sims(tx); np.fill_diagonal(S,-1); top=np.argsort(-S,1)[:,:5]
    same=np.mean([(med[top[i]]==med[i]).mean() for i in range(60)])
    print(f'\n### {name}: top-5 in SAME medium = {same:.0%} (chance {14/59:.0%})')
    for q in ['Game of Thrones','Red Dead Redemption 2','Neuromancer']:
        i=names.index(q); print(' ',q)
        for m in T:
            if m!=med[i]: print('    ',m,[f'{names[j]} {S[i][j]:.2f}' for j in [j for j in np.argsort(-S[i]) if med[j]==m][:4]])
