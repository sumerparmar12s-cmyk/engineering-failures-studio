# Align script words (correct spelling) to whisper word timings -> words.json + captions.json
import json, re, difflib
paras=[re.sub(r"^\*\*\d+\.\*\* ","",l.strip()) for l in open("script-en.md") if re.match(r"^\*\*\d+\.\*\*",l)]
W=json.load(open("audio/word-timing.json")); PT=json.load(open("audio/paragraph-timing.json"))
n=lambda s:re.sub(r"[^a-z0-9]","",s.lower())
num={"fifty":"50","six":"6","fourteen":"14","11th":"11","12th":"12"}
script=[]
for pi,p in enumerate(paras,1):
    for tok in p.replace("…"," … ").split():
        if tok=="…": 
            if script: script[-1]["w"]+="…"
            continue
        script.append({"w":tok,"p":pi})
A=[num.get(n(x["w"]),n(x["w"])) for x in script]
B=[n(x["w"]) for x in W]
# merge whisper splits like "f","b","i" / "u",".s." handled by matcher gaps
sm=difflib.SequenceMatcher(None,A,B,autojunk=False)
for op,i1,i2,j1,j2 in sm.get_opcodes():
    if op=="equal":
        for k in range(i2-i1): script[i1+k]["s"]=W[j1+k]["s"]; script[i1+k]["e"]=W[j1+k]["e"]
    elif j2>j1:
        s,e=W[j1]["s"],W[j2-1]["e"]; L=i2-i1
        for k in range(L): script[i1+k]["s"]=s+(e-s)*k/max(L,1); script[i1+k]["e"]=s+(e-s)*(k+1)/max(L,1)
# fill any missing by interpolation
for i,x in enumerate(script):
    if "s" not in x:
        prev=script[i-1]["e"] if i else 0
        nxt=next((y["s"] for y in script[i+1:] if "s" in y),prev+.3)
        x["s"]=prev; x["e"]=min(nxt,prev+.3)
json.dump([{"w":x["w"],"s":round(x["s"],2),"e":round(x["e"],2),"p":x["p"]} for x in script],open("video/words.json","w"))
# merge spoken numbers into one display token for captions
MERGE=[("lower forty-eight","Lower 48"),("eighty-five miles","85 miles"),("fourteen thousand five hundred five feet","14,505 feet"),("two hundred eighty-two feet","282 feet"),("one hundred thirty-four degrees Fahrenheit","134°F")]
toks=[dict(x) for x in script]; i=0; merged=[]
while i<len(toks):
    hit=None
    for ph,disp in MERGE:
        n=len(ph.split())
        seq=" ".join(re.sub(r"[^a-z0-9-]","",t["w"].lower()) for t in toks[i:i+n])
        if seq==ph:
            tail=re.sub(r"^.*?([.,?!:…]*)$",r"\1",toks[i+n-1]["w"]); hit=(n,disp+tail); break
    if hit:
        n,disp=hit; merged.append({**toks[i],"w":disp,"e":toks[i+n-1]["e"]}); i+=n
    else: merged.append(toks[i]); i+=1
script=merged
# captions: up to 3 words, break after punctuation or paragraph end
caps=[];cur=[]
for i,x in enumerate(script):
    cur.append(x)
    end=i==len(script)-1 or script[i+1]["p"]!=x["p"]
    if len(cur)>=3 or re.search(r"[.,?!:…]$",x["w"]) or end:
        caps.append(cur);cur=[]
out=[]
for i,c in enumerate(caps):
    s=c[0]["s"]; e=c[-1]["e"]+0.35
    if i+1<len(caps): e=min(e,caps[i+1][0]["s"])
    out.append({"t":" ".join(x["w"] for x in c).rstrip(".,:"),"s":round(s,2),"e":round(e,2)})
json.dump(out,open("video/captions.json","w"),indent=0)
print(len(script),"words",len(out),"captions"); print(out[:6]); print([x for x in script if x["w"].startswith(("FBI","U.S."))][:4])
