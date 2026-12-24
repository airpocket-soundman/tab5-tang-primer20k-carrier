"""Add explicitly bounded eFuse equivalent circuits to both converter models."""
from pathlib import Path
H=Path(__file__).resolve().parent
for variant in ('full','lite-a'):
    root=H/variant
    p=root/'simulation/power/power_models.py';s=p.read_text(encoding='utf8').split('# MAIN POWER R3 EQUIVALENT')[0]
    s+='''
# MAIN POWER R3 EQUIVALENT
_make_before_main=make
def make(c):
    import re
    lines=_make_before_main(c)
    out=[]
    for line in lines:
        if line.startswith(('Vswitch ','Soff ','.model SWOFF')):continue
        if line.startswith(('Dinput ','Rdirect ','Dtvs ','Rbulk ')):
            line=re.sub(r'\\bvin\\b','vin_or',line)
        if line.startswith('.save '):line+=' v(vin_or) v(main_en) v(main_ov) v(main_req) v(main_ramp) i(Bmain_pass)'
        out.append(line)
    # Datasheet-derived BEHAVIORAL envelope, not a vendor transistor/thermal model.
    # No reverse output-to-input current and no fictitious negative power sinking.
    extra=[
      '* TPS259470L analytical envelope; silicon latch/short/thermal dynamics not claimed',
      'Vmain main_switch 0 '+('PWL(0 1 30m 1 30.001m 0 36m 0 36.001m 1)' if c.get('switch_off') else '1'),
      'Smain vin_or main_on main_switch 0 MAINBTN',
      '.model MAINBTN SW(Ron=.1 Roff=1e12 Vt=.5 Vh=.1)',
      'R53 main_on main_en 470k','R54 main_en 0 68k',
      'R57 vin_or main_ov 110k','R58 main_ov 0 10k',
      'Vuvref main_uvref 0 1.2','Vovref main_ovref 0 1.2',
      'Vuvhys main_uvhys 0 .11','Vovhys main_ovhys 0 .11',
      'Xmainuv main_en main_uvref main_uvhys main_uvstate COMPHYS_BASIC_GEN',
      'Xmainov main_ov main_ovref main_ovhys main_ovstate COMPHYS_BASIC_GEN',
      'Bmain_req main_req 0 V={if((V(main_uvstate)>.5)&&(V(main_ovstate)<.5),1,0)}',
      f'C26 main_ramp 0 {c.get("main_ct",1e-9)}',
      f'Bmain_ramp 0 main_ramp I={{if(V(main_req)>.5,clamp((V(vin_or)-V(main_ramp))*.1,0,{c.get("main_ct_current",2e-6)}),-max(V(main_ramp),0)*.001)}}',
      f'Bmain_pass vin_or vin I={{if(V(main_req)>.5,min(max((min(V(main_ramp),V(vin_or))-V(vin))/{c.get("main_ron",.045)},0),{c.get("main_ilim",2.70)}),0)}}',
      'C25 vin_or 0 1u',
      f'Ctab_hvin vin 0 {c.get("tab_hvin_cap",100e-6)}',
      f'R12trace vin main_hvin {c.get("main_path_R",.05)}',
      'R12bleed main_hvin 0 1G',
    ]
    # Tab5 load is beyond the extracted12V resistance; converter stays at VIN.
    out=[line.replace('Btab vin 0','Btab main_hvin 0').replace('V(vin)-5.5','V(main_hvin)-5.5') if line.startswith('Btab ') else line for line in out]
    at=next(i for i,line in enumerate(out) if line.startswith('.options'))
    out[at:at]=safe_functions(['equivalent']+extra)[1:]
    return out
'''
    p.write_text(s,encoding='utf8',newline='\n')
    p=root/'simulation/power/simulate_case.py';s=p.read_text(encoding='utf8')
    s=s.replace("D:/tmp/carrier-power-transient-lcsc","D:/tmp/carrier-power-main-full").replace("D:/tmp/carrier-power-transient-lite-a","D:/tmp/carrier-power-main-lite-a")
    s=s.replace(".036*m+.011",".036*m+.020")
    # Keep the new eFuse vectors in the independent raw record for cross-checks.
    s=s.replace("'i(l1)','i(vsource)'","'i(l1)','i(vsource)','v(vin_or)','v(main_en)','v(main_req)','v(main_ramp)','i(bmain_pass)'")
    p.write_text(s,encoding='utf8',newline='\n')
    (root/'simulation/power/results').mkdir(exist_ok=True)
    (root/'simulation/power/cases').mkdir(exist_ok=True)
    # Set engineering case timing after the new6ms slew and regulator soft start.
    p=root/'simulate_power.py';s=p.read_text(encoding='utf8')
    if variant=='full':
        s=s.replace('stop=.045,settled_start=.015','stop=.065,settled_start=.025,core_step_s=.030,core_return_s=.050')
        s=s.replace("kind='pd',settled_start=.020","kind='pd',settled_start=.030")
    else:
        # Existing21 cases are parameterized from their recorded JSON definitions.
        pass
    p.write_text(s,encoding='utf8',newline='\n')
print('Prepared datasheet-envelope eFuse models; previous FPGA-only shutdown removed.')
