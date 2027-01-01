#define NOMINMAX
#include <windows.h>
#include <propsys.h>
#include <propkey.h>
#include <propvarutil.h>
#include <shobjidl.h>
#include <mmdeviceapi.h>
#include <endpointvolume.h>
#include <wrl/client.h>
#include <d2d1.h>
#include <dwrite.h>
#include <wincodec.h>
#pragma comment(lib,"d2d1.lib")
#pragma comment(lib,"dwrite.lib")
#pragma comment(lib,"windowscodecs.lib")
#pragma comment(lib,"ole32.lib")
#pragma comment(lib,"propsys.lib")
#pragma comment(lib,"shell32.lib")
#pragma comment(lib,"uuid.lib")
#include "miniaudio.h"
#include <complex>
#include <vector>
#include <array>
#include <atomic>
#include <chrono>
#include <algorithm>
#include <memory>
#include <string>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <mferror.h>
#pragma comment(lib,"mfplat.lib")
#pragma comment(lib,"mfreadwrite.lib")
#pragma comment(lib,"mfuuid.lib")
using Microsoft::WRL::ComPtr;
static void initCOM();
bool mfRead(const wchar_t* path,std::vector<unsigned char>* data,int& rate,int& channels){
 // Windows N comes without these two. They are loaded late, so LUMA starts there as well and plays everything else.
 static bool there=LoadLibraryExW(L"mfplat.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32)&&LoadLibraryExW(L"mfreadwrite.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
 if(!there)return false;
 initCOM();static auto status=MFStartup(MF_VERSION,MFSTARTUP_LITE);
 if(FAILED(status)||GetFileAttributesW(path)==INVALID_FILE_ATTRIBUTES)return false;
 ComPtr<IMFSourceReader> src;
 if(FAILED(MFCreateSourceReaderFromURL(path,nullptr,&src)))return false;
 constexpr DWORD stream=MF_SOURCE_READER_FIRST_AUDIO_STREAM;
 src->SetStreamSelection(MF_SOURCE_READER_ALL_STREAMS,FALSE);
 src->SetStreamSelection(stream,TRUE);
 ComPtr<IMFMediaType> media,format;
 if(FAILED(MFCreateMediaType(&media)))return false;
 media->SetGUID(MF_MT_MAJOR_TYPE,MFMediaType_Audio);
 media->SetGUID(MF_MT_SUBTYPE,MFAudioFormat_Float);
 if(FAILED(src->SetCurrentMediaType(stream,nullptr,media.Get()))||FAILED(src->GetCurrentMediaType(stream,&format)))return false;
 rate=MFGetAttributeUINT32(format.Get(),MF_MT_AUDIO_SAMPLES_PER_SECOND,0);
 channels=MFGetAttributeUINT32(format.Get(),MF_MT_AUDIO_NUM_CHANNELS,0);
 if(rate<8000||rate>768000||channels<1||channels>8)return false;
 if(!data)return true;
 auto& v=*data;v.resize(44);
 while(true){
  DWORD flags=0;ComPtr<IMFSample> sample;
  if(FAILED(src->ReadSample(stream,0,nullptr,&flags,nullptr,&sample))||flags&(MF_SOURCE_READERF_ERROR|MF_SOURCE_READERF_CURRENTMEDIATYPECHANGED))return false;
  if(sample){
   ComPtr<IMFMediaBuffer> b;
   if(FAILED(sample->ConvertToContiguousBuffer(&b)))return false;
   BYTE* raw;DWORD size;
   if(FAILED(b->Lock(&raw,nullptr,&size)))return false;
   if(v.size()+size>384*1024*1024){b->Unlock();return false;}
   v.insert(v.end(),raw,raw+size);b->Unlock();
  }
  if(flags&MF_SOURCE_READERF_ENDOFSTREAM)break;
 }
 unsigned int n=(unsigned int)v.size();
 auto put=[&](int offset,int x,int count=4){memcpy(v.data()+offset,&x,count);};
 memcpy(v.data(),"RIFF",4);put(4,n-8);memcpy(v.data()+8,"WAVEfmt ",8);put(16,16);
 put(20,3,2);put(22,channels,2);put(24,rate);put(28,rate*channels*4);
 put(32,channels*4,2);put(34,32,2);memcpy(v.data()+36,"data",4);put(40,n-44);
 return n>44;
}


using namespace std;
#define API extern "C" __declspec(dllexport)
constexpr int B=512,N=B*2; int R=48000;
constexpr double pi=3.141592653589793;
using C=complex<double>;
using Block=array<C,N>;
struct FFT {
 Block roots;
 FFT(){for(int i=0;i<N;i++)roots[i]=polar(1.,-2*pi*i/N);}
 void operator()(Block& a,bool inv=false){
  for(int i=1,j=0;i<N;i++){
   int k=N/2;for(;j&k;k>>=1)j^=k;j^=k;
   if(i<j)swap(a[i],a[j]);
  }
  for(int h=1;h<N;h*=2)for(int i=0;i<N;i+=2*h)for(int j=0;j<h;j++){
   C w=roots[j*(N/2/h)],v=a[i+j+h]*(inv?conj(w):w),u=a[i+j];
   a[i+j]=u+v;a[i+j+h]=u-v;
  }
  if(inv)for(auto& v:a)v/=N;
 }
} fft;
struct FIR {
 vector<Block> H,X;
 Block sum{},tail{};
 int pos=0;
 void load(const float* p,int count,int ch){
  H.resize((count+B-1)/B);X.resize(H.size());
  for(int i=0;i<count;i++)H[i/B][i%B]=p[i];
  for(auto& b:H)fft(b);
 }
 void reset(){for(auto& x:X)x={};tail={};pos=0;}
 void apply(double* p){
  auto& x=X[pos];x={};sum={};
  for(int i=0;i<B;i++)x[i]=p[i];
  fft(x);
  int j=pos;
  for(auto& h:H){
   auto& z=X[j];for(int i=0;i<N;i++)sum[i]+=h[i]*z[i];
   if(--j<0)j=int(H.size())-1;
  }
  fft(sum,true);
  for(int i=0;i<B;i++){p[i]=(sum[i]+tail[i]).real();tail[i]=sum[i+B];}
  pos=(pos+1)%H.size();
 }
};
struct Peak {
 double b0=1,b1=0,b2=0,a1=0,a2=0,z[8][2]{};
 void set(double freq,double db,double q,int kind){
  double w=2*pi*freq/R,A=pow(10.,db/40),alpha=sin(w)/(2*q),d=1+alpha/A;
  b0=(1+alpha*A)/d;b1=-2*cos(w)/d;b2=(1-alpha*A)/d;a2=(1-alpha/A)/d;a1=b1;
  double x=cos(w);
  if(kind==1||kind==2){
   double sign=kind==1?1.:-1.,u=A+1,v=A-1,t=2*sqrt(A)*alpha;
   d=u+sign*v*x+t;
   b0=A*(u-sign*v*x+t)/d;b1=2*A*(sign*v-u*x)/d;b2=A*(u-sign*v*x-t)/d;
   a1=-2*(sign*v+u*x)/d;a2=(u+sign*v*x-t)/d;
  }else if(kind>=3){
   d=1+alpha;a1=-2*x/d;a2=(1-alpha)/d;
   double sign=kind==3?1.:-1.;
   b0=b2=(1-sign*x)/(2*d);b1=2*sign*b0;
   if(kind==5){b0=b2=1/d;b1=a1;}
  }
 }
 double apply(double x,int c){
  double y=b0*x+z[c][0];z[c][0]=b1*x-a1*y+z[c][1];z[c][1]=b2*x-a2*y;return y;
 }
};
#include <mutex>
#include <deque>
struct Dsf {
 FILE* f=nullptr;
 int rate=0,order=0,pos=2048;
 ma_uint64 frames=0;
 unsigned char data[8192]{};
 ~Dsf(){if(f)fclose(f);}
 bool open(const wchar_t* path){
  if(_wfopen_s(&f,path,L"rb")||!f)return false;
  unsigned char h[92];
  if(fread(h,1,92,f)!=92)return false;
  auto u=[&](int offset){unsigned n;memcpy(&n,h+offset,4);return n;};
  auto big=[&](int offset){ma_uint64 n;memcpy(&n,h+offset,8);return n;};
  if(memcmp(h,"DSD ",4)||big(4)!=28||memcmp(h+28,"fmt ",4)||big(32)!=52||
    u(44)!=0||u(48)!=2||u(52)!=2||u(72)!=4096||memcmp(h+80,"data",4))return false;
  order=u(60);rate=u(56)/16;frames=big(64)/16;
  if((order!=1&&order!=8)||u(56)%16||!(rate==176400||rate==352800||rate==705600)||!frames||big(64)%16)return false;
  _fseeki64(f,0,SEEK_END);
  auto bytes=(frames+2047)/2048*8192;
  if(_ftelli64(f)<92+bytes||big(84)<12+bytes)return false;
  return _fseeki64(f,92,SEEK_SET)==0;
 }
 bool seek(ma_uint64 n){
  if(n>frames||_fseeki64(f,92+n/2048*8192,SEEK_SET))return false;
  pos=2048;
  if(n%2048){
   if(fread(data,1,8192,f)!=8192)return false;
   pos=n%2048;
  }
  return true;
 }
 unsigned char convert(unsigned char x){
  if(order==8)return x;
  x=(x>>4)|(x<<4);x=((x&0xcc)>>2)|((x&0x33)<<2);return ((x&0xaa)>>1)|((x&0x55)<<1);
 }
 int pull(unsigned char* dst,int count,ma_uint64 start){
  int n=0;
  while(n<count&&start+n<frames){
   if(pos==2048){if(fread(data,1,8192,f)!=8192)break;pos=0;}
   for(int c=0;c<2;c++){
    auto b=data+c*4096+pos*2;
    *dst++=convert(b[1]);*dst++=convert(b[0]);*dst++=((start+n)&1)?0xfa:0x05;
   }
   pos++;n++;
  }
  return n;
 }
};
bool isDSF(const wchar_t* p){auto ext=wcsrchr(p,L'.');return ext&&_wcsicmp(ext,L".dsf")==0;}


struct Track{
 Dsf dsf;
 vector<unsigned char> pcm;
 ma_decoder d{};ma_uint64 size=0,read=0;bool ok=false;int tag=0;
 bool open(const wchar_t* p,int r,int c,ma_format fmt=ma_format_f32){
  if(isDSF(p)){
   if(fmt!=ma_format_s24||!dsf.open(p)||r!=dsf.rate||c!=2)return false;
   size=dsf.frames;return true;
  }
  auto cfg=ma_decoder_config_init(fmt,c,r);
  ok=ma_decoder_init_file_w(p,&cfg,&d)==MA_SUCCESS;
  if(!ok&&fmt==ma_format_f32){
   int rate,ch;
   try{if(mfRead(p,&pcm,rate,ch))ok=ma_decoder_init_memory(pcm.data(),pcm.size(),&cfg,&d)==MA_SUCCESS;}catch(...){return false;}
  }
  if(ok)ma_decoder_get_length_in_pcm_frames(&d,&size);
  return ok;
 }
 ~Track(){if(ok)ma_decoder_uninit(&d);}
};
struct Route{int in,out; FIR f;double gain;};
using Bank=vector<unique_ptr<Route>>;
Bank bank,stage;
int taps=0,staged=0,total=0;
struct Band{double hz=1000,db=0,q=1;int channel=-1;int kind=0;Peak filter;};
struct Engine{
 ma_context ctx{};ma_device dev{};bool ready=false,opened=false;
 vector<ma_device_id> ids;vector<string> names;
 atomic<bool> playing{false},done{false};
 atomic<double> gain[7]{},peak{0};
 mutex lock;
 unique_ptr<Track> song,next,old;
 int channels=2,fade=0,offset=B,valid=0,left=-1,delay=0;
 bool wet=true,bypass=false;
 double buffer[B*8]{},mix[B*8]{},work[B]{};
 int map[8]={0,1,2,3,4,5,6,7};
 double trim[8]={1,1,1,1,1,1,1,1};
 double cross=0,lp[2]{};vector<double> lag[8];int at[8]{};bool invert[8]{};
 Band bands[32];
 Engine(){int hz[]={60,250,1000,4000,12000};for(int i=0;i<5;i++)bands[i].hz=hz[i];}
 void clear(){lp[0]=lp[1]=0;for(auto& v:lag)fill(v.begin(),v.end(),0.);for(auto& r:bank)r->f.reset();for(auto& b:bands)b.filter=Peak{};}
 void reset(){clear();offset=B;left=-1;done=false;}
 void process(){
  int c=channels;
  if(!bypass){
   double pre=pow(10.,gain[0]/20);
   for(int i=0;i<B*c;i++)buffer[i]*=pre;
   for(int k=0;k<32;k++){
    auto& b=bands[k];double db=k<5?gain[k+1].load():b.db;
    if((db==0&&b.kind<3)||b.hz>=R/2)continue;
    b.filter.set(b.hz,db,b.q,b.kind);
    for(int i=0;i<B*c;i++)if(b.channel<0||b.channel==i%c)buffer[i]=b.filter.apply(buffer[i],i%c);
   }
   if(wet&&!bank.empty()){
    fill_n(mix,B*c,0.);
    for(auto& r:bank){
     for(int i=0;i<B;i++)work[i]=buffer[c*i+r->in];
     r->f.apply(work);
     for(int i=0;i<B;i++)mix[c*i+r->out]+=work[i]*r->gain;
    }
    copy_n(mix,B*c,buffer);
   }
  }
  if(!bypass&&cross>0&&c==2){
   double a=1-exp(-2*pi*700/R);
   for(int i=0;i<B*c;i+=2){
    for(int j=0;j<2;j++)lp[j]+=a*(buffer[i+j]-lp[j]);
    for(int j=0;j<2;j++)buffer[i+j]=(buffer[i+j]+cross*lp[1-j])/(1+cross);
   }
  }
  double v=gain[6],m=0;
  for(int i=0;i<B*c;i++){
   int j=i%c;
   double x=bypass?buffer[i]*v:buffer[i-j+map[j]]*v*trim[j]*(invert[j]?-1.:1.);
   if(!bypass&&!lag[j].empty()){
    swap(x,lag[j][at[j]]);
    if(++at[j]>=int(lag[j].size()))at[j]=0;
   }
   mix[i]=isfinite(x)?x:0;m=max(m,abs(mix[i]));
  }
  peak=m;
 }
 void advance(){old=move(song);song=move(next);}
 void block(){
  int c=channels,n=0;
  float raw[B*8]{},other[B*8]{};
  while(n<B&&left<0){
   ma_uint64 count=0;
   ma_decoder_read_pcm_frames(&song->d,raw+n*c,B-n,&count);
   if(next&&fade&&song->size&&next->size){
    auto length=min<ma_uint64>(fade,min(song->size,next->size));
    auto start=song->size-length;
    int skip=int(min<ma_uint64>(count,start>song->read?start-song->read:0));
    if(count>skip){
     ma_uint64 nr=0;
     ma_decoder_read_pcm_frames(&next->d,other,count-skip,&nr);
     for(int j=0;j<int(nr)*c;j++){
      double t=min(1.,double(next->read+j/c+1)/length);
      auto& x=raw[(n+skip)*c+j];x=float(x*(1-t)+other[j]*t);
     }
     next->read+=nr;
    }
   }
   n+=int(count);song->read+=count;
   if(n<B){
    if(next)advance();
    else {left=n+((wet&&!bypass&&taps)?taps-1:0);if(!bypass){size_t tail=0;for(auto& v:lag)tail=max(tail,v.size());left+=int(tail);}}
   }
  }
  valid=left<0?B:min(left,B);if(left>=0)left-=valid;
  offset=0;
  if(valid){copy_n(raw,B*c,buffer);process();}
 }
 void render(float* dst,int frames){
  int c=channels;fill_n(dst,frames*c,0.f);
  if(!playing)return;
  lock_guard<mutex> guard(lock);
  if(!song||!playing)return;
  int pad=min(delay,frames);delay-=pad;frames-=pad;dst+=pad*c;
  while(frames){
   if(offset>=valid){
    if(left==0){playing=false;done=true;return;}
    block();if(!valid)continue;
   }
   int n=min(frames,valid-offset);
   for(int i=0;i<c*n;i++)*dst++=float(clamp(mix[c*offset+i],-1.,1.));
   offset+=n;frames-=n;
  }
 }
} e;
#define LOCK lock_guard<mutex> guard(e.lock)
ma_format direct=ma_format_unknown;
API void directRender(void* dst,int frames){
 LOCK;
 auto bytes=ma_get_bytes_per_frame(direct,e.channels);
 auto p=(unsigned char*)dst;
 memset(p,0,frames*bytes);
 if(!e.playing||!e.song)return;
 int delay=min(frames,e.delay);e.delay-=delay;p+=bytes*delay;frames-=delay;
 while(frames){
  ma_uint64 n=0;
  if(e.song->dsf.f)n=e.song->dsf.pull(p,frames,e.song->read);
  else ma_decoder_read_pcm_frames(&e.song->d,p,frames,&n);
  e.song->read+=n;p+=bytes*n;frames-=int(n);
  if(frames){
   if(e.next)e.advance();
   else{e.playing=false;e.done=true;break;}
  }
 }
}
API int directMode(int bits){
 if(e.opened)return 0;
 direct=bits==16?ma_format_s16:bits==24?ma_format_s24:ma_format_unknown;
 return direct;
}


API int probe(const wchar_t* p){
 if(isDSF(p)){Dsf d;return d.open(p)?d.rate*100+2:0;}
 Track t;if(!t.open(p,0,0,ma_format_unknown)){int r,c;return mfRead(p,nullptr,r,c)?r*100+c:0;}
 return t.d.outputSampleRate*100+t.d.outputChannels;
}
API int prepare(int rate,int c){
 if(e.opened||rate<8000||rate>768000||c<1||c>8)return 0;
 LOCK;e.playing=false;e.song.reset();e.next.reset();e.old.reset();
 bank.clear();taps=0;e.channels=c;R=rate;e.reset();
 for(int i=0;i<c;i++){e.map[i]=i;e.trim[i]=1;e.lag[i].clear();e.invert[i]=false;}
 return 1;
}
API double track(const wchar_t* path){
 auto t=make_unique<Track>();if(!t->open(path,R,e.channels,direct?direct:ma_format_f32))return -1;
 LOCK;e.playing=false;e.song=move(t);e.next.reset();e.old.reset();e.reset();
 return double(e.song->size)/R;
}
API int preload(const wchar_t* path,int tag,int ms){
 auto t=make_unique<Track>();if(!t->open(path,R,e.channels,direct?direct:ma_format_f32))return 0;
 t->tag=tag;LOCK;e.old.reset();e.next=move(t);e.fade=int(ms*.001*R);return 1;
}
API void unqueue(){LOCK;e.next.reset();}
API void seek(double seconds){
 LOCK;if(!e.song)return;auto n=ma_uint64(max(0.,seconds)*R);
 if(e.song->dsf.f?e.song->dsf.seek(n):ma_decoder_seek_to_pcm_frame(&e.song->d,n)==MA_SUCCESS){
  e.song->read=n;e.reset();
  if(e.next){if(e.next->dsf.f)e.next->dsf.seek(0);else ma_decoder_seek_to_pcm_frame(&e.next->d,0);e.next->read=0;}
 }
}
API void set(int i,double x){
 if(i>=0&&i<7){e.gain[i]=x;return;}
 LOCK;
 if(i==7)e.playing=e.song&&x!=0;
 if(i==8||i==9){if(i==8)e.bypass=x!=0;else e.wet=x!=0;e.clear();}
 if(i==11)e.cross=clamp(x,0.,1.);
 if(i==10)e.delay=int(R*x/1000);
}
API int bandConfig(int i,double hz,double db,double q,int ch,int kind){
 if(i<0||i>=32||!(hz>0&&hz<=100000&&abs(db)<=30&&q>=.05&&q<=100)||ch< -1||ch>7)return 0;
 LOCK;e.bands[i]={hz,db,q,ch,kind,Peak{}};if(i<5)e.gain[i+1]=db;return 1;
}
API int mapping(int dest,int src,double db,double ms,int inv){
 if(!(ms>=0&&ms<=500))return 0;
 if(dest<0||dest>=e.channels||src<0||src>=e.channels||!(abs(db)<=60))return 0;
 LOCK;e.at[dest]=0;e.lag[dest].assign(int(ms*R/1000+.5),0);e.invert[dest]=inv;e.map[dest]=src;e.trim[dest]=pow(10.,db/20);return 1;
}
API double get(int i){
 LOCK;
 switch(i){
 case 0:return e.song?double(e.song->read)/R:0;
 case 1:return e.playing;case 2:return e.done;case 3:return e.peak;
 case 4:return e.song?e.song->tag:0;
 case 5:return e.song?double(e.song->size)/R:0;
 case 6:return e.opened?e.dev.playback.internalSampleRate:0;
 case 7:return e.opened?e.dev.playback.internalChannels:0;
 case 8:return e.opened?e.dev.playback.internalFormat:0;
 case 9:return e.opened&&ma_device_get_state(&e.dev)==ma_device_state_stopped; // the stream ended by itself: device unplugged or its format changed
 case 10:return e.next?e.next->tag:0;
 case 11:return e.next&&e.next->read>0; // the next track can already be heard
 default:return 0;
 }
}
API void beginIR(){stage.clear();staged=total=0;}
API int addIR(const wchar_t* p,int channel,int in,int out,double gain,int delay){
 if(in<0||out<0||max(in,out)>=e.channels||delay<0||delay>R*3||!isfinite(gain))return 0;
 try{
  Track t;if(!t.open(p,R,0))return 0;
  int c=t.d.outputChannels;if(channel<0||channel>=c||c>16)return 0;
  vector<float> v(delay);float chunk[B*16];ma_uint64 n;
  do{
   n=0;ma_decoder_read_pcm_frames(&t.d,chunk,B,&n);
   if(total+v.size()+n>6000000)return 0;
   for(int i=0;i<n;i++){auto x=chunk[i*c+channel];if(!isfinite(x))return 0;v.push_back(x);}
  }while(n==B);
  if(v.size()==delay)return 0;
  int len=int(v.size());total+=len;staged=max(staged,len);
  auto r=make_unique<Route>();r->in=in;r->out=out;r->gain=gain;r->f.load(v.data(),len,0);
  stage.push_back(move(r));return len;
 }catch(...){return 0;}
}
API void commitIR(){
 {LOCK;bank.swap(stage);taps=staged;}
 beginIR();
}

API int scan(){
 ma_backend b=ma_backend_wasapi;
 if(!e.ready)e.ready=ma_context_init(&b,1,nullptr,&e.ctx)==MA_SUCCESS;
 ma_device_info* p;ma_uint32 n;
 if(!e.ready||ma_context_get_devices(&e.ctx,&p,&n,nullptr,nullptr)!=MA_SUCCESS)return -1;
 e.ids.clear();e.names.clear();
 for(unsigned i=0;i<n;i++){e.ids.push_back(p[i].id);e.names.emplace_back(p[i].name);}
 return n;
}
API const wchar_t* deviceKey(int i){return i>=0&&i<int(e.ids.size())?reinterpret_cast<const wchar_t*>(e.ids[i].wasapi):L"";}
API const char* label(int i){return e.names.at(i).c_str();}
API void stopDevice(){if(e.opened){ma_device_uninit(&e.dev);e.opened=false;}}
API int output(int id,int exclusive){
 stopDevice();
 if(!e.ready||id>=int(e.ids.size()))return 0;
 auto cfg=ma_device_config_init(ma_device_type_playback);
 cfg.playback.pDeviceID=id<0?nullptr:&e.ids[id];cfg.playback.format=direct?direct:ma_format_f32;
 cfg.playback.channels=e.channels;cfg.sampleRate=R;
 if(exclusive)cfg.playback.shareMode=ma_share_mode_exclusive;
 cfg.dataCallback=[](ma_device*,void* p,const void*,ma_uint32 n){if(direct)directRender(p,n);else e.render((float*)p,n);};
 if(ma_device_init(&e.ctx,&cfg,&e.dev)!=MA_SUCCESS)return 0;
 if(direct&&(!exclusive||e.dev.playback.internalFormat!=direct||e.dev.playback.internalChannels!=e.channels||e.dev.playback.internalSampleRate!=R)){
  ma_device_uninit(&e.dev);return 0;
 }
 e.opened=true;if(ma_device_start(&e.dev)==MA_SUCCESS)return 1;
 stopDevice();return 0;
}
API const char* formats(int id){
 static string s;s.clear();ma_device_info d{};
 if(!e.ready||id>=int(e.ids.size())||ma_context_get_device_info(&e.ctx,ma_device_type_playback,id<0?nullptr:&e.ids[id],&d)!=MA_SUCCESS)return "";
 for(unsigned i=0;i<d.nativeDataFormatCount;i++){
  auto f=d.nativeDataFormats[i];s+=to_string(f.sampleRate)+" Hz   "+to_string(f.channels)+" ch   "+ma_get_format_name(f.format)+((f.flags&2)?"   EX":"")+"\n";
 }
 return s.c_str();
}
API void shutdownAudio(){stopDevice();if(e.ready)ma_context_uninit(&e.ctx);}
API void testRender(float* p,int n){e.render(p,n);}

using Microsoft::WRL::ComPtr;
static void initCOM(){static thread_local auto hr=CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED);}
API const wchar_t* metadata(const wchar_t* path){
 initCOM();static thread_local wstring s;s.clear();
 ComPtr<IPropertyStore> store;
 if(FAILED(SHGetPropertyStoreFromParsingName(path,nullptr,GPS_DEFAULT,IID_PPV_ARGS(&store))))return L"";
 for(auto key:{PKEY_Title,PKEY_Music_Artist,PKEY_Music_AlbumTitle,PKEY_Music_Genre,PKEY_Media_Year}){
  PROPVARIANT v{};PWSTR str=nullptr;
  if(SUCCEEDED(store->GetValue(key,&v))&&SUCCEEDED(PropVariantToStringAlloc(v,&str))&&str){
   s+=str;CoTaskMemFree(str);
  }
  PropVariantClear(&v);s+=L"\t";
 }
 return s.c_str();
}
API double endpoint(int id,double set){
 initCOM();if(id>=int(e.ids.size()))return -1;
 ComPtr<IMMDeviceEnumerator> en;ComPtr<IMMDevice> device;ComPtr<IAudioEndpointVolume> vol;
 if(FAILED(CoCreateInstance(__uuidof(MMDeviceEnumerator),nullptr,CLSCTX_ALL,IID_PPV_ARGS(&en))))return -1;
 HRESULT hr=id<0?en->GetDefaultAudioEndpoint(eRender,eConsole,&device):en->GetDevice((LPCWSTR)e.ids[id].wasapi,&device);
 if(FAILED(hr)||FAILED(device->Activate(__uuidof(IAudioEndpointVolume),CLSCTX_ALL,nullptr,(void**)vol.GetAddressOf())))return -1;
 DWORD caps=0;vol->QueryHardwareSupport(&caps);
 if(!(caps&ENDPOINT_HARDWARE_SUPPORT_VOLUME))return -2;
 if(set>=0&&set<=1&&FAILED(vol->SetMasterVolumeLevelScalar(float(set),nullptr)))return -1;
 float value=0;return SUCCEEDED(vol->GetMasterVolumeLevelScalar(&value))?value:-1;
}


