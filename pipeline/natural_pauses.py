"""Keep the natural rhythm: short pauses stay as they are, long ones shrink but stay longer than short ones."""
import numpy as np
def breathe(x,r,start=.4,slope=.4,top=.75,edge=.05,end=.45,thr=.012):
    h=int(.01*r);k=len(x)//h;q=np.array([np.sqrt(np.mean(x[i*h:(i+1)*h]**2)) for i in range(k)])<thr;out=np.zeros(0,'float32');i=0;f=int(.012*r)
    while i<k:
        j=i
        while j<k and q[j]==q[i]: j+=1
        s=x[i*h:j*h if j<k else len(x)]
        if q[i]:
            d=len(s)/r;w=edge if i==0 else end if j>=k else d if d<start else min(top,start+(d-start)*slope)
            n=int(w*r)
            if n<len(s):
                a=n//2;b=n-a;g=min(f,a,len(s)-b);c=np.linspace(0,1,g,dtype='float32');L=len(s)
                s=np.r_[s[:a-g],s[a-g:a]*(1-c)+s[L-b-g:L-b]*c,s[L-b:]]   # soft join, so the cut can't be heard
            elif j>=k: s=np.r_[s,np.zeros(n-len(s),'float32')]
        out=np.r_[out,s];i=j
    return out.astype('float32')
