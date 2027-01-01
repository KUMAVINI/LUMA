"""QR code for the phone address: byte mode, version 3, error level L, mask 0. Up to 53 bytes."""
SIZE=29
def _codewords(data):
    bits='0100'+f'{len(data):08b}'+''.join(f'{b:08b}' for b in data)+'0000'
    words=[int(bits[i:i+8].ljust(8,'0'),2) for i in range(0,len(bits),8)][:55]
    while len(words)<55:words.append(0xec if (len(words)-len(data))%2==0 else 0x11)
    exp=[1]*512
    for i in range(1,512):
        v=exp[i-1]<<1;exp[i]=v^0x11d if v>255 else v
    log={exp[i]:i for i in range(255)}
    mul=lambda a,b:exp[log[a]+log[b]] if a and b else 0
    gen=[1]
    for i in range(15):
        gen=[a^mul(b,exp[i]) for a,b in zip(gen+[0],[0]+gen)]
    rest=words+[0]*15
    for i in range(55):
        lead=rest[i]
        for j,g in enumerate(gen):rest[i+j]^=mul(g,lead)
    return words+rest[55:]
def matrix(text):
    """Rows of booleans, True is dark. The caller adds the quiet zone."""
    data=text.encode('utf-8')
    if len(data)>53:raise ValueError('QR text too long')
    cell={}
    def block(top,left,inner):
        for r in range(-inner-1,inner+2):
            for c in range(-inner-1,inner+2):
                y,x=top+r,left+c
                if 0<=y<SIZE and 0<=x<SIZE:cell[y,x]=max(abs(r),abs(c)) not in ((2,4) if inner==3 else (1,3))
    for y,x in ((3,3),(3,SIZE-4),(SIZE-4,3)):block(y,x,3)
    for r in range(-2,3):
        for c in range(-2,3):cell[22+r,22+c]=max(abs(r),abs(c))!=1
    for i in range(8,SIZE-8):cell[6,i]=cell[i,6]=i%2==0
    form=[b=='1' for b in '111011111000100']
    first=[(8,i) for i in range(6)]+[(8,7),(8,8),(7,8)]+[(i,8) for i in range(5,-1,-1)]
    second=[(SIZE-1-i,8) for i in range(7)]+[(8,SIZE-8+i) for i in range(8)]
    for spots in (first,second):
        for spot,b in zip(spots,form):cell[spot]=b
    cell[SIZE-8,8]=True
    stream=''.join(f'{b:08b}' for b in _codewords(data))+'0'*7
    k=0;col=SIZE-1;up=True
    while col>0:
        if col==6:col-=1
        for r in (range(SIZE-1,-1,-1) if up else range(SIZE)):
            for c in (col,col-1):
                if (r,c) in cell:continue
                cell[r,c]=(stream[k]=='1')^((r+c)%2==0);k+=1
        col-=2;up=not up
    return [[cell[r,c] for c in range(SIZE)] for r in range(SIZE)]
