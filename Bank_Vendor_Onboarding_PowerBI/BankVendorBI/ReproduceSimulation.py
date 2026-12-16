import json, csv, io, zlib, base64, math, itertools, uuid, pathlib, collections, zipfile, time
P=pathlib.Path(__file__).resolve().parent
S='https://developer.microsoft.com/json-schemas/fabric/'
def write(p,o):
 p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False),encoding='utf-8')
def schema(k,v): return S+'item/report/definition/'+k+'/'+v+'/schema.json'
vendors=[('Meridian','Meridian Client Services',23000,.19,.026,.978,900000,68,91,88,90,94,10,'Pass','Moderate'),('Apex','Apex Onboarding Solutions',21500,.24,.04,.965,990000,69,96,91,94,85,12,'Pass','Low'),('Northstar','Northstar Operations',19400,.29,.054,.947,930000,76,88,96,91,74,16,'Pending','Elevated')]
seasonal=[.90,.91,.96,.99,1.02,1.04,1.02,1.04,1.08,1.10,1.03,.91]
mixes=[('Simple',.83,.91),('Balanced',1,.88),('Complex',1.22,.84)]; volumes=list(range(1000,40001,500)); staffs=list(range(70,131,10)); slas=[2,3,5,7]
def rnd(x):return math.floor(x+.5)
cols=['Vendor','Complexity','Volume','Staffing','Demand Profile','MonthNo','Received','Capacity','Resolved','Elapsed Days','Manual Resolved','Exception Resolved','Open','Approved','Activated','Spend','Fixed Spend','FTR PPM']+[f'OnTime{s}' for s in slas]+[f'Overdue{s}' for s in slas]
# Each pathway has FIFO arrivals and fixed readiness. Select oldest ready head across pathways, with original tie order.
def sim(v,mix,vol,staff,profile):
 name,_,base,manual,exc,ftr,fixed,variable,*_=v; label,c,approval=mix; qs=[collections.deque() for _ in range(3)]; delay=[0 if name=='Meridian' else 1,2,5 if name=='Northstar' else 4]; manual*=c;exc*=c; ftr=rnd((ftr-(c-1)*.035)*1e6); day=0; total_received=total_done=0
 for i in range(12):
  received=rnd(vol*(seasonal[i] if profile=='Seasonal' else 1)); capacity=math.floor(base*staff/100*[.93,.97,1][min(i,2)]/c); done=elapsed=mr=er=0; ot=[0]*4
  for d in range(22):
   a=received*(d+1)//22-received*d//22; e=rnd(a*exc); r=rnd(a*manual)-e
   for k,qty in enumerate((a-r-e,r,e)):
    if qty: qs[k].append([day,qty])
   slots=capacity*(d+1)//22-capacity*d//22
   while slots:
    eligible=[k for k in range(3) if qs[k] and qs[k][0][0]+delay[k]<=day]
    if not eligible:break
    k=min(eligible,key=lambda k:(qs[k][0][0],k)); q=qs[k][0]; take=min(q[1],slots); age=day-q[0]+1
    q[1]-=take; slots-=take; done+=take;elapsed+=take*age;mr+=take*(k>0);er+=take*(k==2)
    for j,sla in enumerate(slas):
     if age<=sla:ot[j]+=take
    if q[1]==0:qs[k].popleft()
   day+=1
  backlog=sum(q[1] for route in qs for q in route); overdue=[sum(q[1] for route in qs for q in route if day-q[0]>sla) for sla in slas]; approved=rnd(done*approval); activated=rnd(approved*.99); f=rnd(fixed*staff/100)
  total_received+=received;total_done+=done;assert total_received-total_done==backlog and done<=capacity and activated<=approved<=done and er<=mr<=done and all(x<=done for x in ot) and all(x<=backlog for x in overdue)
  yield [name,label,vol,staff,profile,i+1,received,capacity,done,elapsed,mr,er,backlog,approved,activated,f+done*variable,f,ftr,*ot,*overdue]
# Precompute scenario grid; compressed data embedded in Power Query to avoid external file references.
buf=io.StringIO(); writer=csv.writer(buf,lineterminator='\n');writer.writerow(cols); default_rows=[]; count=0
for v,mix,vol,staff,prof in itertools.product(vendors,mixes,volumes,staffs,['Seasonal','Flat']):
 for row in sim(v,mix,vol,staff,prof):
  writer.writerow(row);count+=1
  if mix[0]=='Complex' and vol==18000 and staff==100 and prof=='Seasonal':default_rows.append(row)
raw=buf.getvalue().encode();print('rows',count,'raw',len(raw),flush=True)

(P / "Simulation.csv").write_bytes(raw)
print("Wrote Simulation.csv")
