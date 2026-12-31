#pragma once
#include <cstdint>
namespace edup::vrinput::foot {
enum class PlayMode : unsigned { None=0, OnFoot=1, Ship=2, Srv=3, Ui=4 };
// seatKind bits: 1 ship, 2 fighter, 4 SRV, plus taxi/multicrew in the high bits.
inline PlayMode classifyPlayMode(bool published,bool gameplay,bool onFootKnown,bool onFoot,bool seatedKnown,bool seated,bool cameraOpen,uint32_t seatKind){
 if(!published)return PlayMode::None;
 if(cameraOpen)return PlayMode::Ui;
 if(gameplay&&onFootKnown&&onFoot)return PlayMode::OnFoot;
 if(gameplay&&seatedKnown&&seated)return (seatKind&4u)?PlayMode::Srv:PlayMode::Ship;
 if(gameplay)return PlayMode::Ui;
 return PlayMode::Ui;
}
inline const char* playModeName(PlayMode mode){
 switch(mode){
 case PlayMode::OnFoot:return "onfoot";
 case PlayMode::Ship:return "ship";
 case PlayMode::Srv:return "srv";
 case PlayMode::Ui:return "ui";
 default:return "none";
 }
}
}
