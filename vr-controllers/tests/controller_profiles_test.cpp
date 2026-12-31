#include "controller_profiles.hpp"
#include <cassert>
#include <cstring>
#include <string_view>
using namespace edup::vrinput;
using namespace std::literals;
static_assert(profileSpec(ProfileKind::Index).path=="/interaction_profiles/valve/index_controller"sv);
static_assert(profileSpec(ProfileKind::Index).primary[0]=="/input/a/click"sv);
static_assert(profileSpec(ProfileKind::Index).primary[1]=="/input/a/click"sv);
static_assert(profileSpec(ProfileKind::Index).secondary[0]=="/input/b/click"sv);
static_assert(profileSpec(ProfileKind::Index).secondary[1]=="/input/b/click"sv);
static_assert(profileSpec(ProfileKind::Index).squeeze=="/input/squeeze/value"sv);
static_assert(profileSpec(ProfileKind::Index).stick=="/input/thumbstick"sv);
static_assert(profileSpec(ProfileKind::Index).full);
static_assert(profileSpec(ProfileKind::Touch).primary[0]=="/input/x/click"sv);
static_assert(profileSpec(ProfileKind::TouchPlus).path=="/interaction_profiles/meta/touch_plus_controller"sv);
static_assert(profileSpec(ProfileKind::TouchPlusLegacy).path=="/interaction_profiles/meta/touch_controller_plus"sv);
static_assert(profileSpec(ProfileKind::TouchPlus).secondary[0]=="/input/y/click"sv);
static_assert(profileSpec(ProfileKind::MicrosoftMotion).squeeze=="/input/squeeze/click"sv);
static_assert(profileSpec(ProfileKind::Vive).stick=="/input/trackpad"sv);
static_assert(profileSpec(ProfileKind::HpMotion).primary[1]=="/input/a/click"sv);
static_assert(profileSpec(ProfileKind::Pico4).path=="/interaction_profiles/bytedance/pico4_controller"sv);
static_assert(!profileSpec(ProfileKind::Simple).full);
static_assert(profileSpec(ProfileKind::Simple).squeeze==nullptr);
int main(){
 bool touchPlus=false,legacy=false,touch=false,simple=false;
 for(auto kind:kSuggestedProfiles){
  const auto spec=profileSpec(kind);
  assert(spec.path&&spec.path[0]=='/');
  assert(spec.primary[0]&&spec.primary[1]&&spec.secondary[0]&&spec.secondary[1]);
  if(spec.full)assert(spec.squeeze&&spec.stick&&spec.stickClick);
  touchPlus|=std::strcmp(spec.path,"/interaction_profiles/meta/touch_plus_controller")==0;
  legacy|=std::strcmp(spec.path,"/interaction_profiles/meta/touch_controller_plus")==0;
  touch|=std::strcmp(spec.path,"/interaction_profiles/oculus/touch_controller")==0;
  simple|=std::strcmp(spec.path,"/interaction_profiles/khr/simple_controller")==0;
 }
 assert(touchPlus&&legacy&&touch&&simple);
 return 0;
}
