// C++17. Stylized starting values, not anatomical norms. One common unit, +Y posterior.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <iomanip>
#include <string>
int main(int argc,char**argv)try{
 if(argc!=6){std::cerr<<"neck-fit head_width neck_width neck_depth centerY chinY\n";return 1;}
 auto val=[](const std::string&s){size_t n;auto v=std::stod(s,&n);if(n!=s.size()||!std::isfinite(v))throw 2;return v;};
 double H=val(argv[1]),N=val(argv[2]),D=val(argv[3]),Y=val(argv[4]),J=val(argv[5]);
 if(H<=0||N<=0||D<=0||Y<=J)return 2;
 double W=std::clamp(.4*N+.6*.39*H,.36*H,.42*H);
 double d=std::clamp(.5*D+.5*1.10*W,1.04*W,1.16*W);
 double off=(Y-J)-.46*H;
 if(std::abs(off)>.23*H||std::abs(W/N-1)>.20||std::abs(d/D-1)>.20)return 3;
 std::cout<<std::setprecision(10)<<W<<" "<<d<<" "<<Y-.36*off<<" "<<.64*off<<"\n";
 return 0;
}catch(...){return 2;}
