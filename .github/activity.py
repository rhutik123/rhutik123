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
    colors = ['#153642','#1a615f','#219486','#53cfaf','#adffda']
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 960 268" width="960" height="268" font-family="Segoe UI,Arial,sans-serif">
<title>GitHub contributions over the past year</title>
<defs>
<linearGradient id="night"><stop stop-color="#081c27"/><stop offset=".65" stop-color="#0d303d"/><stop offset="1" stop-color="#102535"/></linearGradient>
<clipPath id="line"><rect x="302" y="221" width="374" height="35"/></clipPath>
</defs>
<style>
.pulse{animation:beat 3s ease-in-out infinite;stroke-dasharray:48}
@keyframes beat{0%{stroke-dashoffset:48}55%,85%{stroke-dashoffset:0}100%{opacity:0}}
.tick{animation:check 4.6s ease infinite;stroke-dasharray:22}
@keyframes check{0%,10%{stroke-dashoffset:22}44%,88%{stroke-dashoffset:0}100%{opacity:0}}
.fire{transform-origin:510px 64px;animation:flame 1.9s ease-in-out infinite alternate}
@keyframes flame{to{transform:scale(.91,1.13)}}
.train{animation:cross 13s -6s linear infinite}
@keyframes cross{from{transform:translateX(-318px)}to{transform:translateX(253px)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.snake{display:none}}
</style>
<rect width="960" height="268" rx="18" fill="url(#night)"/>
<g fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="3">
<path class="pulse" stroke="#64efce" d="M31 48H40L45 35 52 59 58 45H66"/>
<g stroke="#8ccaff"><rect x="274" y="34" width="30" height="28" rx="5"/><path d="M275 42H303M281 30V37M297 30V37"/><path class="tick" d="M282 51l5 5 10 -10"/></g>
</g>
<g class="fire"><path fill="#ff9669" d="M510 64Q489 61 500 39L504 46Q513 34 509 27Q538 58 510 64"/><path fill="#ffe396" d="M510 64Q500 60 511 46Q523 62 510 64"/></g>
<path d="M247 23V72M468 23V72M701 23V72" stroke="#2b505c"/>
''']
    stats = [(sum(days.values()),'Contributions',80,'#64efce'),
             (sum(bool(n) for n in days.values()),'Active days',320,'#8ccaff'),
             (len(max(runs,key=len)),'Best streak (days)',542,'#ffad70')]
    for value,label,x,color in stats:
        svg.append(f'<text x="{x}" y="47" font-size="34" font-weight="700" fill="{color}">{value:,}</text><text x="{x}" y="71" font-size="18" fill="#e0edf3">{label}</text>')
    latest = datetime.date.fromisoformat(max(days)).strftime('%d %b %Y')
    svg.append(f'<text x="928" y="40" text-anchor="end" fill="#ffce71" font-size="19" font-weight="bold">Past year</text><text x="928" y="66" text-anchor="end" fill="#c0d7e2" font-size="17">Through {latest}</text>')
    path = []
    for date,key,row,col,level in sorted(cells,key=lambda c:(int(c[3]),int(c[2])*(-1 if int(c[3])%2 else 1))):
        x,y=30+int(col)*step,94+int(row)*17
        svg.append(f'<rect x="{x:.1f}" y="{y}" width="{step-3:.1f}" height="14" rx="3" fill="{colors[int(level)]}"/>')
        path.append((x+7,y+7))
    route='M'+' L'.join(f'{x:.1f},{y}' for x,y in path)
    svg.append(f'<defs><path id="route" d="{route}"/></defs><g class="snake">')
    for i in reversed(range(8)):
        size=13-i*.9
        svg.append(f'<rect width="{size}" height="{size}" x="{-size/2}" y="{-size/2}" rx="4" fill="{("#ffffff" if i==0 else "#ffbe55")}" opacity="{1-i*.093}"><animateMotion dur="30s" begin="{-5+i*.079}s" repeatCount="indefinite"><mpath xlink:href="#route"/></animateMotion></rect>')
    svg.append('''</g>
<g fill="#b9d3de" font-size="16"><text x="30" y="245">Daily contributions</text><text x="705" y="245">Less</text><text x="890" y="245">More</text></g>
<g clip-path="url(#line)">
<path d="M302 248H676" stroke="#426470" stroke-width="2"/>
<g class="train">
<path d="M426 246V227H532Q554 227 565 246Z" fill="#81e7d7"/>
<path d="M426 243H562" stroke="#ffb569" stroke-width="4"/>
<path d="M537 230H545L554 237H537Z" fill="#102535"/>
<path d="M432 234H531" stroke="#123446" stroke-width="7" stroke-dasharray="10 4"/>
<path d="M475 227V246M520 227V246" stroke="#0b2a36" stroke-width="3"/>
<circle cx="559" cy="241" r="2.5" fill="#fff4c2"/>
</g></g>''')
    for i, color in enumerate(colors):
        svg.append(f'<rect x="{754+i*26}" y="230" width="18" height="18" rx="4" fill="{color}"/>')
    svg.append('</svg>')
    animated = ''.join(svg)
    Path('assets/activity.svg').write_text(animated, encoding='utf8')
    still = re.sub(r'<style>.*?</style>|<g class="snake">.*?</g>', '', animated, flags=re.S)
    Path('assets/activity-still.svg').write_text(still, encoding='utf8')
    print(len(days),sum(days.values()),len(max(runs,key=len)))

if __name__ == '__main__':
    if len(sys.argv)>1:
        render(Path(sys.argv[1]).read_text(encoding='utf8'))
    else:
        with urllib.request.urlopen('https://github.com/users/rhutik123/contributions',timeout=30) as response:
            render(response.read().decode())
