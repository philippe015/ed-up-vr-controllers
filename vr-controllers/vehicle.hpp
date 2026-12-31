#pragma once
#include "onfoot.hpp"
#include "play_context.hpp"
#include <algorithm>
#include <bitset>
namespace edup::vrinput::foot {
enum VehicleAction {
 VThrottleUp, VThrottleDown, VYawLeft, VYawRight, VThrustLeft, VThrustRight, VThrustUp, VThrustDown,
 VFire, VFireSecondary, VLandingGear, VBoost, VZeroThrottle, VFlightAssist, VTarget,
 VSrvLeft, VSrvRight, VSrvThrottleUp, VSrvThrottleDown, VSrvFire, VSrvFireSecondary, VHandbrake, VThrusters, VDriveAssist, VHeadlights,
 VUiClick, VUiBack, VUiLeft, VUiRight, VUiUp, VUiDown, VehicleCount
};
using VehicleKeys=std::bitset<VehicleCount>;
struct VehicleOutput {VehicleKeys held{}; int dx=0,dy=0;};
class VehicleMapper {
 PlayMode mode_=PlayMode::None; VehicleKeys held_{}; bool armed_=false; float remX_=0,remY_=0;
 static bool valid(const Hand& h){return h.ready&&analogValid(h.x,-1.f,1.f)&&analogValid(h.y,-1.f,1.f)&&analogValid(h.trigger,0.f,1.f)&&analogValid(h.squeeze,0.f,1.f);}
 static bool neutral(const Hand& h){return std::abs(h.x)<.10f&&std::abs(h.y)<.10f&&h.trigger<.05f&&h.squeeze<.05f&&!h.primary&&!h.secondary&&!h.stickClick;}
 static bool heldAxis(bool was,float value,float on=.55f,float off=.35f){return value>=(was?off:on);}
public:
 VehicleOutput reset(){held_.reset();armed_=false;remX_=remY_=0;mode_=PlayMode::None;return {};}
 VehicleOutput update(PlayMode mode,const Sample& s,float dt,float lookPixelsPerSecond=900.f,bool invertY=false){
  if(mode!=PlayMode::Ship&&mode!=PlayMode::Srv&&mode!=PlayMode::Ui)return reset();
  if(mode!=mode_){reset();mode_=mode;}
  const auto& l=s.hand[0];const auto& r=s.hand[1];
  if(!s.enabled||!s.focused||!valid(l)||!valid(r)||!std::isfinite(dt)||dt<0||dt>=.1f)return reset();
  if(!armed_){armed_=neutral(l)&&neutral(r);return {};}
  VehicleOutput out;
  auto axis=[&](VehicleAction pos,VehicleAction neg,float value,bool positive){
   const bool was=held_[positive?pos:neg];
   if(heldAxis(was,positive?value:-value))out.held[positive?pos:neg]=true;
  };
  if(mode==PlayMode::Ship){
   axis(VThrottleUp,VThrottleDown,l.y,true);axis(VThrottleUp,VThrottleDown,l.y,false);
   axis(VYawRight,VYawLeft,l.x,true);axis(VYawRight,VYawLeft,l.x,false);
   out.held[VFire]=r.trigger>=(held_[VFire]?.40f:.65f);
   out.held[VFireSecondary]=l.trigger>=(held_[VFireSecondary]?.40f:.65f);
   out.held[VLandingGear]=r.primary;out.held[VBoost]=r.secondary;out.held[VTarget]=r.stickClick;
   out.held[VZeroThrottle]=l.stickClick;out.held[VFlightAssist]=l.squeeze>=.70f;
   out.held[VThrustUp]=l.secondary;out.held[VThrustDown]=l.primary;
  }else if(mode==PlayMode::Srv){
   axis(VSrvThrottleUp,VSrvThrottleDown,l.y,true);axis(VSrvThrottleUp,VSrvThrottleDown,l.y,false);
   axis(VSrvRight,VSrvLeft,l.x,true);axis(VSrvRight,VSrvLeft,l.x,false);
   out.held[VSrvFire]=r.trigger>=(held_[VSrvFire]?.40f:.65f);
   out.held[VSrvFireSecondary]=l.trigger>=(held_[VSrvFireSecondary]?.40f:.65f);
   out.held[VHandbrake]=r.secondary;out.held[VThrusters]=r.primary;out.held[VHeadlights]=r.stickClick;
   out.held[VDriveAssist]=l.stickClick;
  }else{
   axis(VUiRight,VUiLeft,l.x,true);axis(VUiRight,VUiLeft,l.x,false);
   axis(VUiUp,VUiDown,l.y,true);axis(VUiUp,VUiDown,l.y,false);
   out.held[VUiClick]=r.primary||r.trigger>=.65f;out.held[VUiBack]=r.secondary;
  }
  remX_+=std::clamp(r.x,-1.f,1.f)*lookPixelsPerSecond*dt;
  remY_+=std::clamp(r.y,-1.f,1.f)*lookPixelsPerSecond*dt*(invertY?1.f:-1.f);
  out.dx=static_cast<int>(remX_);out.dy=static_cast<int>(remY_);remX_-=out.dx;remY_-=out.dy;
  if(r.x==0)remX_=0;if(r.y==0)remY_=0;
  held_=out.held;return out;
 }
};
template<class Sink> bool dispatchVehicle(VehicleKeys& sent,const VehicleKeys& desired,Sink&& sink){
 bool ok=true;
 for(unsigned i=0;i<VehicleCount;++i)if(sent[i]&&!desired[i]){if(sink(static_cast<VehicleAction>(i),false))sent.reset(i);else ok=false;}
 if(!ok)return false;
 for(unsigned i=0;i<VehicleCount;++i)if(!sent[i]&&desired[i]){if(sink(static_cast<VehicleAction>(i),true))sent.set(i);else return false;}
 return true;
}
}
