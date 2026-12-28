#include "session_attachment.hpp"
#include <cassert>
using namespace edup::vrinput;
int main(){
 SessionAttachment<int> state;
 assert(state.plan(false,1,true)==AttachPlan::Reject);
 assert(state.plan(true,0,true)==AttachPlan::Reject);
 assert(state.plan(true,1,false)==AttachPlan::Reject);
 assert(state.plan(true,1,true)==AttachPlan::Initialize);
 // An initialize failure leaves the state unchanged.
 assert(state.plan(true,1,true)==AttachPlan::Initialize);
 state.initialized(1);
 // Attach failure must allow a retry without initializing a second action set.
 assert(state.plan(true,1,true)==AttachPlan::Reuse);
 assert(state.plan(true,2,true)==AttachPlan::Reject);
 state.sessionAttached();
 assert(state.plan(true,1,true)==AttachPlan::Reject);
 state.sessionReleased();
 assert(state.plan(true,1,true)==AttachPlan::Reuse);
 state.sessionAttached();
 state.shutdown();
 assert(!state.attached&&state.owner==0);
 assert(state.plan(true,2,true)==AttachPlan::Initialize);
}
