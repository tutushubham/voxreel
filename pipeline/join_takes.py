"""Build one scene from the clearest sentences of several takes, joined only in the pauses between sentences.
join_takes.py out take1 "last words to keep" take2 "last words before we start" ["last words to keep" take3 ...]"""
import sys,json,numpy as np,soundfile as sf,torch,torchaudio
from faster_whisper import WhisperModel
ear=WhisperModel('small.en',device='cpu',compute_type='int8');low=lambda t:[''.join(c for c in x.lower() if c.isalnum()) for x in t.split()]
def after(p,ph):
    x,r=sf.read(p+'.wav',dtype='float32');a=torchaudio.functional.resample(torch.from_numpy(x),r,16000).numpy()
    W=[v for g in ear.transcribe(a,language='en',word_timestamps=True)[0] for v in g.words];h=[low(v.word)[0] for v in W];n=low(ph)
    i=next(i for i in range(len(h)) if h[i:i+len(n)]==n)+len(n)
    lo,hi=int((W[i-1].end-.15)*r),int((W[i].start+.25)*r);w=int(.12*r);e=np.cumsum(np.r_[0,x**2]);k=min(range(lo,hi-w,60),key=lambda k:e[k+w]-e[k])
    print(p[-6:],ph,'cut at',round((k+w/2)/r,2),'level',round(float(np.sqrt((e[k+w]-e[k])/w)),4));return k+w//2
out,*a=sys.argv[1:];parts=[];start=0;p=a.pop(0)
while a:
    x,r=sf.read(p+'.wav',dtype='float32');parts.append(x[start:after(p,a.pop(0))]);p=a.pop(0);start=after(p,a.pop(0)) 
x,r=sf.read(p+'.wav',dtype='float32');parts.append(x[start:]);y=np.concatenate(parts);sf.write(out+'.wav',y,r)
h=' '.join(s.text for s in ear.transcribe(torchaudio.functional.resample(torch.from_numpy(y),r,16000).numpy(),language='en')[0]);print(round(len(y)/r,1),h)
json.dump(dict(text=json.load(open(p+'.json'))['text'],heard=h,made_from=sys.argv[2:]),open(out+'.json','w'))
