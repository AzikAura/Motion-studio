import json, subprocess, numpy as np
W=json.load(open('words.json'))
starts={0:0.55,1:2.0,5:6.6,11:12.25,17:16.25,22:20.25,27:24.25,33:28.3,37:32.4,44:36.8,50:42.3,53:45.2,56:50.0,58:52.0,60:53.6,65:55.9,69:58.2}
SR=48000
raw=subprocess.run(['ffmpeg','-v','error','-i','vo.mp3','-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
x=np.frombuffer(raw,np.float32)
out=np.zeros(int(60*SR),np.float32)
keys=sorted(starts); placed=[]
for k,i in enumerate(keys):
    j=keys[k+1] if k+1<len(keys) else len(W)
    s0=W[i]['s']-0.06
    nxt=W[j]['s'] if j<len(W) else len(x)/SR
    s1=min(nxt-0.05,W[j-1]['e']+0.35)
    seg=x[int(s0*SR):int(s1*SR)].copy()
    f=int(0.01*SR); seg[:f]*=np.linspace(0,1,f); seg[-f:]*=np.linspace(1,0,f)
    d=starts[i]-0.06; a=int(d*SR); out[a:a+len(seg)]+=seg
    off=starts[i]-W[i]['s']
    for w in W[i:j]: placed.append({'w':w['w'],'s':round(w['s']+off,3),'e':round(w['e']+off,3)})
    print(i,W[i]['w'],f"{starts[i]:.2f}->{starts[i]+s1-s0-0.06:.2f}")
json.dump(placed,open('words_placed.json','w'),ensure_ascii=False)
subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','vo_placed.wav'],input=out.tobytes())
