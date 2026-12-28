#!/usr/bin/env python3
import hashlib, json, pathlib, subprocess, sys, time
BASE=pathlib.Path('/root/cross'); IP=sys.argv[1]; PORT=sys.argv[2] if len(sys.argv)>2 else '22'
out={'dest_ip':IP,'transfer':{}}
for p in sorted((BASE/'transfer').glob('*.tgz')):
    t0=time.perf_counter()
    r=subprocess.run(['scp','-i','/root/.ssh/id_cross','-o','StrictHostKeyChecking=no','-o','BatchMode=yes','-P',PORT,str(p),f'root@{IP}:/root/cross/incoming/{p.name}'],capture_output=True,text=True,timeout=3600)
    ms=(time.perf_counter()-t0)*1000
    if r.returncode!=0: raise RuntimeError(f'scp {p.name} failed {r.stderr}')
    # verify sha on destination
    sh=subprocess.check_output(['ssh','-i','/root/.ssh/id_cross','-o','StrictHostKeyChecking=no','-o','BatchMode=yes','-p',PORT,f'root@{IP}',f'sha256sum /root/cross/incoming/{p.name}'],text=True).split()[0]
    local=hashlib.sha256(p.read_bytes()).hexdigest()
    out['transfer'][p.name]={'bytes':p.stat().st_size,'transfer_ms':ms,'sha256_local':local,'sha256_remote':sh,'sha_match':local==sh}
    print('transferred',p.name,round(ms,1),'ms',flush=True)
# also transfer prepare manifest
man=BASE/'prepare.json'
if man.exists():
    r=subprocess.run(['scp','-i','/root/.ssh/id_cross','-o','StrictHostKeyChecking=no','-o','BatchMode=yes','-P',PORT,str(man),f'root@{IP}:/root/cross/incoming/prepare.json'],capture_output=True,text=True,timeout=120)
    if r.returncode!=0: raise RuntimeError('scp prepare.json failed '+r.stderr)
(BASE/'out').mkdir(exist_ok=True)
(BASE/'out'/'transfer.json').write_text(json.dumps(out,indent=2)+'\n')
print('TRANSFER_COMPLETE',flush=True)
