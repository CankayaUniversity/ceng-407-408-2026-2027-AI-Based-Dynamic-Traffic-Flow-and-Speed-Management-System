import json, math, sys
def utm36(lon, lat):
    a=6378137.0; f=1/298.257223563; k0=0.9996; e2=f*(2-f); ep2=e2/(1-e2)
    lon0=math.radians(33); phi=math.radians(lat); lam=math.radians(lon)
    N=a/math.sqrt(1-e2*math.sin(phi)**2); T=math.tan(phi)**2; C=ep2*math.cos(phi)**2; A=math.cos(phi)*(lam-lon0)
    e4=e2*e2; e6=e4*e2
    M=a*((1-e2/4-3*e4/64-5*e6/256)*phi-(3*e2/8+3*e4/32+45*e6/1024)*math.sin(2*phi)+(15*e4/256+45*e6/1024)*math.sin(4*phi)-(35*e6/3072)*math.sin(6*phi))
    x=k0*N*(A+(1-T+C)*A**3/6+(5-18*T+T*T+72*C-58*ep2)*A**5/120)+500000
    y=k0*(M+N*math.tan(phi)*(A*A/2+(5-T+9*C+4*C*C)*A**4/24+(61-58*T+T*T+600*C-330*ep2)*A**6/720))
    return x, y
d = json.load(open(sys.argv[1]))
P = {e["id"]: utm36(e["lon"], e["lat"]) for e in d["elements"] if e["type"] == "node"}
ways = [e for e in d["elements"] if e["type"] == "way" and e["tags"].get("oneway") in ("yes","1")]
starts, ends = {}, {}
for w in ways:
    starts.setdefault(w["nodes"][0], []).append(w); ends.setdefault(w["nodes"][-1], []).append(w)
def nearest(pt):
    best=None
    for w in ways:
        for i,n in enumerate(w["nodes"]):
            dd=math.dist(P[n],pt)
            if best is None or dd<best[0]: best=(dd,w,i)
    return best
def heading(w):
    a,b=P[w["nodes"][0]],P[w["nodes"][-1]]; return math.atan2(b[1]-a[1],b[0]-a[0])
def angdiff(a,b): return abs((a-b+math.pi)%(2*math.pi)-math.pi)
out={}
# EAST: walk backwards from the start of the demo east route
dd,w,i=nearest((475044.83,4417297.86)); print("east anchor", round(dd,1), w["id"], w["tags"].get("lanes"))
pts=[P[n] for n in w["nodes"][:i+1]]; L=0; cur=w; seen={w["id"]}; info=[]
while True:
    prev=[x for x in ends.get(cur["nodes"][0],[]) if x["id"] not in seen]
    if not prev: break
    prev.sort(key=lambda x: angdiff(heading(x),heading(cur)))
    cur=prev[0]; seen.add(cur["id"])
    pts=[P[n] for n in cur["nodes"][:-1]]+pts
    info.append((cur["id"],cur["tags"].get("lanes"),cur["tags"].get("maxspeed"),cur["tags"].get("ref")))
L=sum(math.dist(a,b) for a,b in zip(pts,pts[1:])); print("east upstream length m", round(L), "ways", len(info))
print("lanes along:", [x[1] for x in info][:60])
print("maxspeed:", sorted(set(str(x[2]) for x in info)))
out["east"]=pts
# WEST: walk forward from the end of the demo west route
dd,w,i=nearest((475006.07,4417324.98)); print("west anchor", round(dd,1), w["id"])
pts=[P[n] for n in w["nodes"][i:]]; cur=w; seen={w["id"]}
while True:
    nxt=[x for x in starts.get(cur["nodes"][-1],[]) if x["id"] not in seen]
    if not nxt: break
    nxt.sort(key=lambda x: angdiff(heading(x),heading(cur))); cur=nxt[0]; seen.add(cur["id"])
    pts=pts+[P[n] for n in cur["nodes"][1:]]
print("west downstream length m", round(sum(math.dist(a,b) for a,b in zip(pts,pts[1:]))))
out["west"]=pts
json.dump(out, open(sys.argv[2],"w"))
