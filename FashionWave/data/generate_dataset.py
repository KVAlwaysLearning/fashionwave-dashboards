import numpy as np, pandas as pd
rng=np.random.default_rng(42)
start,end=pd.Timestamp('2024-12-01'),pd.Timestamp('2026-11-30')
days=pd.date_range(start,end,freq='D')
# products
cats={'Clothing':(['T-Shirt','Shirt','Jeans','Kurta','Dress','Jacket','Saree','Trousers','Hoodie','Shorts','Skirt','Blazer','Leggings','Sweater','Ethnic Set'],(399,3499),(0.45,0.62)),
      'Accessories':(['Belt','Wallet','Handbag','Sunglasses','Watch','Scarf','Cap','Earrings','Backpack','Socks Pack'],(199,2999),(0.30,0.48)),
      'Shoes':(['Sneakers','Formal Shoes','Sandals','Loafers','Sports Shoes','Heels','Flip Flops','Boots','Kolhapuri','Slip-ons'],(499,4999),(0.58,0.74))}
prods=[];pid=1001
for c,(names,(lo,hi),(clo,chi)) in cats.items():
    for n in names:
        for v in range(2):
            price=round(rng.uniform(lo,hi)/10)*10-1
            ratio=rng.uniform(clo,chi)
            prods.append(dict(ProductID=f'P{pid}',Category=c,UnitPrice=float(price),CostPerUnit=round(price*ratio,2),pop=rng.lognormal(0,0.6)))
            pid+=1
P=pd.DataFrame(prods)
# make a few weak items: thin margin + low popularity
weak=P.sample(6,random_state=1).index
P.loc[weak,'CostPerUnit']=(P.loc[weak,'UnitPrice']*rng.uniform(0.80,0.88,len(weak))).round(2)
P.loc[weak,'pop']*=0.35
catw={'Clothing':1.6,'Accessories':1.0,'Shoes':0.8}
P['w']=P['pop']*P['Category'].map(catw); P['w']/=P['w'].sum()
# stores
S=pd.DataFrame({'StoreID':[f'S{i:02d}' for i in range(1,51)]})
S['traffic']=rng.uniform(0.8,1.25,50)
under=['S07','S13','S22','S36','S44']
S.loc[S.StoreID.isin(under),'traffic']=rng.uniform(0.45,0.6,5)
S['disc_bias']=0.0; S.loc[S.StoreID.isin(under),'disc_bias']=1.0
S['cash_bias']=np.where(S.StoreID.isin(under),0.2,0.0)
def festival(d):
    m,dd=d.month,d.day
    if (m==10 and dd>=15) or (m==11 and dd<=15): return 1.6,'diwali'
    if (m==12 and dd>=20) or (m==1 and dd<=2): return 1.35,'xmas'
    if m in (1,7) and 5<=dd<=25: return 1.25,'eoss'
    if m==3 and 5<=dd<=20: return 1.15,'holi'
    if m==4 and 5<=dd<=15: return 1.15,'eid'
    return 1.0,None
rows=[];inv=500000
base_tx=1.55  # avg invoices per store per day
for d in days:
    wk=d.dayofweek>=5
    fmult,fest=festival(d)
    month_trend=1+0.06*((d-start).days/730)
    for s in S.itertuples():
        lam=base_tx*s.traffic*fmult*month_trend*(1.04 if wk else 1.0)
        for _ in range(rng.poisson(lam)):
            inv+=1
            ret=rng.random()<(0.52 if wk else 0.64)
            ctype='Returning' if ret else 'New'
            nlines=rng.choice([1,2,3,4],p=[0.55,0.28,0.12,0.05]) if ret else rng.choice([1,2,3],p=[0.72,0.22,0.06])
            hour=int(rng.choice(range(10,22)))
            ts=d+pd.Timedelta(hours=hour,minutes=int(rng.integers(0,60)))
            # discount
            p0=[0.42,0.18,0.16,0.10,0.07,0.04,0.025,0.005]
            if wk: p0=[0.28,0.14,0.16,0.14,0.12,0.08,0.06,0.02]
            if fest: p0=[0.20,0.12,0.16,0.16,0.14,0.10,0.10,0.02]
            if s.disc_bias: p0=[0.18,0.10,0.14,0.16,0.16,0.12,0.11,0.03]
            p0=np.array(p0)/sum(p0)
            levels=[0,5,10,15,20,25,30,'over']
            yr=d.year+(d.month-1)/12
            dig=0.35+0.12*(yr-2024.9)
            pm=rng.choice(['Cash','Card','Digital'],p=np.array([max(0.12,0.32-0.10*(yr-2024.9))+s.cash_bias,0.33,dig])/ (max(0.12,0.32-0.10*(yr-2024.9))+s.cash_bias+0.33+dig))
            for idx in rng.choice(len(P),size=nlines,replace=False,p=P['w']):
                pr=P.iloc[idx]
                lv=levels[rng.choice(8,p=p0)]
                disc=float(rng.choice([35,40,50])) if lv=='over' else float(lv)
                q=int(rng.choice([1,1,1,2,2,3])) + (1 if disc>=20 and rng.random()<0.25 else 0)
                if pr.Category=='Shoes': q=min(q,2)
                rows.append([f'INV{inv}',ts,s.StoreID,pr.ProductID,pr.Category,q,pr.UnitPrice,disc,pr.CostPerUnit,ctype,pm])
df=pd.DataFrame(rows,columns=['InvoiceNo','Date','StoreID','ProductID','Category','Quantity','UnitPrice','Discount','CostPerUnit','CustomerType','PaymentMode'])
# data quality issues
n=len(df)
df.loc[rng.choice(n,25,replace=False),'Discount']=np.nan
df.loc[rng.choice(n,30,replace=False),'CustomerType']=np.nan
df=df.sort_values('Date').reset_index(drop=True)
df.to_csv('fashionwave_sales.csv',index=False)
P.drop(columns=['pop','w']).to_csv('products_ref.csv',index=False)
print(len(df), df.InvoiceNo.nunique())