#pragma comment(lib,"gdi32.lib")
// Writes the centre square as RGB, unscaled, and returns its side (at most limit).
API int artwork(const wchar_t* path,unsigned char* out,int limit){
 if(limit<16||limit>1024)return 0;
 initCOM();ComPtr<IShellItemImageFactory> factory;
 if(FAILED(SHCreateItemFromParsingName(path,nullptr,IID_PPV_ARGS(&factory))))return 0;
 HBITMAP bitmap=nullptr;
 if(FAILED(factory->GetImage({limit,limit},SIIGBF_THUMBNAILONLY,&bitmap)))return 0;
 BITMAP bm{};GetObject(bitmap,sizeof(bm),&bm);
 int w=bm.bmWidth,h=bm.bmHeight;
 if(w<1||h<1||w>2048||h>2048){DeleteObject(bitmap);return 0;}
 BITMAPINFO info{};auto& hdr=info.bmiHeader;hdr.biSize=sizeof(hdr);
 hdr.biWidth=w;hdr.biHeight=-h;hdr.biPlanes=1;hdr.biBitCount=32;
 vector<unsigned char> data(w*h*4);
 auto dc=CreateCompatibleDC(nullptr);
 int ok=GetDIBits(dc,bitmap,0,h,data.data(),&info,DIB_RGB_COLORS);
 DeleteDC(dc);DeleteObject(bitmap);
 if(!ok)return 0;
 int side=min(limit,min(w,h)),left=(w-side)/2,top=(h-side)/2;
 for(int y=0;y<side;y++)for(int x=0;x<side;x++){
  auto src=&data[((top+y)*w+left+x)*4];
  *out++=src[2];*out++=src[1];*out++=src[0];
 }
 return side;
}

