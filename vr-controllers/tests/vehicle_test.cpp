#include "vehicle.hpp"
#include <cassert>
using namespace edup::vrinput::foot;
int main(){
 VehicleMapper m; Sample s; s.enabled=s.focused=true; s.hand[0].ready=s.hand[1].ready=true;
 assert(m.update(PlayMode::Ship,s,.01f).held.none());
 s.hand[0].y=1; s.hand[0].x=-1; s.hand[1].trigger=1; s.hand[1].primary=true; s.hand[1].x=.5f;
 auto ship=m.update(PlayMode::Ship,s,.02f);
 assert(ship.held[VThrottleUp]&&ship.held[VYawLeft]&&ship.held[VFire]&&ship.held[VLandingGear]&&ship.dx==9);
 s.hand[0]={}; s.hand[1]={}; s.hand[0].ready=s.hand[1].ready=true;
 assert(m.update(PlayMode::Srv,s,.01f).held.none());
 s.hand[0].y=1; s.hand[0].x=1; s.hand[1].primary=true; s.hand[1].secondary=true;
 auto srv=m.update(PlayMode::Srv,s,.01f);
 assert(srv.held[VSrvThrottleUp]&&srv.held[VSrvRight]&&srv.held[VThrusters]&&srv.held[VHandbrake]);
 s.hand[0]={}; s.hand[1]={}; s.hand[0].ready=s.hand[1].ready=true;
 m.update(PlayMode::Ui,s,.01f);
 s.hand[1].primary=true; s.hand[0].x=1;
 auto ui=m.update(PlayMode::Ui,s,.01f);
 assert(ui.held[VUiClick]&&ui.held[VUiRight]);
 s.focused=false; assert(m.update(PlayMode::Ui,s,.01f).held.none());
 VehicleKeys sent,desired; desired.set(VFire);
 assert(dispatchVehicle(sent,desired,[](VehicleAction,bool){return true;})&&sent[VFire]);
 return 0;
}
