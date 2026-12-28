#!/usr/bin/env python3
"""Fast synthetic large-project generator without per-page context files (content+template deps only)."""
import argparse, json, multiprocessing as mp, os, pathlib, shutil, time
PROFILES={
 'nhm': dict(prefix='specimens',shards=1,title=lambda i:f'Specimen {i} Author, 1900'),
 'smithsonian': dict(prefix='r',shards=256,title=lambda i:''),
}
TEMPLATE="""<!doctype html>
<html><head>@input('templates/partials/head.html')</head><body>
@input('templates/partials/header.html')
<main><h1>$[html_escape(page.title)]</h1><p>$[html_escape(page.name)]</p>@content</main>
@input('templates/partials/footer.html')
</body></html>
"""
def name_for(p,i):
    if p['shards']==1: return f"{p['prefix']}/{i}"
    return f"{p['prefix']}/{i%p['shards']:02x}/{i}"
def chunk(args):
    root_s,profile,a,b,body=args
    root=pathlib.Path(root_s); p=PROFILES[profile]
    for i in range(a,b):
        name=name_for(p,i); outp=root/'content'/(name+'.html')
        outp.write_text(body)
    return b-a
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--profile',choices=PROFILES,required=True); ap.add_argument('--scale',type=int,required=True); ap.add_argument('--root',required=True)
    ap.add_argument('--workers',type=int,default=6); ap.add_argument('--threads',type=int,default=6); ap.add_argument('--mode',default='modified'); ap.add_argument('--content-bytes',type=int,default=80)
    a=ap.parse_args(); p=PROFILES[a.profile]; root=pathlib.Path(a.root)
    if root.exists(): shutil.rmtree(root)
    for d in ('.nift/public','templates/partials','public'):
        (root/d).mkdir(parents=True,exist_ok=True)
    cfg={'content-dir':'content/','content-ext':'.html','output-dir':'public/','output-ext':'.html',
         'default-template':'templates/template.html','build-threads':a.threads,'incremental-mode':a.mode,'optional-content':True}
    (root/'.nift/config.json').write_text(json.dumps({'config':cfg})+'\n')
    (root/'templates/template.html').write_text('<!doctype html><html><body>@content</body></html>\n')
    (root/'templates/record.html').write_text(TEMPLATE)
    for part in ('head','header','footer'):
        (root/f'templates/partials/{part}.html').write_text(f'<{part}>shared {part} partial</{part}>\n')
    if p['shards']==1:
        (root/'content'/p['prefix']).mkdir(parents=True,exist_ok=True)
    else:
        for sh in range(p['shards']):
            (root/'content'/p['prefix']/f'{sh:02x}').mkdir(parents=True,exist_ok=True)
    body=('<p>body text ' * max(1,a.content_bytes//11))[:a.content_bytes]
    workers=min(a.workers,os.cpu_count() or 1); step=max(1,a.scale//(workers*8))
    t0=time.time()
    with mp.get_context('fork').Pool(workers) as pool:
        for _ in pool.imap_unordered(chunk,[(str(root),a.profile,i,min(a.scale,i+step),body) for i in range(0,a.scale,step)],chunksize=1): pass
    with (root/'.nift/tracked.json').open('w') as f:
        f.write('{"tracked":[\n')
        for i in range(a.scale):
            if i: f.write(',\n')
            f.write(json.dumps({'name':name_for(p,i),'title':p['title'](i),'template':'templates/record.html'},separators=(',',':')))
        f.write('\n]}\n')
    print(json.dumps({'profile':a.profile,'scale':a.scale,'seconds':round(time.time()-t0,2),'root':str(root),
                      'tracked_bytes':(root/'.nift/tracked.json').stat().st_size,'fixture':'content_only_no_context'}))
if __name__=='__main__': main()
