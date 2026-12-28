#!/usr/bin/env python3
import json, time, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import driver424 as D
out=Path(__file__).resolve().parents[1]/'out/campaign/teardown.json'
hosts=[]; total=0.0
for name,cfg in D.HOSTS.items():
    sf=D.state_file(name); assert sf.exists(), name
    st=json.loads(sf.read_text()); end=st.get('deleted',time.time())
    h=max(0,(end-st['created'])/3600); price=D.PRICE.get(st['type'],0.108); c=h*price; total+=c
    code,_=D.api('GET',f"/linode/instances/{st['id']}")
    assert code==404, (name,st['id'],code)
    e={'id':st['id'],'label':st['label'],'type':st['type'],'status':'deleted','verified_http_404':True,'created':st['created'],'deleted':st.get('deleted'),'hours':round(h,3),'volume':None}
    if st.get('volume'):
        v=st['volume']; vh=max(0,(v.get('deleted',end)-v['created'])/3600); vc=vh*v['size']*D.VOLUME_PRICE_PER_GB_HOUR; total+=vc
        vcode,_=D.api('GET',f"/volumes/{v['id']}"); assert vcode==404
        e['volume']={'id':v['id'],'size_gb':v['size'],'status':'deleted','verified_http_404':True,'hours':round(vh,3),'estimated_usd':round(vc,3)}
    hosts.append(e)
data={'campaign':'20261229-v4240-competitive-benchmark','hosts':hosts,'deleted_verified_http_404':True,'active_campaign_hosts':[],
      'price_basis_usd_per_hour':{'g6-dedicated-4':D.PRICE['g6-dedicated-4'],'g6-dedicated-8':D.PRICE['g6-dedicated-8']},
      'volume_price_basis_usd_per_gb_month':0.10,'total_estimated_usd':round(total,2),
      'note':'All four campaign Linodes and the 1 TiB volume were deleted with authenticated HTTP 404 verification. Dedicated-CPU hosts were used; g6-dedicated-16 was unavailable under the account plan limit when provisioning was attempted, so the large-project host used g6-dedicated-8 plus the 1 TiB volume. Unrelated active infrastructure belonging to other concurrent sessions was not touched.'}
out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(data,indent=2)+'\n')
print('teardown written',out,data['total_estimated_usd'])
