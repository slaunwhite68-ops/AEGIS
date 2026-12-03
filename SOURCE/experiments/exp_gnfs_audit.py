import sys, os, time, csv, json, math, statistics, secrets, random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,".."))
DATA=os.path.join(HERE,"..","..","data"); os.makedirs(DATA,exist_ok=True)
def write_csv(name,rows):
    with open(os.path.join(DATA,name),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

"""GNFS feasibility audit with verified anchors (see REFERENCES.md):
RSA-240 (795 bit): ~900 core-years = 800 sieving + 100 matrix (Xeon Gold 6130 2.1GHz, CADO-NFS)
RSA-250 (829 bit): ~2700 core-years = 2450 sieving + 250 matrix (same hardware, software, team)
RSA-768 (768 bit, 2009): ~2000 core-years, 2.2GHz Opteron, different software era.
L_N[1/3,c] = exp((c+o(1)) (lnN)^(1/3) (lnlnN)^(2/3)), c0=(64/9)^(1/3)."""
def E(b):
    x=b*math.log(2); return x**(1/3)*math.log(x)**(2/3)
c0=(64/9)**(1/3)
A={795:(900,800,100),829:(2700,2450,250),768:(2000,None,None)}
rows=[]
pred=math.exp(c0*(E(829)-E(795))); act=A[829][0]/A[795][0]
c_eff=math.log(act)/(E(829)-E(795))
rows.append(dict(item="RSA-250/RSA-240 ratio",value_actual=act,value_L13_c0=pred,note="same hardware+software; c_eff=%.3f vs c0=%.3f"%(c_eff,c0)))
rows.append(dict(item="sieving ratio 250/240",value_actual=A[829][1]/A[795][1],value_L13_c0=pred,note=""))
rows.append(dict(item="matrix ratio 250/240",value_actual=A[829][2]/A[795][2],value_L13_c0="",note="LA ~ dim^2: heuristic exponent 2*beta, beta=(8/9)^(1/3)"))
beta=(8/9)**(1/3)
for tgt in (1024,2048):
    for label,c in (("c0",c0),("c_eff(240->250)",c_eff),("c0-5%",0.95*c0),("c0+5%",1.05*c0)):
        cy=A[829][0]*math.exp(c*(E(tgt)-E(829)))
        rows.append(dict(item=f"RSA-{tgt} core-years from RSA-250, {label}",value_actual="",value_L13_c0=cy,note="heuristic extrapolation"))
    dim_ratio=math.exp(beta*(E(tgt)-E(829)))
    rows.append(dict(item=f"matrix dimension ratio {tgt}/829 (heuristic L[1/3,beta])",value_actual="",value_L13_c0=dim_ratio,note="absolute size not sourced"))
    rows.append(dict(item=f"LA core-years {tgt} (250cy x L[1/3,2beta] ratio)",value_actual="",value_L13_c0=250*math.exp(2*beta*(E(tgt)-E(829))),note="heuristic"))
pred768=A[829][0]*math.exp(c0*(E(768)-E(829)))
rows.append(dict(item="RSA-768 predicted from RSA-250",value_actual=2000,value_L13_c0=pred768,note="different hardware/software era: not a controlled anchor"))
for r in rows: print(r)
write_csv("gnfs_audit.csv",rows)
