"""Post hoc scope check, preserving the preregistered upstream result."""
from checks import *

LIMIT="""from click.utils import _make_default_short_help

def test_literal_limit():
    assert len(_make_default_short_help('ab cd', 2)) <= 2
"""

def limit(key):
    ref=key=='reference'
    patch=None if ref else read(calls/('5-'+key+'.json'))['text']
    result=check(4,fixed=ref,patch=patch,probe=LIMIT)
    return key,[result['status'],result['record']]

if __name__=='__main__':
    keys=['reference']+sorted(x.stem[2:] for x in calls.glob('5-repair*.json'))
    with ThreadPoolExecutor(3) as pool:
        data=dict(pool.map(limit,keys))
    path=D/'sensitivity.json'
    if path.exists():
        assert read(path)==data
    else:
        save(path,data)
    print({k:v[0] for k,v in data.items()})
