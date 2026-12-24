"""Prepare independent r3 models; run once, before generating schematics/PCB."""
from pathlib import Path

H = Path(__file__).resolve().parent
for variant in ('full', 'lite-a'):
    gen = H / variant / 'design/kicad/gen'
    p = gen / 'design.py'
    s = p.read_text(encoding='utf8').split('# MAIN POWER R3')[0]
    s += '''
# MAIN POWER R3
_build_before_main=build
def build():
    cs=_build_before_main()
    for c in cs:
        if c.ref in ('D1','D2','D3','C1'):
            c.pins={p:('VIN_OR' if n=='VIN' else n) for p,n in c.pins.items()}
        if c.ref=='D3':
            c.value='SMBJ13A-13-F';c.lcsc='C135042'
            c.comment='DIODES unidirectional SMBJ13A;13V standoff,21.5V max clamp at27.9A10/1000us. Protects23V operating/28V absolute eFuse for the bounded12V hot-plug model, not arbitrary surge certification.'
        if c.ref=='SW3':
            c.sym='Switch:SW_SPDT';c.fp='carrier:SW_XKB5858_Z_TP75_C692487'
            c.value='XKB5858-Z-TP-75';c.lcsc='C692487';c.block='mainpower';c.rot=0 if BOARD[0]<10 else 90
            c.pins={'1':None,'2':'VIN_OR','3':'MAIN_ON'};c.pads={'1':None,'2':'VIN_OR','3':'MAIN_ON','4':None,'5':None,'6':None}
            c.pos=(44.,11.) if BOARD[0]<10 else (33.5,6.5)
            c.comment='Main external supply ON/OFF, latching SMT. Released1-2=OFF, latched2-3=ON. Contacts carry EN divider current only. Second pole4-5-6 unused. Do not treat as FPGA-only stop.'
    x,y=(26.,55.) if BOARD[0]<10 else (41.,40.)
    new=[
      Comp('U11','carrier:TPS259470L','carrier:TI_RPW0010A_TPS25947','TPS259470LRPWR',{'1':'MAIN_EN','2':'MAIN_OV','3':None,'4':None,'5':'VIN_OR','6':'VIN','7':'MAIN_CT','8':'GND','9':'MAIN_ILM','10':None},'mainpower',pos=(x,y),side='B',lcsc='C3662793',comment='Mandatory bottom PCBA. True reverse-current blocking eFuse,2.7-23V,abs28V. Latch-off fault; cycle main OFF/ON to reset. 3A nominal limit; regulated12V sources only.'),
      Comp('R53','Device:R',R0603,'470k',{'1':'MAIN_ON','2':'MAIN_EN'},'mainpower',pos=(x-4,y-3),side='B',lcsc='C23178',comment='UVLO upper resistor; EN never exposed directly to12V.'),
      Comp('R54','Device:R',R0603,'68k',{'1':'MAIN_EN','2':'GND'},'mainpower',pos=(x-4,y),side='B',lcsc='C23231',comment='EN pull-down; UVLO nominal9.494V after OR diode.'),
      Comp('R55','Device:R',R0603,'2.2k',{'1':'MAIN_ILM','2':'GND'},'mainpower',pos=(x-1.5,y+3),side='B',lcsc='C4190',comment='Parallel R55/R56 gives1.1k; current limit nominal3.03A. Board continuous input budget2A; threshold includes device/resistor tolerance.'),
      Comp('R56','Device:R',R0603,'2.2k',{'1':'MAIN_ILM','2':'GND'},'mainpower',pos=(x+2,y+3),side='B',lcsc='C4190',comment='Parallel ILM resistor. No capacitor on ILM.'),
      Comp('R57','Device:R',R0603,'110k',{'1':'VIN_OR','2':'MAIN_OV'},'mainpower',pos=(x,y-3),side='B',lcsc='C25805',comment='OVLO upper divider; nominal input cut-off14.4V.'),
      Comp('R58','Device:R',R0603,'10k',{'1':'MAIN_OV','2':'GND'},'mainpower',pos=(x+3.5,y-3),side='B',lcsc='C25804',comment='OVLO lower divider.'),
      Comp('C25','Device:C',C0603,'1u/50V',{'1':'VIN_OR','2':'GND'},'mainpower',pos=(x+3.5,y),rot=90,side='B',lcsc='C15849',comment='Local eFuse input bypass.'),
      Comp('C26','Device:C',C0603,'1n',{'1':'MAIN_CT','2':'GND'},'mainpower',pos=(x-5,y+3),side='B',lcsc='C1588',comment='dVdt ramp nominal2V/ms (12V/6ms). Startup load/capacitance sensitivity and SOA checked separately; not a vendor-validated transistor model.')
    ]
    cs.extend(new)
    return cs
'''
    p.write_text(s, encoding='utf8', newline='\n')
    p = gen / 'make_sch.py'
    s = p.read_text(encoding='utf8')
    if 'def make_efuse_symbol()' not in s:
        code = '''
def make_efuse_symbol():
    import copy
    symbol=copy.deepcopy(get_symbol('Connector_Generic','Conn_02x05_Odd_Even'))
    symbol[1]=S('TPS259470L')
    names={'1':'EN/UVLO','2':'OVLO','3':'AUXOFF','4':'~{FLT}','5':'IN','6':'OUT','7':'DVDT','8':'GND','9':'ILM','10':'ITIMER'}
    types={'1':'input','2':'input','3':'open_collector','4':'open_collector','5':'power_in','6':'power_out','7':'passive','8':'power_in','9':'passive','10':'passive'}
    for prop in sexp.find(symbol,'property'):
        if prop[1]=='Reference':prop[2]=S('U')
        if prop[1]=='Value':prop[2]=S('TPS259470L')
        if prop[1]=='Footprint':prop[2]=S('carrier:TI_RPW0010A_TPS25947')
        if prop[1]=='Datasheet':prop[2]=S('https://www.ti.com/lit/ds/symlink/tps25947.pdf')
    for child in sexp.find(symbol,'symbol'):
        child[1]=S(str(child[1]).replace('Conn_02x05_Odd_Even','TPS259470L'))
        for pin in sexp.find(child,'pin'):
            n=str(sexp.first(pin,'number')[1]);sexp.first(pin,'name')[1]=S(names[n]);pin[1]=types[n]
    return symbol

'''
        s=s.replace('def write_lib():',code+'def write_lib():')
        s=s.replace('make_core_symbol(), make_rclamp_symbol(), make_bus_switch_symbol()]','make_core_symbol(), make_rclamp_symbol(), make_bus_switch_symbol(), make_efuse_symbol()]')
        s=s.replace('"power": (30, 40, 360),','"mainpower": (30, 820, 360), "power": (30, 40, 360),')
        s=s.replace('caps = {"power":','caps = {"mainpower": "LATCHING EXTERNAL MAIN POWER - DC + USB PD", "power":')
        s=s.replace('"HDMI_5V", "VIN", "PD_VDD"','"HDMI_5V", "VIN_OR", "PD_VDD"')
        s=s.replace('"2026-10-22"','"2026-10-26"').replace('S("0.1")','S("main-power-r3")')
        p.write_text(s,encoding='utf8',newline='\n')
print('Prepared r3 circuit models.')
