"""Deterministic SVG using data coordinates. No network, fonts or plotting dependencies."""
from html import escape

ink,muted,blue,rust,teal,grid='#112d43','#405a70','#175aa3','#a73d16','#007568','#d6e1e8'
def draw(out,rows,ratios,stats):
    def start(title,subtitle,h):
        svg.clear()
        svg.extend([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {h}" width="1000" height="{h}" role="img">',
                    '<title>'+escape(title)+'</title><desc>'+escape(subtitle)+'</desc>',
                    '<rect width="100%" height="100%" fill="white"/>'])
        text(30,39,title,27,ink,700)
        text(30,69,subtitle,17,muted)
    def text(x,y,s,size=16,color=ink,w=400,anchor='start'):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{w}" fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def line(x,y,u,v,c=grid,w=1):
        svg.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{u:.2f}" y2="{v:.2f}" stroke="{c}" stroke-width="{w}"/>')
    def dot(x,y,c,square=False):
        if square:svg.append(f'<rect x="{x-5:.2f}" y="{y-5:.2f}" width="10" height="10" fill="{c}"/>')
        else:svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5.5" fill="{c}"/>')
    def finish(name):
        (out/(name+'.svg')).write_text('\n'.join(svg+['</svg>'])+'\n')
    svg=[]
    night=rows[:24]
    start('Metal finished sooner in every overnight pair','Qualified fixed work   /   Unsampled wall seconds   /   Each line joins two adjacent requests',530)
    text(32,108,'Block · order',16,muted,700)
    text(207,108,'A   Metal',17,blue,700)
    text(790,108,'B   Core AI',17,rust,700,'end')
    text(966,108,'A / B',16,muted,700,'end')
    axis=lambda t:205+(t-6)*850
    for k in range(8):
        x=axis(6+k/10)
        text(x,473,f'{6+k/10:.1f}',15,muted,400,'middle')
        line(x,120,x,449)
    for i in range(6):
        y=145+i*55
        text(32,y+6,f"{i+1}    {night[4*i]['order']}",18)
        text(966,y+6,f"{ratios[0]['block'+str(i+1)]:.5f}",17,ink,700,'end')
        for j in range(2):
            a,b=sorted(night[4*i+2*j:4*i+2*j+2],key=lambda r:r['arm'])
            xa,xb=axis(a['wall_s']),axis(b['wall_s'])
            yy=y-9+j*18
            line(xa,yy,xb,yy,'#8aa4b5',2)
            dot(xa,yy,blue)
            dot(xb,yy,rust,True)
    text(30,510,'Within each block, the upper line pairs positions 1–2 and the lower line pairs 3–4. A/B uses both pairs.',16,muted)
    finish('pairs')
    start('Core AI showed text earlier. Metal spent less time after it.','Qualified overnight requests   /   Monotonic seconds from submission   /   One bar per actual request',655)
    line(32,104,68,104,teal,10)
    text(80,110,'To first text chunk',17)
    line(310,104,346,104,ink,10)
    text(358,110,'First chunk to completion',17)
    text(966,110,'Blocks 1–6 in run order',16,muted,400,'end')
    for k in range(8):
        x=190+108*k
        line(x,144,x,615)
        text(x,640,k,16,muted,400,'middle')
    for i,row in enumerate(night):
        y=155+i*18+(i//4)*8
        if i%4==0:text(32,y+33,'Block '+str(1+i//4),16,ink,700)
        text(164,y+5,row['arm'],15,blue if row['arm']=='A' else rust,700,'middle')
        x=190+108*row['chunk_s']
        line(190,y,x,y,teal,11)
        line(x,y,190+108*row['wall_s'],y,ink,11)
    finish('segments')
    start('Exploratory energy   /   Zero qualified energy observations','Morning estimates only   /   A/B above-idle joules per fixed request   /   Higher ratios favor Core AI',603)
    subset={r['metric']:r for r in ratios if r['phase']=='energy'}
    data=subset['net_j']
    scale=lambda r:350+(r-12)*245
    for k in range(5):
        x=scale(12+k*.5)
        line(x,110,x,544)
        text(x,100,f'{12+k*.5:.1f}×',15,muted,400,'middle')
    line(scale(data['median']),110,scale(data['median']),544,teal,2)
    for i in range(5):
        v=data['block'+str(i+1)]
        y=132+30*i
        text(32,y+6,f"Block {i+1}    "+('ABBA' if i%2==0 else 'BAAB'),17)
        dot(scale(v),y,blue)
        text(966,y+6,f'{v:.2f}×',17,blue,700,'end')
    line(32,274,968,274)
    for i,(k,label) in enumerate([('net_j','Midpoint · both baselines'),('left_j','Earliest compatible origin'),('right_j','Latest compatible origin'),('earlier_j','Stream one interval earlier'),('later_j','Stream one interval later'),('pre_only_j','Pre-request baseline only'),('post_only_j','Post-request baseline only'),('gross_j','Gross · no idle subtraction')]):
        v=subset[k]['median']
        y=299+i*33
        text(32,y+6,label,17,ink,700 if not i else 400)
        dot(scale(v),y,teal if not i else rust,True)
        text(966,y+6,f'{v:.2f}×',17,ink,700,'end')
    text(32,580,'Five block ratios above, medians across blocks below. The vertical line marks the midpoint estimate.',16,muted)
    finish('energy')
