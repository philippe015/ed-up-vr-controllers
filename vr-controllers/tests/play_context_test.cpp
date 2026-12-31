#include "play_context.hpp"
#include <cassert>
using namespace edup::vrinput::foot;
int main(){
 assert(classifyPlayMode(false,true,true,true,false,false,false,0)==PlayMode::None);
 assert(classifyPlayMode(true,true,true,true,true,false,false,0)==PlayMode::OnFoot);
 assert(classifyPlayMode(true,true,true,false,true,true,false,1)==PlayMode::Ship);
 assert(classifyPlayMode(true,true,true,false,true,true,false,2)==PlayMode::Ship);
 assert(classifyPlayMode(true,true,true,false,true,true,false,4)==PlayMode::Srv);
 assert(classifyPlayMode(true,true,true,false,true,false,false,0)==PlayMode::Ui);
 assert(classifyPlayMode(true,false,false,false,false,false,false,0)==PlayMode::Ui);
 assert(classifyPlayMode(true,true,true,true,true,false,true,0)==PlayMode::Ui);
 return 0;
}
