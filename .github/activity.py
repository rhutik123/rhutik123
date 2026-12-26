"""Refresh the profile from GitHub's public contribution calendar."""
from pathlib import Path
import re
import urllib.request
import datetime
import sys

def render(html):
    cells = re.findall(r'<td [^>]*data-date="([\d-]+)"[^>]*id="(contribution-day-component-(\d+)-(\d+))"[^>]*data-level="(\d)"', html)
    labels = dict(re.findall(r'for="(contribution-day-component-\d+-\d+)"[^>]*>(No|[\d,]+) contributions?', html))
    if len(cells)<350 or any(key not in labels for _, key, *_ in cells):
        raise ValueError("Calendar format changed or incomplete")
    days = {date: int(labels[key].replace("No","0").replace(",","")) for date,key,*_ in cells}
    runs = ''.join('1' if days[d] else '0' for d in sorted(days)).split('0')
    width = max(int(x) for _,_,y,x,l in cells)+1
    step = 900/width
    colors = ['#14313c','#195258','#277d77','#51b29e','#a4e8cc']
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 232" font-family="Segoe UI,Arial,sans-serif"><rect width="960" height="232" rx="16" fill="#081c27"/>']
    for i,(value,label) in enumerate([(sum(days.values()),'contributions'),(sum(bool(n) for n in days.values()),'active days'),(len(max(runs,key=len)),'day best streak')]):
        x=32+254*i
        svg.append(f'<text x="{x}" y="46" fill="#edf5ff" font-size="26" font-weight="bold">{value:,}<tspan fill="#a7bbd2" font-size="16" font-weight="normal">  {label}</tspan></text>')
    svg.append(f'<text x="926" y="45" text-anchor="end" font-size="15" fill="#ffce71">Through {max(days)}</text>')
    path=[]
    for date,key,row,col,level in sorted(cells,key=lambda c:(int(c[3]),int(c[2])*(-1 if int(c[3])%2 else 1))):
        x,y=30+int(col)*step,73+int(row)*17
        svg.append(f'<rect x="{x:.1f}" y="{y}" width="{step-3:.1f}" height="14" rx="3" fill="{colors[int(level)]}"/>')
        path.append((x+7,y+7))
    # Visit occupied columns in a continuous snake pattern.
    route='M'+' L'.join(f'{x:.1f},{y}' for x,y in path)
    svg.append('<style>@media(prefers-reduced-motion:reduce){g{display:none}}</style><g>')
    for i in reversed(range(8)):
        s=13-i*.9
        svg.append(f'<rect width="{s}" height="{s}" x="{-s/2}" y="{-s/2}" rx="4" fill="{("#ffffff" if i==0 else "#ffbe55")}" opacity="{1-i*.093}"><animateMotion path="{route}" dur="30s" begin="{-1+i*.079}s" repeatCount="indefinite"/></rect>')
    svg.append('</g><text x="31" y="216" font-size="14" fill="#91a7c1">GitHub activity  /  past year</text></svg>')
    Path('assets/activity.svg').write_text(''.join(svg), encoding='utf8')
    print(len(days),sum(days.values()),len(max(runs,key=len)))

if __name__ == '__main__':
    if len(sys.argv)>1:
        render(Path(sys.argv[1]).read_text(encoding='utf8'))
    else:
        with urllib.request.urlopen('https://github.com/users/rhutik123/contributions',timeout=30) as response:
            render(response.read().decode())
