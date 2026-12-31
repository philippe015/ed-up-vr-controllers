#pragma once
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include "onfoot_adapter.hpp"
#include "windows_onfoot.hpp"
#include "hands_channel.hpp"
#include "vr_overlay.hpp"
#include "object_lab.hpp"
#include "session_attachment.hpp"
#include "play_context.hpp"
#include "vr_log.hpp"
#include <memory>
#include <string>
#include <stdexcept>
#include <cstdio>
namespace edup::vrinput::foot {
// Optional integration with ED-UP's existing owner thread. No new XR session.
class HostOnFoot {
 hands::Channel handsChannel_;bool handsEnabled_=false,overlayEnabled_=false,laserEnabled_=false,hapticsEnabled_=false;
 bool leftHanded_=false,labEnabled_=false,wristEnabled_=false,needsHead_=false,handsPublished_=false;hands::ObjectLab lab_;hands::LabFrame labFrame_{};
 HapticLimiter hapticLimiter_;float hapticStrength_=.25f;
 hands::Snapshot overlay_{};XrTime overlayTime_=0;hands::MenuReceipt menuReceipt_{};
 void clearHands(){menuReceipt_={};lab_.reset();labFrame_={};overlay_={};overlayTime_=0;if(handsEnabled_&&handsPublished_&&handsChannel_.write(hands::Snapshot{}))handsPublished_=false;}
 static hands::Pose convert(const XrPosef& p){return {{p.position.x,p.position.y,p.position.z},{p.orientation.x,p.orientation.y,p.orientation.z,p.orientation.w}};}
 void publishHands(XrTime t,const InteractionReport& report,const Sample& sample){
  if(!handsEnabled_&&!overlayEnabled_)return;hands::Snapshot out;const bool headValid=sample.headTracked;const auto& head=sample.head;
  if(headValid)for(unsigned i=0;i<2;++i){const auto& h=core_.hands()[i];if(h.tracked&&h.ready)hands::set(out,i,hands::make(convert(h.grip),head,i==0,h.trigger,h.squeeze));}
  out.controlMode=static_cast<uint32_t>(report.mode);out.leftHanded=leftHanded_?1u:0u;out.radialVisible=headValid&&report.radialVisible?1u:0u;out.radialIndex=out.radialVisible?report.radialIndex:-1;
  if(wristEnabled_&&out.radialVisible){const auto& l=sample.hand[leftHanded_?1:0];hands::Vec anchor{};if(l.gripTracked&&hands::wristAnchor({float(l.gripPosition.x),float(l.gripPosition.y),float(l.gripPosition.z)},head,anchor)){out.wristVisible=1;out.wristCenter=anchor;}else {out.radialVisible=0;out.radialIndex=-1;}}
  if(laserEnabled_&&report.pointing&&out.valid[0]&&out.valid[1]&&pointerRay(convert(core_.hands()[leftHanded_?0:1].aim),head,out.laser))out.laserValid=1;
  if(headValid&&labEnabled_&&labFrame_.visible){out.objectVisible=1;out.objectOwner=labFrame_.owner;out.objectLines=hands::objectWire(labFrame_.object,head);}
  out.tick=GetTickCount64();
  if(overlayEnabled_){overlay_=out;overlayTime_=t;}
  if(handsEnabled_&&handsChannel_.write(out))handsPublished_=true;
 }
 InputCore core_;std::unique_ptr<WindowsBridge> bridge_;SessionAttachment<XrInstance> session_;bool mode_=false,f10WasDown_=true,requireF10_=false;PlayMode play_=PlayMode::None;VrLog log_;
 static bool foregroundGame(){DWORD pid=0;auto w=GetForegroundWindow();if(!w)return false;GetWindowThreadProcessId(w,&pid);return pid==GetCurrentProcessId();}
 static std::wstring gameIniPath(){
  wchar_t exe[32768]{};const DWORD n=GetModuleFileNameW(nullptr,exe,32768);
  if(!n||n>=32768)return {};
  std::wstring path(exe,n);const auto sep=path.find_last_of(L"\\/");
  if(sep==std::wstring::npos)return {};
  path.resize(sep+1);path+=L"edup-vr-tools.ini";return path;
 }
public:
 static bool requested(){
  wchar_t v[8]{};const DWORD n=GetEnvironmentVariableW(L"EDUP_VR_ONFOOT",v,8);
  if(n==1&&v[0]==L'0')return false;
  if(n==1&&v[0]==L'1')return true;
  const auto path=gameIniPath();
  if(path.empty())return true;
  return loadCoreEnabled(path.c_str());
 }
 void attach(XrInstance instance,PFN_xrGetInstanceProcAddr get,XrSession session,bool plus){
  const auto plan=session_.plan(requested(),instance,session!=XR_NULL_HANDLE);
  if(plan==AttachPlan::Reject)return;
  log_.open();
  if(plan==AttachPlan::Initialize){
   const auto initialized=core_.initialize(instance,get,plus);
   if(initialized!=XR_SUCCESS){log_.write("OpenXR action initialization failed");OutputDebugStringW(L"ED-UP VR: OpenXR action initialization failed; controllers disabled.\n");return;}
   session_.initialized(instance);
  }
  suspend();
  const auto attached=core_.attach(session);
  if(attached!=XR_SUCCESS){log_.write("OpenXR action attach failed");OutputDebugStringW(L"ED-UP VR: OpenXR action attach failed; controllers disabled.\n");return;}
  session_.sessionAttached();
  log_.write("action set attached; module enabled by default");
  OutputDebugStringW(L"ED-UP VR: action set attached. Controllers arm automatically after both hands are idle.\n");
  try{
   const auto path=gameIniPath();
   if(path.empty())throw std::runtime_error("game directory unavailable");
   requireF10_=loadRequireF10(path.c_str());
   const auto visual=loadVisualSettings(path.c_str());
   const auto settings=loadAimSettings(path.c_str());leftHanded_=settings.leftHanded;wristEnabled_=settings.wristMenu;
   bridge_=std::make_unique<WindowsBridge>(GetCurrentProcessId(),loadToolBindings(path.c_str()),settings);
   bridge_->setVehicleBindings(loadVehicleBindings(path.c_str()));
   mode_=!requireF10_;
   if(visual.hands)handsEnabled_=handsChannel_.open(GetCurrentProcessId(),true);
   labEnabled_=visual.objectLab;overlayEnabled_=visual.overlay||labEnabled_||settings.radialMenu||wristEnabled_;laserEnabled_=visual.laser;hapticsEnabled_=visual.haptics;hapticStrength_=visual.hapticStrength;
   needsHead_=handsEnabled_||overlayEnabled_||settings.equipmentGestures;
  }catch(...){bridge_.reset();log_.write("invalid configuration or bridge unavailable");OutputDebugStringW(L"ED-UP VR: invalid configuration or bridge unavailable; disabled.\n");}
 }
 void suspend(){clearHands();if(requireF10_)mode_=false;f10WasDown_=true;play_=PlayMode::None;core_.neutralize();if(bridge_)bridge_->stop();}
 void frame(unsigned play,bool focused,XrSpace base,XrTime t,XrSpace view){
  if(!bridge_||!session_.attached)return;
  const auto mode=static_cast<PlayMode>(play);
  if(mode==PlayMode::None||!focused||!foregroundGame()){log_.status("controllers idle: waiting for gameplay context, XR focus and game window");suspend();return;}
  const bool down=(GetAsyncKeyState(VK_F10)&0x8000)!=0;
  if(down&&!f10WasDown_){menuReceipt_={};mode_=!mode_;core_.neutralize();bridge_->submit(Sample{});log_.write(mode_?"controllers armed by F10":"controllers disarmed by F10");}
  f10WasDown_=down;
  if(!mode_){clearHands();return;}
  if(core_.poll(true,base,t)!=XR_SUCCESS){log_.write("OpenXR poll failed");suspend();return;}
  auto sample=fromCore(core_,true,true);sample.renderedRadialSector=menuReceipt_.consume(t,GetTickCount64());XrPosef head{};
  if(needsHead_&&core_.locateHead(view,base,t,head)){sample.head=convert(head);sample.headTracked=true;}
  char left[128]{},right[128]{};core_.profilePath(0,left,128);core_.profilePath(1,right,128);
  char line[384]{};std::snprintf(line,sizeof(line),"mode=%s left=%s right=%s ready=%u/%u tracked=%u/%u mask=%u/%u",playModeName(mode),left[0]?left:"none",right[0]?right:"none",unsigned(core_.hands()[0].ready),unsigned(core_.hands()[1].ready),unsigned(core_.hands()[0].tracked),unsigned(core_.hands()[1].tracked),core_.hands()[0].activeMask,core_.hands()[1].activeMask);log_.status(line);
  if(play_!=mode){bridge_->stop();play_=mode;log_.write(playModeName(mode));}
  InteractionReport report{};
  if(mode!=PlayMode::OnFoot){bridge_->submitVehicle(mode,sample);return;}
  if(labEnabled_){
   // Exclusive sandbox: no game keyboard/mouse events during object interaction.
   bridge_->stop();
   std::array<hands::GrabHand,2> hand{};
   for(unsigned i=0;i<2;++i){const auto& h=core_.hands()[i];hand[i]={convert(h.grip),h.squeeze,h.ready&&h.tracked};}
   labFrame_=lab_.update(sample.head,sample.headTracked,hand,GetTickCount64());
  }else report=bridge_->submit(sample);
  const auto cue=cues(report.pressed);
  if(hapticsEnabled_&&hapticStrength_>0&&(cue.left||cue.right)&&foregroundGame()){const auto now=GetTickCount64();
   const unsigned support=leftHanded_?1:0, dominant=leftHanded_?0:1;
   if(cue.left&&hapticLimiter_.permit(support,now))core_.pulse(support,hapticStrength_);
   if(cue.right&&hapticLimiter_.permit(dominant,now))core_.pulse(dominant,hapticStrength_);
  }
  publishHands(t,report,sample);
 }
 const hands::Snapshot* overlay(XrTime t,bool eligible,bool focused) const {
  return overlayEnabled_&&mode_&&eligible&&focused&&foregroundGame()&&overlayTime_==t&&hands::fresh(overlay_,GetTickCount64())?&overlay_:nullptr;
 }
 void recordMenuDraw(const hands::Snapshot* snapshot,hands::MenuReceipt draw,XrTime t,bool success){
  menuReceipt_={};
  if(success&&snapshot==&overlay_&&overlayTime_==t&&snapshot->radialVisible==1&&draw.eyes==3&&snapshot->radialIndex>=0&&snapshot->radialIndex<8){draw.frame=t;draw.tick=snapshot->tick;draw.sector=snapshot->radialIndex;menuReceipt_=draw;}
 }
 void releaseSession(){suspend();handsChannel_.close();handsEnabled_=false;overlayEnabled_=false;laserEnabled_=false;hapticsEnabled_=false;labEnabled_=false;wristEnabled_=false;needsHead_=false;handsPublished_=false;bridge_.reset();if(session_.owner)core_.releaseSession();session_.sessionReleased();}
 void shutdown(){releaseSession();if(session_.owner)core_.shutdown();session_.shutdown();}
};
}
#endif
