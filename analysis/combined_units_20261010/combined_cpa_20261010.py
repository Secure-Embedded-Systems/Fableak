"""Four-way CPA on stored traces: register-only (L1), routing-only (L3), combined (L1+L3, and L1+L2+L3), subtract (L3|L1).
Combined is formed two ways: raw model units (the paper's uncalibrated sum) and z-scored (each layer scaled to unit variance).
Reuses the loaders of check_paper_claims.py. Writes combined_cpa_20261010.json and .md. No simulation."""
from pathlib import Path
import importlib.util,json,re,sys
import numpy as np
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]; ART=ROOT
spec=importlib.util.spec_from_file_location('aescore',ART/'aes_naive_sca_L1L2L3_2026-07-27/sca/aescore.py')
aes=importlib.util.module_from_spec(spec);spec.loader.exec_module(aes)
def welch_max(y,bits):
 y=np.asarray(y,float);vals=[]
 for b in bits.T:
  u=y[b.astype(bool)];v=y[~b.astype(bool)];den=np.sqrt(u.var(ddof=1)/len(u)+v.var(ddof=1)/len(v))
  vals.append(abs((u.mean()-v.mean())/den) if den else 0.)
 return float(max(vals))
def rank(y,H,key):
 y=np.asarray(y,float);yc=y-y.mean();hc=H.astype(float)-H.mean(axis=1,keepdims=True)
 den=np.linalg.norm(hc,axis=1)*np.linalg.norm(yc)
 c=np.divide(abs(hc@yc),den,out=np.zeros(H.shape[0]),where=den>0)
 return int(np.count_nonzero(c>c[key])),float(c[key])
def cpa(y,H,key):
 rs=[];cs=[]
 for i in range(16):
  r,c=rank(y if y.ndim==1 else y[:,i],H[i],int(key[i]));rs.append(r);cs.append(c)
 return {'rank0':int(sum(r==0 for r in rs)),'mean_rank':round(float(np.mean(rs)),2),'mean_correct_r':round(float(np.mean(cs)),3),'ranks':rs}
def residual(y,X):
 X=np.asarray(X,float).reshape(len(y),-1);D=np.column_stack([np.ones(len(y)),X]);return y-D@np.linalg.lstsq(D,y,rcond=None)[0]
def z(x): x=np.asarray(x,float); return (x-x.mean(0))/x.std(0)
out={}
# ---------- AES, placement one, N=2159, last-round window
nm=json.loads((ART/'aes_naive_sca_L1L2L3_2026-07-27/netmap.json').read_text());keys=sorted(nm)
w1=np.array([.77 if nm[k]['cell']=='FF' and nm[k]['net'].startswith('aes_core.sbb_i[') else 0 for k in keys])
w2=np.array([0 if nm[k]['cell']=='FF' else (1 if nm[k]['cell']=='LUT' else 2.90) for k in keys])
w3=np.array([0 if nm[k]['cell']=='FF' else nm[k]['c_route'] for k in keys])
with np.load(ART/'aes_naive_sca_L1L2L3_2026-07-27/data/rounds_archive.npz',allow_pickle=True) as d:
 T2=d['T2'][:,11,:].astype(float);T3=d['T3'][:,11,:].astype(float);ct=np.array([list(bytes.fromhex(str(x))) for x in d['ct']],int)
k10=np.frombuffer(aes.key_expansion(aes.KEY_CW305)[10],dtype=np.uint8)
H=[aes.HW[aes.NP_INV[ct[:,i][None,:]^np.arange(256)[:,None]]^ct[:,aes.SR_SRC[i]][None,:]] for i in range(16)]
xor=np.column_stack([aes.NP_INV[ct[:,i]^k10[i]]^ct[:,aes.SR_SRC[i]] for i in range(16)])
bits=np.stack([(xor[:,i]>>b)&1 for i in range(16) for b in range(8)],axis=1)
P1=T2@w1;P2=T2@w2;P3=T3@w3
cases={'register-only L1':P1,'cell-only L2':P2,'routing-only L3':P3,
 'combined L1+L3, model units':P1+P3,'combined L1+L3, z-scored':z(P1)+z(P3),
 'combined L1+L2+L3, model units':P1+P2+P3,'combined L1+L2+L3, z-scored':z(P1)+z(P2)+z(P3),
 'subtract L3|L1 (same-sample)':residual(P3,P1)}
