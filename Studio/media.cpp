// Windows media controls: media keys, headset buttons, the volume panel and the lock screen.
#define NOMINMAX
#include <windows.h>
#include <shcore.h>
#include <shlwapi.h>
#include <systemmediatransportcontrolsinterop.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Media.h>
#include <winrt/Windows.Storage.Streams.h>
#include <chrono>
#include <deque>
#include <mutex>
#pragma comment(lib,"runtimeobject.lib")
#pragma comment(lib,"shcore.lib")
#pragma comment(lib,"shlwapi.lib")
#pragma comment(lib,"oleaut32.lib")
#define API extern "C" __declspec(dllexport)
using namespace winrt::Windows::Media;
using namespace winrt::Windows::Storage::Streams;
using Controls=SystemMediaTransportControls;
struct Panel{Controls c;Controls* operator->(){return &c;}};
static Panel* held=nullptr;       // released in mediaClose, never by the unloading DLL
static std::mutex gate;           // buttons arrive on threads of Windows
static std::deque<int> pressed;
static double jump=-1;

API int mediaOpen(HWND window){
 if(held)return 1;
 try{
  Controls c{nullptr};
  auto factory=winrt::get_activation_factory<Controls,ISystemMediaTransportControlsInterop>();
  winrt::check_hresult(factory->GetForWindow(window,winrt::guid_of<Controls>(),winrt::put_abi(c)));
  c.IsPlayEnabled(true);c.IsPauseEnabled(true);c.IsStopEnabled(true);c.IsNextEnabled(true);c.IsPreviousEnabled(true);
  c.ButtonPressed([](auto const&,SystemMediaTransportControlsButtonPressedEventArgs const& a){
   int k=0;
   switch(a.Button()){
   case SystemMediaTransportControlsButton::Play:k=1;break;
   case SystemMediaTransportControlsButton::Pause:case SystemMediaTransportControlsButton::Stop:k=2;break;
   case SystemMediaTransportControlsButton::Next:k=3;break;
   case SystemMediaTransportControlsButton::Previous:k=4;break;
   default:return;
   }
   std::lock_guard lock(gate);if(pressed.size()<16)pressed.push_back(k);
  });
  c.PlaybackPositionChangeRequested([](auto const&,PlaybackPositionChangeRequestedEventArgs const& a){
   std::lock_guard lock(gate);jump=std::chrono::duration<double>(a.RequestedPlaybackPosition()).count();
  });
  held=new Panel{c};return 1;
 }catch(...){return 0;}
}
// 1 play, 2 pause, 3 next, 4 previous, 0 when nothing was pressed.
API int mediaTake(){std::lock_guard lock(gate);if(pressed.empty())return 0;int k=pressed.front();pressed.pop_front();return k;}
// Seconds asked for on the panel, or -1.
API double mediaJump(){std::lock_guard lock(gate);double x=jump;jump=-1;return x;}
API int mediaShow(const wchar_t* title,const wchar_t* artist,const wchar_t* album,const unsigned char* picture,int size){
 if(!held)return 0;
 try{
  auto& panel=*held;
  auto d=panel->DisplayUpdater();d.Type(MediaPlaybackType::Music);
  auto m=d.MusicProperties();m.Title(title);m.Artist(artist);m.AlbumTitle(album);
  d.Thumbnail(nullptr);
  if(size>0){
   winrt::com_ptr<IStream> bytes;bytes.attach(SHCreateMemStream(picture,size));
   IRandomAccessStream stream{nullptr};
   if(bytes&&SUCCEEDED(CreateRandomAccessStreamOverStream(bytes.get(),BSOS_DEFAULT,winrt::guid_of<IRandomAccessStream>(),winrt::put_abi(stream))))
    d.Thumbnail(RandomAccessStreamReference::CreateFromStream(stream));
  }
  d.Update();return 1;
 }catch(...){return 0;}
}
// state: 0 nothing loaded, 1 playing, 2 paused.
API int mediaState(int state,double position,double length){
 if(!held)return 0;
 try{
  auto& panel=*held;
  panel->PlaybackStatus(state==1?MediaPlaybackStatus::Playing:state==2?MediaPlaybackStatus::Paused:MediaPlaybackStatus::Closed);
  auto span=[](double s){return std::chrono::duration_cast<winrt::Windows::Foundation::TimeSpan>(std::chrono::duration<double>(s>0?s:0));};
  SystemMediaTransportControlsTimelineProperties t;
  t.StartTime(span(0));t.MinSeekTime(span(0));t.EndTime(span(length));t.MaxSeekTime(span(length));t.Position(span(position<length?position:length));
  panel->UpdateTimelineProperties(t);return 1;
 }catch(...){return 0;}
}
API void mediaClose(){
 if(!held)return;
 try{auto& panel=*held;panel->PlaybackStatus(MediaPlaybackStatus::Closed);panel->IsEnabled(false);}catch(...){}
 delete held;held=nullptr;winrt::clear_factory_cache();
}
