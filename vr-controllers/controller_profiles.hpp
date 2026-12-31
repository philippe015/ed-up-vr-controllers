#pragma once
#include <array>
namespace edup::vrinput {
enum class ProfileKind {
 Touch, TouchPlus, TouchPlusLegacy, TouchPro, TouchProLegacy,
 TouchQuest2, TouchQuest1, TouchRiftCv1,
 Index, HpMotion, MicrosoftMotion, SamsungOdyssey,
 Vive, Cosmos, Focus3, Pico4, PicoNeo3, Simple
};
struct ProfileSpec {
 const char* path;
 const char* squeeze;
 const char* stick;
 const char* stickClick;
 std::array<const char*,2> primary, secondary;
 bool full;
};
inline constexpr ProfileKind kSuggestedProfiles[]={
 ProfileKind::Touch, ProfileKind::TouchPlus, ProfileKind::TouchPlusLegacy,
 ProfileKind::TouchPro, ProfileKind::TouchProLegacy, ProfileKind::TouchQuest2,
 ProfileKind::TouchQuest1, ProfileKind::TouchRiftCv1, ProfileKind::Index,
 ProfileKind::HpMotion, ProfileKind::MicrosoftMotion, ProfileKind::SamsungOdyssey,
 ProfileKind::Vive, ProfileKind::Cosmos, ProfileKind::Focus3,
 ProfileKind::Pico4, ProfileKind::PicoNeo3, ProfileKind::Simple
};
constexpr ProfileSpec touchLike(const char* path){
 return {path,"/input/squeeze/value","/input/thumbstick","/input/thumbstick/click",
         {"/input/x/click","/input/a/click"},{"/input/y/click","/input/b/click"},true};
}
constexpr ProfileSpec profileSpec(ProfileKind kind){
 switch(kind){
 case ProfileKind::Touch:return touchLike("/interaction_profiles/oculus/touch_controller");
 case ProfileKind::TouchPlus:return touchLike("/interaction_profiles/meta/touch_plus_controller");
 case ProfileKind::TouchPlusLegacy:return touchLike("/interaction_profiles/meta/touch_controller_plus");
 case ProfileKind::TouchPro:return touchLike("/interaction_profiles/meta/touch_pro_controller");
 case ProfileKind::TouchProLegacy:return touchLike("/interaction_profiles/facebook/touch_controller_pro");
 case ProfileKind::TouchQuest2:return touchLike("/interaction_profiles/meta/touch_controller_quest_2");
 case ProfileKind::TouchQuest1:return touchLike("/interaction_profiles/meta/touch_controller_quest_1_rift_s");
 case ProfileKind::TouchRiftCv1:return touchLike("/interaction_profiles/meta/touch_controller_rift_cv1");
 case ProfileKind::Index:return {"/interaction_profiles/valve/index_controller","/input/squeeze/value","/input/thumbstick","/input/thumbstick/click",{"/input/a/click","/input/a/click"},{"/input/b/click","/input/b/click"},true};
 case ProfileKind::HpMotion:return touchLike("/interaction_profiles/hp/mixed_reality_controller");
 case ProfileKind::MicrosoftMotion:return {"/interaction_profiles/microsoft/motion_controller","/input/squeeze/click","/input/thumbstick","/input/thumbstick/click",{"/input/trackpad/click","/input/trackpad/click"},{"/input/menu/click","/input/menu/click"},true};
 case ProfileKind::SamsungOdyssey:return {"/interaction_profiles/samsung/odyssey_controller","/input/squeeze/click","/input/thumbstick","/input/thumbstick/click",{"/input/trackpad/click","/input/trackpad/click"},{"/input/menu/click","/input/menu/click"},true};
 case ProfileKind::Vive:return {"/interaction_profiles/htc/vive_controller","/input/squeeze/click","/input/trackpad","/input/trackpad/click",{"/input/menu/click","/input/menu/click"},{"/input/trigger/click","/input/trigger/click"},true};
 case ProfileKind::Cosmos:return {"/interaction_profiles/htc/vive_cosmos_controller","/input/squeeze/click","/input/thumbstick","/input/thumbstick/click",{"/input/x/click","/input/a/click"},{"/input/y/click","/input/b/click"},true};
 case ProfileKind::Focus3:return touchLike("/interaction_profiles/htc/vive_focus3_controller");
 case ProfileKind::Pico4:return touchLike("/interaction_profiles/bytedance/pico4_controller");
 case ProfileKind::PicoNeo3:return touchLike("/interaction_profiles/bytedance/pico_neo3_controller");
 case ProfileKind::Simple:return {"/interaction_profiles/khr/simple_controller",nullptr,nullptr,nullptr,{"/input/select/click","/input/select/click"},{"/input/menu/click","/input/menu/click"},false};
 }
 return {};
}
}
