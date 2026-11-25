#include "NativeChecksum.h"
#include <iostream>
int main() {
    fuckre::NativeChecksum sum;unsigned kind,value;
    while(std::cin>>kind>>value) {
        if(kind==0)sum.add_word(value);
        else if(kind==1)sum.add_bool(value);
        else if(kind==2)sum.reset();
        else if(kind==3)sum.add_short(value);
        else if(kind==4)sum.add_string(std::to_string(value));
        else return 2;
        std::cout<<sum.value()<<' '<<sum.pending()<<' '<<sum.buffer_word()<<'\n';
    }
}
