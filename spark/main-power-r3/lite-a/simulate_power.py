from pathlib import Path
import json,sys,hashlib
H=Path(__file__).resolve().parent;P=H/'simulation/power';sys.path.insert(0,str(P))
from simulate_case import run
source=H.parents[1]/'tab5-tang-primer20k-carrier-audit-pages/variants/simulation/power/cases'
source=Path('D:/github/airpocket-soundman/tab5-tang-primer20k-carrier-audit-pages/variants/simulation/power/cases')
sha=hashlib.sha256((H/'design/kicad/tab5-fpga-carrier.kicad_pcb').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
dc=json.loads((H/'design/kicad/sim/power_dc_check.json').read_text());results=[]
for p in sorted(source.glob('lite-a-dual-*.json')):
 c=json.loads(p.read_text())
 if c.get('model')=='vendor' or c.get('stop',.045)>.06 or c.get('kind') in ['drop','reverse']:continue
 c['name']=c['name'].replace('lite-a-dual','spark-lite-a');c['variant']='spark-lite-a';c['source_pcb_sha256']=sha
 c['path_R']=max(dc['path_resistance_ohm'].values())*((1+.00393*65) if c.get('temp')==50 or 'one-amp' in c['name'] else 1)
 c['main_path_R']=json.loads((H/'design/kicad/sim/input_power_dc_check.json').read_text())['max_85C_ohm']
 c.update(stop=.065,settled_start=.025,core_step_s=.030,core_return_s=.050,time_mult=1)
 if c.get('ramp',.0002)>.005:c['settled_start']=c['ramp']+.025
 if c.get('kind')=='pd':c['settled_start']=.030
 (P/'cases'/(c['name']+'.json')).write_text(json.dumps(c,indent=2)+'\n');results.append(run(c))
basecase=json.loads((P/'cases/spark-lite-a-nominal.json').read_text())
for extra in [dict(name='spark-lite-a-main-cap220-core1A',core_baseline=1,core_load=1,tab_hvin_cap=220e-6,main_ct=.9e-9,main_ct_current=2.2e-6),dict(name='spark-lite-a-main-bounce',main_bounce=True,settled_start=.030),dict(name='spark-lite-a-main-hotplug-L5uH',vin=12.6,ramp=1e-8,rsource=.1,source_L=5e-6)]:
 c=dict(basecase,**extra);(P/'cases'/(c['name']+'.json')).write_text(json.dumps(c,indent=2)+'\n');results.append(run(c))
(P/'summary.json').write_text(json.dumps({'results':results,'scope':'A-type averaged5V controller and fitted XC6206 dynamic model; includes normal cases and explicit out-of-envelope stress sensitivities. Excludes long brownout/reverse-input and vendor switching models. Not physical validation.'},indent=2)+'\n')
print('Power cases',len(results),'voltage pass',sum(r['within_numeric_voltage_limits'] for r in results))
