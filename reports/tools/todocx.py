import re,sys
s=open(sys.argv[1]).read()
body=s[s.index('<body>')+6:s.index('</body>')]
NAVY='#1F3A5F';GOLD='#E2A12B'
# masthead
body=re.sub(r'<div class="banner">.*?</div></div>\s*</div>',
 f'<table width="100%" cellpadding="8" cellspacing="0"><tr><td bgcolor="{NAVY}" width="50%"><font color="#FFFFFF" size="4"><b>DAVY FRANCIS</b></font><br><font color="{GOLD}" size="2">Chief Inspector</font><font color="#FFFFFF" size="2"> | MPLX — Titan Plant 1 Gas Plant</font></td><td bgcolor="{NAVY}" width="50%" align="right"><font color="#FFFFFF" size="3"><b>WEEKLY CHIEF INSPECTOR REPORT</b></font><br><font color="{GOLD}" size="2"><b>CIR-W-2026-12-05</b></font></td></tr></table><p></p>',body,count=1,flags=re.S)
body=body.replace('<table class="meta">','<table class="meta" width="100%" cellpadding="5" cellspacing="0" border="0">')
body=re.sub(r'<th>([^<]*)</th>(?=<td>)',lambda m:f'<td bgcolor="#F1F3F6" width="20%"><font color="{NAVY}" size="1"><b>{m.group(1).upper()}</b></font></td>',body)
# section heads
body=re.sub(r'<div class="sec-head"><h2><span class="n">(\d\d)</span>(.*?)</h2></div>',lambda m:f'<p style="border-bottom:1.5pt solid {GOLD};margin-top:14pt"><font color="{GOLD}" size="3"><b>{m.group(1)}&nbsp;&nbsp;</b></font><font color="{NAVY}" size="3"><b>{m.group(2).upper().replace("&AMP;","&amp;")}</b></font></p>',body)
# tables
body=body.replace('<table>','<table width="100%" cellpadding="4" cellspacing="0" border="1" bordercolor="#DFE3E8">')
body=re.sub(r'<thead><tr>(.*?)</tr></thead>',lambda m:'<thead><tr>'+re.sub(r'<th>(.*?)</th>',lambda n:f'<th bgcolor="{NAVY}" align="left"><font color="#FFFFFF" size="1"><b>{n.group(1)}</b></font></th>',m.group(1))+'</tr></thead>',body,flags=re.S)
def chip(m):
    cls=m.group(1) or ''; txt=m.group(2).upper().replace("&AMP;","&amp;")
    bg,fg=('#E3F1E6','#2E7D32') if 'ok' in cls else (('#F8DCDC','#B3261E') if 'block' in cls else ('#FFF4D6','#9A6400'))
    return f'<td bgcolor="{bg}" align="center"><font color="{fg}" size="1"><b>{txt}</b></font></td>'
body=re.sub(r'<td><span class="chip ?([a-z]*)">(.*?)</span></td>',chip,body)
body=re.sub(r'<p class="fn">(.*?)</p>',r'<p><font size="1" color="#666666"><i>\1</i></font></p>',body,flags=re.S)
body=re.sub(r'<div class="sig">.*?</div></div></div>','<p></p><table width="100%" cellpadding="4" cellspacing="0"><tr><td width="48%" style="border-top:1pt solid #333"><font size="1" color="#666666">PREPARED BY — SIGNATURE / DATE</font><br><b>Davy Francis, Chief Inspector</b></td><td width="4%"></td><td width="48%" style="border-top:1pt solid #333"><font size="1" color="#666666">RECEIVED BY — SIGNATURE / DATE</font><br><b>MPLX Project Representative</b></td></tr></table>',body,flags=re.S)
html='<!doctype html><html><head><meta charset="utf-8"><style>body{font-family:Carlito,Calibri,sans-serif;font-size:10pt} td,th{font-size:9pt;vertical-align:top} p,li{font-size:10pt}</style></head><body>'+body+'</body></html>'
open(sys.argv[2],'w').write(html)