out['AES_placement1_N2159']={k:dict(cpa(v,H,k10),max_t=round(welch_max(v,bits),2)) for k,v in cases.items()}
out['AES_placement1_N2159']['variance_ratio_L3_to_raw_sum']=float(P3.var()/(P1+P3).var())
out['AES_placement1_N2159']['variance_details']={'var_L1':float(P1.var()),'var_L3':float(P3.var()),'cov_L1_L3':float(np.mean((P1-P1.mean())*(P3-P3.mean()))),'std_L1_over_std_L3':float(P1.std()/P3.std()),'note':'Variance of the sum includes twice the covariance. The ratio is not an additive variance share or a physical power fraction.'}
out['AES_placement1_N2159']['r_L1_L3']=round(float(np.corrcoef(P1,P3)[0,1]),3)
# ---------- PRINCE, both placements, N=1000, cone per nibble
SBOX=np.array([11,15,3,2,10,12,9,1,6,7,8,0,14,5,13,4]);kk=0xfedcba9876543210
for label,base in [('PRINCE_placement1_N1000','prince'),('PRINCE_placement2_N1000','prince_seed2')]:
 with np.load(ART/base/'build/n1000_l2.npz',allow_pickle=True) as d: T2=d['Tcone'].astype(float);L1=d['S'][:,0].astype(float);pts=d['pts']
 with np.load(ART/base/'build/n1000_l3.npz',allow_pickle=True) as d: T3=d['Tcone'].astype(float);assert np.array_equal(pts,d['pts'])
 plain=np.column_stack([((pts>>np.uint64(4*i))&np.uint64(15)).astype(int) for i in range(16)]);key=np.array([(kk>>(4*i))&15 for i in range(16)])
 H=[np.array([np.array([bin(int(x)).count('1') for x in SBOX[plain[:,i]^g]^SBOX[0]]) for g in range(16)]) for i in range(16)]
 bit=np.stack([((SBOX[plain[:,i]^key[i]]^SBOX[0])>>b)&1 for i in range(16) for b in range(4)],axis=1)
 P2=T2.reshape(-1,16,4).sum(2);P3=7536*T3.reshape(-1,16,4).sum(2);L1m=np.repeat(L1[:,None],16,1)
 cases={'register-only L1 (whole design)':L1m,'cell-only L2 (cone)':P2,'routing-only L3 (cone)':P3,
  'combined L1+L3, model units':L1m+P3,'combined L1+L3, z-scored':z(L1m)+z(P3),
  'combined L1+L2+L3, model units':L1m+P2+P3,'combined L1+L2+L3, z-scored':z(L1m)+z(P2)+z(P3),
  'combined L2+L3, z-scored':z(P2)+z(P3),
  'subtract L3|L1 (same-sample)':np.column_stack([residual(P3[:,i],L1) for i in range(16)])}
 out[label]={k:dict(cpa(v,H,key),max_t=round(welch_max(v[:,0] if v.ndim>1 and np.allclose(v[:,0],v[:,1]) else v.sum(1),bit),2)) for k,v in cases.items()}
 out[label]['variance_ratio_L3_to_raw_sum_nibble0']=float(P3[:,0].var()/(L1+P3[:,0]).var())
out['protocol']={'scope':'Full-data CPA at N=2159 for AES placement one and N=1000 for each PRINCE placement; no held-out combination weights or trace-count sweep for these sums. Distinct from the 200-training/800-test profiled diagnostic.', 'sums':'Uncalibrated layer sums and equal-unit-variance sums. Per-nibble PRINCE register value is whole-design L1; routing value covers four selected S-box output nets.', 'variance_ratio':'Var(P3)/Var(P1+P3) includes neither a covariance allocation nor physical calibration; it is not a variance share.', 'TVLA':'PRINCE cone rows use summed 16-nibble activity, while L1 uses the whole-design register scalar. These are not the whole-design cell/routing TVLA rows in the paper.'}
json.dump(out,open(HERE/'combined_cpa_20261010.json','w'),indent=1)
lines=['# Four-way CPA on stored traces (2026-10-10)','','Combined = sum of layer estimates; "model units" is the uncalibrated sum, "z-scored" gives each layer unit variance. PRINCE cell/routing/combined TVLA uses the sum over selected output nets of all 16 S-boxes. It does not observe every component in the cone or the whole-design routing set.','']
for sec,res in out.items():
 if sec=='protocol':continue
 lines+=['## '+sec,'','| Trace | Units at rank 0 | Mean rank | Mean correct-key absolute correlation | Maximum absolute t |','|---|---|---|---|---|']
 for k,v in res.items():
  if isinstance(v,dict) and 'rank0' in v: lines.append(f"| {k} | {v['rank0']}/16 | {v['mean_rank']} | {v['mean_correct_r']} | {v['max_t']} |")
 extra={k:v for k,v in res.items() if not isinstance(v,dict)}
 if extra: lines.append(''); lines.append('; '.join(f'{k} = {v}' for k,v in extra.items()))
 lines.append('')
open(HERE/'combined_cpa_20261010.md','w').write('\n'.join(lines)); print('\n'.join(lines))
