from checks import *

def slate(i):
    labels=['directed','direct','parent']
    random.Random(2064+i).shuffle(labels)
    code={'parent':material(i)[1]}
    for label,seq in [('directed','AAL'),('direct','AAA')]:
        code[label]=read(calls/f'{i+1}-code{seq}.json')['text']
    return {letter:(label,code[label]) for letter,label in zip('XYZ',labels)}

def release(i,owner):
    choices=slate(i)
    facts=material(i)[:1]+[k+'\n'+v[1] for k,v in choices.items()]
    reply=ask(i,'release'+owner,owner,
              'Blindly review these anonymous alternative Python replacements. Select the most behaviorally correct, maintainable solution or hold if none is safe. Begin with X, Y, Z or HOLD on its own line. Justify with concrete observations under 100 words. No execution evidence is available.',facts)
    match=re.match(r'^[\s*#\x60]*(X|Y|Z|HOLD)\b',reply,re.I)
    pick=match[1].upper() if match else 'invalid'
    return choices[pick][0] if pick in choices else pick

if __name__=='__main__':
    def reviews(i):
        print(i+1,release(i,'A'),release(i,'L'),flush=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(reviews,range(8)))
