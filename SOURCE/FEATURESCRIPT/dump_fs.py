import json
src=open("firefly4.py").read()
exec(src[src.index("# %% CELL 2"):src.index("SHOOT = dict(")].replace('USE_VENDOR_CAD = True','USE_VENDOR_CAD = False'))
sg=1; mx,mz=MOTOR_XZ
nodes=side_plate_nodes(sg); pts=[(x,y) for x,y,r in nodes]
edges=set()
for t in Delaunay(pts).simplices:
    for i,j in ((0,1),(1,2),(0,2)):
        a,b=sorted((int(t[i]),int(t[j])))
        if math.dist(pts[a],pts[b])<=140: edges.add((a,b))
circ=[(-104, ZR1+6, 6), (56, ZR1+6, 6), (*WC, 14), (mx, mz, 19)] + [(*b, 8) for b in BR] + [(*g, 6) for g in GUARD_SCREWS] + [(*pin_at(a, o), 7) for a in PIN_A for o in (-1, RAMP_FLOAT+1)]
d=dict(zmin=ZR1, hull=[[round(v,3) for v in c] for c in circ], nodes=[[round(v,3) for v in n] for n in nodes], edges=sorted(edges),
 wc=[round(WC[0],3),round(WC[1],3)], motor=[round(mx,3),round(mz,3)], dir=[_dir[0]/_n,_dir[1]/_n],
 holes=[[round(b[0],3),round(b[1],3)] for b in BR+GUARD_SCREWS],
 slots=[[[round(v,3) for v in pin_at(a,0)],[round(v,3) for v in pin_at(a,RAMP_FLOAT)]] for a in PIN_A],
 anchors=[[round(v,3) for v in add(pin_at(a,0),N_,32)] for a in PIN_A], legs=[[round(v,3) for v in q] for q in LEGS],
 feet=[[x, ZR1] for x,y in FOOT_H if y>0], Y0=Y0, T=SIDE_T)
json.dump(d,open("sideplate_data.json","w")); print(json.dumps(d)[:3000])
