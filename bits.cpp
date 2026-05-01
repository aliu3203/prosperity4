#include <iostream>

int logicalNeg(int x){
    return ~((x^(~x+1)) >>31)& (1) & (~(x >> 31)&1);
}

int main(){
    std::cout << logicalNeg(0);
    return 0;
}