// One line of text in any script, with the fonts and the letter joining of Windows. Without out: only its width.
API int words(const wchar_t* s,const wchar_t* family,const wchar_t* locale,int size,int weight,int limit,unsigned color,unsigned char* out,int w,int h){
 initCOM();
 // Plain pointers: at the end of the program these parts of Windows may be gone before this one could release them.
 static IDWriteFactory* letters;static ID2D1Factory* paint;static IWICImagingFactory* images;
 if(!letters&&FAILED(DWriteCreateFactory(DWRITE_FACTORY_TYPE_SHARED,__uuidof(IDWriteFactory),reinterpret_cast<IUnknown**>(&letters))))return 0;
 if(!paint&&FAILED(D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED,&paint)))return 0;
 if(!images&&FAILED(CoCreateInstance(CLSID_WICImagingFactory,nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&images))))return 0;
 ComPtr<IDWriteTextFormat> format;ComPtr<IDWriteTextLayout> layout;ComPtr<IDWriteInlineObject> dots;
 if(FAILED(letters->CreateTextFormat(family,nullptr,DWRITE_FONT_WEIGHT(weight),DWRITE_FONT_STYLE_NORMAL,DWRITE_FONT_STRETCH_NORMAL,float(size),locale,&format)))return 0;
 format->SetWordWrapping(DWRITE_WORD_WRAPPING_NO_WRAP);format->SetParagraphAlignment(DWRITE_PARAGRAPH_ALIGNMENT_CENTER);
 if(limit>0&&SUCCEEDED(letters->CreateEllipsisTrimmingSign(format.Get(),&dots))){
  DWRITE_TRIMMING cut{DWRITE_TRIMMING_GRANULARITY_CHARACTER,0,0};format->SetTrimming(&cut,dots.Get());
 }
 DWRITE_TEXT_METRICS m{};
 if(FAILED(letters->CreateTextLayout(s,UINT32(wcslen(s)),format.Get(),limit>0?float(limit):100000.f,float(h),&layout))||FAILED(layout->GetMetrics(&m)))return 0;
 int width=int(ceil(m.width));if(limit>0)width=min(width,limit);
 if(!out)return width;
 ComPtr<IWICBitmap> bitmap;ComPtr<ID2D1RenderTarget> target;ComPtr<ID2D1SolidColorBrush> brush;
 if(FAILED(images->CreateBitmap(w,h,GUID_WICPixelFormat32bppPBGRA,WICBitmapCacheOnLoad,&bitmap))||
   FAILED(paint->CreateWicBitmapRenderTarget(bitmap.Get(),D2D1::RenderTargetProperties(D2D1_RENDER_TARGET_TYPE_DEFAULT,D2D1::PixelFormat(),96,96),&target))||
   FAILED(target->CreateSolidColorBrush(D2D1::ColorF(color),&brush)))return 0;
 target->SetTextAntialiasMode(D2D1_TEXT_ANTIALIAS_MODE_GRAYSCALE);
 target->BeginDraw();target->Clear(D2D1::ColorF(0,0,0,0));
 target->DrawTextLayout(D2D1::Point2F(0,0),layout.Get(),brush.Get(),D2D1_DRAW_TEXT_OPTIONS_ENABLE_COLOR_FONT);
 if(FAILED(target->EndDraw())||FAILED(bitmap->CopyPixels(nullptr,w*4,w*h*4,out)))return 0;
 return width;
}

// Evaluate the same biquads as the playback engine, outside the audio lock.
API void eqCurve(int channel, int count, double *out){
 if(!out||count<2||count>4096)return;
 Band b[32]; double pre; int sr;
 {LOCK;copy_n(e.bands,32,b);sr=R;pre=e.gain[0];for(int k=0;k<5;k++)b[k].db=e.gain[k+1];}
 for(auto& v:b)v.filter.set(v.hz,v.db,v.q,v.kind);
 for(int i=0;i<count;i++){
  double hz=20*pow(min(20000.,sr*.49)/20,double(i)/(count-1));
  auto z=polar(1.,-2*pi*hz/sr);double gain=pre;
  for(auto& v:b){
   if((v.channel!=-1&&v.channel!=channel)||v.hz>=sr/2||(v.db==0&&v.kind<3))continue;
   auto& f=v.filter;
   auto h=(f.b0+f.b1*z+f.b2*z*z)/(1.+f.a1*z+f.a2*z*z);
   gain+=20*log10(max(1e-10,abs(h)));
  }
  out[i]=gain;
 }
}

