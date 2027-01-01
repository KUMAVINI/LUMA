"""Exercise the language switch and quick output picker with a temporary library."""
from pathlib import Path
import sys,os,tempfile
from types import SimpleNamespace
sandbox=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ['LOCALAPPDATA']=sandbox.name
sys.argv.append('--test')
src=Path('LumaApp.py').read_text(encoding='utf-8')
exec(src[:src.index('desk=Desk()')])
sys.excepthook=sys.__excepthook__
select_language('ko')
desk=Desk()
desk.c.winfo_width=lambda:1260
desk.c.winfo_height=lambda:810
def shot(name):
    if '--preview' not in sys.argv:return
    out=Path('ui-work');out.mkdir(exist_ok=True)
    desk.snapshot(out/(name+'.png'))
    if desk.output_popup is not None:
        canvas=desk.output_popup
        layer=ImageTk.getimage(canvas.photo)
        im=Image.open(out/(name+'.png')).convert('RGB')
        im.paste(layer,(int(canvas.place_info()['x']),int(canvas.place_info()['y'])))
        im.save(out/(name+'.png'))
p=Path(sandbox.name)/'홈.wav'
with wave.open(str(p),'wb') as f:
    f.setparams((2,2,48000,0,'NONE',''));f.writeframes(bytes(48000*4*25))
songs[:]=[p];remember();connect()
assert active
choose(0,False);dll.seek(4);play()
desk.render()
for code in ('en','ko','en'):
    select_language(code)
    assert i18n.lang==code and index==0 and dll.get(1)
    assert desk.box.get()==tr('곡, 앨범, 아티스트 검색')
    assert tr('홈')==('Home' if code=='en' else '홈')
    for name in ('홈','설정','고급 오디오','사운드','대기열'):
        desk.nav(name);desk.render()
        if code=='en':shot('eng'+str(['홈','설정','고급 오디오','사운드','대기열'].index(name)))
    for tab in ('컨볼루션','신호 경로','채널 설정','원격 제어','파라메트릭 EQ'):
        desk.nav('사운드');desk.module=tab;desk.render()
    if code=='en':
        desk.picker_menu(desk.kinds,lambda i:None,2,'필터')
        shot('picker');desk.dismiss_outputs()
    desk.nav('홈');desk.render()
    desk.hit(desk.w-510,desk.bar+34)()
    panel=desk.output_popup
    assert panel.signal_state and desk.page=='홈' and 'WAV' in desk.signal_chain()[0][1]
    shot('signal-'+code)
    volumeSlider.set(21);desk.paint_signal(panel)
    assert '21%'==desk.signal_chain()[3][1]
    desk.dismiss_outputs();desk.nav('사운드')
    for side in ('side','bottom'):
        desk.render()
        if side=='side':desk.hit(50,desk.bar-44)()
        else:desk.hit(desk.w-144,desk.bar+30)()
        assert desk.page=='사운드' and desk.output_popup is not None
        shot('outputs' if code=='en' else 'outputs-ko')
        desk.output_select(0)
        assert desk.output_popup is None and dll.get(1)
assert len(set(output_ids))==len(output_ids)
print('Language switch & both menu anchors OK',len(output_ids))
if len(output_ids)>1:
    original=dll.output
    def fail_first(id,ex):
        if id==0:return 0
        return original(id,ex)
    dll.output=fail_first
    try:
        msg=switch_endpoint(1)
        assert active and current_id=='default' and index==0 and dll.get(1) and dll.get(0)>=4
    finally:dll.output=original
    print('Simulated switch failure restored original output')
    if '--hardware' in sys.argv:
        for i in range(1,len(output_ids)):
            switch_endpoint(i)
            if current_id==output_ids[i]:break
        assert active and current_id!='default' and index==0 and dll.get(1) and dll.get(0)>=4
        switch_endpoint(0)
        assert current_id=='default' and active
        print('Silent endpoint switch and return OK')
desk.output_list();desk.output_click(SimpleNamespace(x=100,y=70+54*desk.output_rows))
assert desk.page=='설정'
dll.stopDevice();dll.prepare(48000,2)
close()
print('Settings navigation OK')
