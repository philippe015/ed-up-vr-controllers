#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include "windows_onfoot.hpp"
#include "vehicle.hpp"
#include <chrono>
#include <mutex>
#include <thread>
#include <stdexcept>
#include <cwchar>
#include <cerrno>
namespace edup::vrinput::foot {
using Clock=std::chrono::steady_clock;
Bindings azertyExample(){
 Bindings b{};auto key=[&](Action a,unsigned short s){b[a]={s,false,Binding::Keyboard};};
 key(Forward,0x11);key(Back,0x1f);key(Left,0x1e);key(Right,0x20); // Z S Q D on AZERTY
 key(Jump,0x39);key(Interact,0x12);key(Crouch,0x2e);key(Sprint,0x2a);key(CycleTool,0x10);key(Reload,0x13); // E C Shift A R
 b[Primary]={0,false,Binding::MouseLeft};b[Secondary]={0,false,Binding::MouseRight};
 // Tool bindings are disabled unless configured explicitly in the local INI.
 return b;
}
static unsigned readNumber(const wchar_t* path,const wchar_t* section,const wchar_t* key,const wchar_t* def,unsigned max,int radix=10){
 wchar_t v[32]{};const DWORD n=GetPrivateProfileStringW(section,key,def,v,32,path);
 if(n>=31)throw std::invalid_argument("setting too long");
 wchar_t* end=nullptr;errno=0;const auto value=std::wcstoul(v,&end,radix);
 if(errno||end==v||*end||value>max)throw std::invalid_argument("invalid setting");return static_cast<unsigned>(value);
}
Bindings loadToolBindings(const wchar_t* path,Bindings base){
 const wchar_t* names[]={L"Forward",L"Back",L"Left",L"Right",L"Jump",L"Interact",L"Crouch",L"Sprint",L"CycleTool",L"Reload",L"Primary",L"Secondary",L"EnergyLink",L"ProfileAnalyser",L"SuitTool",L"Holster",L"Flashlight",L"ToolMode",L"SelectPrimaryWeapon",L"SelectSecondaryWeapon"};
 static_assert(sizeof(names)/sizeof(*names)==Count);
 for(unsigned i=0;i<Count;++i){
  const bool tool=i>=EnergyLink; const bool weapon=i>=SelectPrimaryWeapon;const auto& k=base[i];unsigned old=k.kind==Binding::MouseLeft?256:k.kind==Binding::MouseRight?257:k.kind==Binding::Keyboard?k.scan:0;
  wchar_t def[16]{};std::swprintf(def,16,L"0x%X",old);
  const unsigned v=readNumber(path,weapon?L"Weapons":tool?L"Tools":L"Bindings",names[i],def,257,0);
  if(v==256||v==257){if(tool)throw std::invalid_argument("tool must use keyboard");base[i]={0,false,v==256?Binding::MouseLeft:Binding::MouseRight};}
  else if(v>127||v==0x44)throw std::invalid_argument("invalid physical scan code");
  else base[i]=v?Binding{static_cast<unsigned short>(v),false,Binding::Keyboard}:Binding{};
 }
 return base;
}
Settings loadAimSettings(const wchar_t* path){
 Settings s;
 s.motionAim=readNumber(path,L"MotionAim",L"Enabled",L"1",1)!=0;
 s.twoHandAim=readNumber(path,L"MotionAim",L"TwoHandEnabled",L"0",1)!=0;
 s.leftHanded=readNumber(path,L"Movement",L"LeftHanded",L"0",1)!=0;
 s.invertY=readNumber(path,L"MotionAim",L"InvertY",L"0",1)!=0;
 const auto sensitivity=readNumber(path,L"MotionAim",L"PixelsPerDegree",L"10",30);if(!sensitivity)throw std::invalid_argument("zero aim sensitivity");
 s.aimPixelsPerDegree=float(sensitivity);
 s.lookPixelsPerSecond=float(readNumber(path,L"Movement",L"LookPixelsPerSecond",L"900",3000));
 s.snapMode=readNumber(path,L"Movement",L"SnapMode",L"0",3);
 s.snapPixelsPerDegree=readNumber(path,L"Movement",L"SnapPixelsPerDegree",L"10",30);
 if(!s.snapPixelsPerDegree)throw std::invalid_argument("zero snap sensitivity");
 s.extraLookDeadzonePercent=readNumber(path,L"Movement",L"ExtraLookDeadzonePercent",L"0",40);
 s.equipmentGestures=readNumber(path,L"Movement",L"EquipmentGestures",L"0",1)!=0;
 s.equipmentScalePercent=readNumber(path,L"Movement",L"EquipmentScalePercent",L"100",130);if(s.equipmentScalePercent<70)throw std::invalid_argument("invalid equipment scale");
 s.wristMenu=readNumber(path,L"Movement",L"WristMenu",L"0",1)!=0;
 s.radialMenu=readNumber(path,L"Movement",L"RadialMenu",L"0",1)!=0;
 s.weaponSelect=readNumber(path,L"Movement",L"WeaponSelect",L"0",1)!=0;
 s.strictTools=readNumber(path,L"Movement",L"StrictTools",L"0",1)!=0;
 s.toolLayer=readNumber(path,L"Movement",L"ToolLayer",L"1",1)!=0;
 return s;
}
bool loadCoreEnabled(const wchar_t* path){
 try{return readNumber(path,L"Core",L"Enabled",L"1",1)!=0;}catch(...){return true;}
}
bool loadRequireF10(const wchar_t* path){
 try{return readNumber(path,L"Core",L"RequireF10",L"0",1)!=0;}catch(...){return false;}
}
VehicleBindings defaultVehicleBindings(){
 VehicleBindings b{};auto key=[&](VehicleAction a,unsigned short s,bool ext=false){b[a]={s,ext,Binding::Keyboard};};
 key(VThrottleUp,0x11);key(VThrottleDown,0x1F);key(VYawLeft,0x1E);key(VYawRight,0x20);
 key(VThrustLeft,0x10);key(VThrustRight,0x12);key(VThrustUp,0x13);key(VThrustDown,0x21);
 b[VFire]={0,false,Binding::MouseLeft};b[VFireSecondary]={0,false,Binding::MouseRight};
 key(VLandingGear,0x26);key(VBoost,0x0F);key(VZeroThrottle,0x2D);key(VFlightAssist,0x2C);key(VTarget,0x14);
 key(VSrvLeft,0x1E);key(VSrvRight,0x20);key(VSrvThrottleUp,0x11);key(VSrvThrottleDown,0x1F);
 b[VSrvFire]={0,false,Binding::MouseLeft};b[VSrvFireSecondary]={0,false,Binding::MouseRight};
 key(VHandbrake,0x2D);key(VThrusters,0x39);key(VDriveAssist,0x2C);key(VHeadlights,0x26);
 b[VUiClick]={0,false,Binding::MouseLeft};key(VUiBack,0x01);
 key(VUiLeft,0x4B,true);key(VUiRight,0x4D,true);key(VUiUp,0x48,true);key(VUiDown,0x50,true);
 return b;
}
VehicleBindings loadVehicleBindings(const wchar_t* path,VehicleBindings base){
 const wchar_t* names[]={L"ThrottleUp",L"ThrottleDown",L"YawLeft",L"YawRight",L"ThrustLeft",L"ThrustRight",L"ThrustUp",L"ThrustDown",L"Fire",L"FireSecondary",L"LandingGear",L"Boost",L"ZeroThrottle",L"FlightAssist",L"Target",L"SrvLeft",L"SrvRight",L"SrvThrottleUp",L"SrvThrottleDown",L"SrvFire",L"SrvFireSecondary",L"Handbrake",L"Thrusters",L"DriveAssist",L"Headlights",L"UiClick",L"UiBack",L"UiLeft",L"UiRight",L"UiUp",L"UiDown"};
 static_assert(sizeof(names)/sizeof(*names)==VehicleCount);
 for(unsigned i=0;i<VehicleCount;++i){
  const wchar_t* section=i>=VUiClick?L"Ui":i>=VSrvLeft?L"Srv":L"Ship";
  const auto& k=base[i];unsigned old=k.kind==Binding::MouseLeft?256:k.kind==Binding::MouseRight?257:k.kind==Binding::Keyboard?k.scan:0;
  wchar_t def[16]{};std::swprintf(def,16,L"0x%X",old);
  unsigned v=old;
  try{v=readNumber(path,section,names[i],def,257,0);}catch(...){v=old;}
  if(v==256||v==257)base[i]={0,false,v==256?Binding::MouseLeft:Binding::MouseRight};
  else if(v>127)base[i]={};
  else base[i]=v?Binding{static_cast<unsigned short>(v),k.extended,Binding::Keyboard}:Binding{};
 }
 return base;
}
VisualSettings loadVisualSettings(const wchar_t* path){
 VisualSettings v;
 auto flag=[&](const wchar_t* key,const wchar_t* env){wchar_t e[4]{};auto n=GetEnvironmentVariableW(env,e,4);if(n==1&&(e[0]==L'0'||e[0]==L'1'))return e[0]==L'1';return readNumber(path,L"Visual",key,L"0",1)!=0;};
 v.hands=flag(L"Hands",L"EDUP_VR_HANDS");v.overlay=flag(L"Overlay",L"EDUP_VR_OVERLAY");v.laser=flag(L"Laser",L"EDUP_VR_LASER");v.haptics=flag(L"Haptics",L"EDUP_VR_HAPTICS");
 v.objectLab=readNumber(path,L"Visual",L"ObjectLab",L"0",1)!=0;
 v.hapticStrength=readNumber(path,L"Visual",L"HapticPercent",L"25",100)/100.f;return v;
}
struct WindowsBridge::Impl {
 DWORD target; Bindings b; VehicleBindings vb; Mapper mapper; VehicleMapper vehicle; Keys sent; VehicleKeys vsent; PlayMode play=PlayMode::OnFoot; std::mutex mutex; std::thread worker;
 Clock::time_point last{}; uint64_t lastTick=0; bool active=false,quit=false,fault=false; HANDLE process=nullptr;
 Impl(DWORD pid,Bindings bindings,Settings cfg):target(pid),b(bindings),vb(defaultVehicleBindings()),mapper(cfg){
  if(!pid)throw std::invalid_argument("invalid PID");
  for(unsigned i=0;i<Count;++i){if(b[i].kind==Binding::Keyboard&&!b[i].scan)throw std::invalid_argument("invalid scan code");for(unsigned j=0;j<i;++j)if(b[i].kind!=Binding::Disabled&&b[i].kind==b[j].kind&&(b[i].kind!=Binding::Keyboard||(b[i].scan==b[j].scan&&b[i].extended==b[j].extended)))throw std::invalid_argument("duplicate binding");}
  process=OpenProcess(SYNCHRONIZE,FALSE,pid);if(!process)throw std::runtime_error("target process not accessible");
  try{worker=std::thread([this]{watch();});}catch(...){CloseHandle(process);throw;}
 }
 bool focus() const {DWORD pid=0;HWND w=GetForegroundWindow();if(!w)return false;GetWindowThreadProcessId(w,&pid);return pid==target&&WaitForSingleObject(process,0)==WAIT_TIMEOUT;}
 bool sendBinding(const Binding& k,bool down){if(k.kind==Binding::Disabled)return true;if(down&&!focus())return false;INPUT input{};
  if(k.kind==Binding::Keyboard){input.type=INPUT_KEYBOARD;input.ki.wScan=k.scan;input.ki.dwFlags=KEYEVENTF_SCANCODE|(k.extended?KEYEVENTF_EXTENDEDKEY:0)|(down?0:KEYEVENTF_KEYUP);}
  else {input.type=INPUT_MOUSE;input.mi.dwFlags=k.kind==Binding::MouseLeft?(down?MOUSEEVENTF_LEFTDOWN:MOUSEEVENTF_LEFTUP):(down?MOUSEEVENTF_RIGHTDOWN:MOUSEEVENTF_RIGHTUP);}
  return SendInput(1,&input,sizeof(input))==1;
 }
 bool send(Action a,bool down){return sendBinding(b[a],down);}
 bool sendVehicle(VehicleAction a,bool down){return sendBinding(vb[a],down);}
 bool release(){mapper.reset();vehicle.reset();active=false;play=PlayMode::None;
  const bool foot=dispatch(sent,Keys{},[this](Action a,bool d){return send(a,d);});
  const bool veh=dispatchVehicle(vsent,VehicleKeys{},[this](VehicleAction a,bool d){return sendVehicle(a,d);});
  return foot&&veh;
 }
 void watch(){for(;;){std::this_thread::sleep_for(std::chrono::milliseconds(10));std::lock_guard<std::mutex> l(mutex);if(quit)return;if((active&&(sampleExpired(GetTickCount64(),lastTick)||!focus()))||(!active&&(sent.any()||vsent.any()))){if(!release())fault=true;}}}
 InteractionReport submit(const Sample& sample){std::lock_guard<std::mutex> l(mutex);auto now=Clock::now();float dt=active?std::chrono::duration<float>(now-last).count():0;last=now;lastTick=GetTickCount64();
  if(play!=PlayMode::OnFoot){if(!release())fault=true;play=PlayMode::OnFoot;}
  if(!sample.enabled||!sample.focused||!focus()||fault||!sample.hand[0].ready||!sample.hand[1].ready){if(!release())fault=true;if(!sample.enabled&&sent.none()&&vsent.none())fault=false;return {};}
  if(!std::isfinite(dt)||dt<0||dt>=.1f){if(!release())fault=true;return {};}
  active=true;auto out=mapper.update(sample,dt);const Keys before=sent;
  if(!dispatch(sent,out.held,[this](Action a,bool d){return send(a,d);})){fault=true;release();return {};}
  if(out.dx||out.dy){if(!focus()){if(!release())fault=true;return {};}
   INPUT m{};m.type=INPUT_MOUSE;m.mi.dx=out.dx;m.mi.dy=out.dy;m.mi.dwFlags=MOUSEEVENTF_MOVE;if(SendInput(1,&m,sizeof(m))!=1){fault=true;release();return {};}}
  if(!focus()){if(!release())fault=true;return {};}
  InteractionReport report{sent&~before,out.pointing,out.mode,out.radialVisible,out.radialIndex};
  for(unsigned i=0;i<Count;++i)if(b[i].kind==Binding::Disabled)report.pressed.reset(i);
  return report;
 }
 ~Impl(){ {std::lock_guard<std::mutex> l(mutex);quit=true;release();}if(worker.joinable())worker.join();{std::lock_guard<std::mutex> l(mutex);for(int i=0;i<3&&(sent.any()||vsent.any());++i)release();}CloseHandle(process);}
};
WindowsBridge::WindowsBridge(unsigned long pid,Bindings b,Settings s):p_(std::make_unique<Impl>(pid,b,s)){}
void WindowsBridge::setVehicleBindings(VehicleBindings b){std::lock_guard<std::mutex> l(p_->mutex);p_->vb=b;}
WindowsBridge::~WindowsBridge()=default;
InteractionReport WindowsBridge::submit(const Sample& s){return p_->submit(s);}
InteractionReport WindowsBridge::submitVehicle(PlayMode mode,const Sample& sample){
 std::lock_guard<std::mutex> l(p_->mutex);auto now=Clock::now();float dt=p_->active?std::chrono::duration<float>(now-p_->last).count():0;p_->last=now;p_->lastTick=GetTickCount64();
 if(p_->play!=mode){if(!p_->release())p_->fault=true;p_->play=mode;}
 if(!sample.enabled||!sample.focused||!p_->focus()||p_->fault||!sample.hand[0].ready||!sample.hand[1].ready){if(!p_->release())p_->fault=true;if(!sample.enabled&&p_->sent.none()&&p_->vsent.none())p_->fault=false;return {};}
 if(!std::isfinite(dt)||dt<0||dt>=.1f){if(!p_->release())p_->fault=true;return {};}
 p_->active=true;auto out=p_->vehicle.update(mode,sample,dt);
 if(!dispatchVehicle(p_->vsent,out.held,[this](VehicleAction a,bool d){return p_->sendVehicle(a,d);})){p_->fault=true;p_->release();return {};}
 if(out.dx||out.dy){if(!p_->focus()){if(!p_->release())p_->fault=true;return {};}
  INPUT m{};m.type=INPUT_MOUSE;m.mi.dx=out.dx;m.mi.dy=out.dy;m.mi.dwFlags=MOUSEEVENTF_MOVE;if(SendInput(1,&m,sizeof(m))!=1){p_->fault=true;p_->release();return {};}}
 if(!p_->focus()){if(!p_->release())p_->fault=true;return {};}
 return {};
}
void WindowsBridge::stop(){std::lock_guard<std::mutex> l(p_->mutex);if(!p_->release())p_->fault=true;}
}
#endif
