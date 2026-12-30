"""Check the four queue-caption sources against all seven released 2.2.19 / 0.8.17 views."""
from pathlib import Path
import json
import sys
from xml.etree import ElementTree as ET

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from ng_queue_caption import ROOT, PINS, digest, parents, patch, pinned, OLD, NEW
from build_ng_core import read_archive

if not __debug__:
    raise RuntimeError('Assertions are required')


def read(path):
    return json.loads(path.read_bytes())


def source(model, name):
    path, pin, identity = parents(model)[name]
    before = pinned(path, pin)
    base = ROOT/'projects/candidates'/('AXCF'+model+'-2.2.20')
    candidate = base/name
    files = read_archive(candidate)
    assert files == patch(before, identity)
    changed = [k for k in files if files[k] != before[k]]
    assert len(changed) == (2 if identity=='NG4_43' else 1)
    for k in changed:
        assert files[k].count(NEW)==1 and files[k].replace(NEW, OLD)==before[k]
    page, = [k for k in changed if not k.endswith('.locres')]
    objects = ET.fromstring(files[page])
    xml = objects.find(f'.//HmiObject[@ID="{identity}"]')
    assert xml.get('Text')=='Pending batches'
    assert [xml.findtext(p) for p in ('Location/X','Location/Y','Size/Width','Size/Height')]==['802','180','172','24']
    assert xml.get('FontFamily')=='Microsoft YaHei' and xml.get('FontSize')=='15'
    if name=='ReviewedPanel.pcwex':
        for dep in ('NG_Core.pcwlx','IIoT_Library.pcwlx'):
            assert digest(base/dep)==digest(path.parent/dep)
        signed=read_archive(path.parent/'NG_HMI.pcwlx')
        assert signed[page]==before[page]
        try:
            patch(signed,identity)
        except ValueError:
            pass
        else:
            raise AssertionError('Released panel must be rejected')
    return dict(model=model,source=path.as_posix(),source_sha256=pin,candidate=candidate.as_posix(),
                candidate_sha256=digest(candidate),changed=changed,id=identity,text=xml.get('Text'))


def view(src, host, ehmi):
    home = read(ehmi/'project.json')['homePage']
    which = {'AgentStarter':'home','CustomerHost':'gateway','NativeGateway':'agent','standalone':'gateway'}[host]
    page = read(ehmi/(which+'.json'))
    assert home==('home.json' if host in ('AgentStarter','CustomerHost') else 'gateway.json')
    controls = {o['ID']:o for o in page['Objects']}
    if host!='standalone':
        symbol = controls['GatewayPanel1']
        assert symbol['Location']=={'X':0,'Y':0} and len(symbol['Parameters'])==80
        assert symbol['ScaleTransform']['ScaleX']==symbol['ScaleTransform']['ScaleY']==1
        assert symbol['Symbol']=='ng_gatewaypanel.json'
        panel = read(ehmi/symbol['Symbol'])
    else:
        panel = page
    navigation=[]
    if host in ('CustomerHost','NativeGateway'):
        start = 'OpenAgent' if host=='NativeGateway' else 'OpenGateway'
        for root,name,target in [(read(ehmi/home),start,which+'.json'),(page,'OpenHome',home)]:
            button, = [o for o in root['Objects'] if o['ID']==name]
            assert any(a.get('Page')==target and a['Gesture']=='Click' for a in button['Actions'])
            navigation.append([name,target,button['Location']])
    group={o['ID']:o for o in panel['Objects']}
    target=group[src['id']]
    assert target['Text']==OLD.decode() and target['Location']=={'X':802,'Y':180}
    assert target['Geometry']['Rect']==dict(Top=0,Left=0,Bottom=24,Right=172)
    assert target['TextMarginLeft']==target['TextMarginRight']==0 and not target['IsTextWrapping']
    assert (target['FontFamily'],target['FontSize'],target['FontWeight'])==('Microsoft YaHei',15,400)
    position=int(src['id'].split('_')[1])
    assert group['NG4_'+str(position-1)]['Text']=='待入库确认 / 批'
    assert group['NG4_'+str(position+1)]['Dynamics'][0]['Variable'].endswith('HMI.QueueCount')
    # Candidate preview uses the released geometry with only the source caption substituted.
    headings=[o for o in panel['Objects'] if o.get('Location',{}).get('Y')==180 and o.get('Text')]
    assert len(headings)==12
    assert all(x['Location']['X']+x['Geometry']['Rect']['Right']<=y['Location']['X']
               for x,y in zip(headings[::2],headings[2::2]))
    return dict(model=src['model'],host=host,source=src['candidate'],home=home,page=which,
                size=page['Size'],navigation=navigation,path=ehmi.as_posix(),title=src['id'],
                before=target['Text'],after=src['text'],headings=[
                    {k:o[k] for k in ('ID','Text','Location','Geometry','FontFamily','FontWeight','FontSize')}
                    for o in headings])


def verify():
    docs = ROOT/'docs'
    homes=docs/'NG-2219-home-native/evidence.json'
    standalone=docs/'NG-2219-standalone/bound.json'
    coexist=docs/'NG-2219-coexist-bound.json'
    assert digest(homes)=='b7deaccd16ae0205337afb0ea9b05f10fe8f1a68c5ccfbea5543dff079c2185c'
    assert digest(standalone)=='9a6460fcbc5735000894717c6136f1d285e554da09e48318f9a278a9ca9a8b17'
    assert digest(coexist)=='ccf138e227c0389d680dd6d8e1ccda30d0af24d4f7bdbf744538c6947bc42ee2'
    sources=[]
    cases=[]
    for model in PINS:
        dual=source(model,'ReviewedPanel.pcwex')
        single=source(model,'StandaloneInput.pcwex')
        sources.extend([dual,single])
        for r in read(homes)['hosts']:
            if r['model']!=model:
                continue
            n=r['verified_native_outputs']
            path=Path(n['hmi'])
            assert all(digest(path/k)==v for k,v in n['hmi_sha256'].items())
            cases.append(view(dual,r['host'],path/'ehmi'))
        for record,host,src in [(read(standalone)[model],'standalone',single),
                                (read(coexist),'NativeGateway',dual)]:
            if host=='NativeGateway' and model!='2152':
                continue
            path=Path(record['frozen'])/'PCWE'
            assert all(digest(path/k)==v for k,v in record.get('pcwe',record.get('original_files')).items())
            cases.append(view(src,host,path/'Services/Ehmi/ehmi'))
    assert len(cases)==7
    return dict(sources=sources,cases=cases)


if __name__=='__main__':
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
