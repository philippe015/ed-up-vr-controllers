#pragma once
namespace edup::vrinput {
enum class AttachPlan { Reject, Initialize, Reuse };
// Action sets belong to the instance. A new session on that instance can reuse them.
template<class Instance> struct SessionAttachment {
 Instance owner{};
 bool attached=false;
 AttachPlan plan(bool requested, Instance candidate, bool validSession) const noexcept {
  if(!requested||!candidate||!validSession||attached)return AttachPlan::Reject;
  if(!owner)return AttachPlan::Initialize;
  return owner==candidate?AttachPlan::Reuse:AttachPlan::Reject;
 }
 void initialized(Instance candidate) noexcept {owner=candidate;}
 void sessionAttached() noexcept {attached=true;}
 void sessionReleased() noexcept {attached=false;}
 void shutdown() noexcept {attached=false;owner={};}
};
}
