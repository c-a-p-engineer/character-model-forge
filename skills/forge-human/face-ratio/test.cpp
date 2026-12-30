#include "face_ratio.hpp"
#include <cassert>
#include <iostream>
#include <limits>
#include <random>
using namespace forge::face;
static bool eq(double a,double b){return std::abs(a-b)<1e-10;}
template<class F> void rejected(F f) {bool bad=false;try{f();}catch(const std::invalid_argument&){bad=true;}assert(bad);}
void verify(const Params& p,const Layout& s){
  double sum=0;for(double x:s.vertical){assert(x>0);sum+=x;}assert(eq(sum,1.));
  assert(eq(2*s.eye_w+s.gap+2*s.margin,s.eye_span));
  assert(s.margin>0&&s.gap>0&&s.eye_w>0);
  assert(valid_lids(s.upper_left,s.lower_left)&&valid_lids(s.upper_right,s.lower_right));
  assert(eq(cubic(s.upper_right,.5).y-cubic(s.lower_right,.5).y,p.aperture));
  for(int i=0;i<=100;++i){
    const double t=i/100.;
    const auto u=cubic(s.upper_right,t),l=cubic(s.lower_right,t);
    const auto um=cubic(s.upper_left,1-t),lm=cubic(s.lower_left,1-t);
    assert(eq(u.x,-um.x)&&eq(u.y,um.y)&&eq(l.x,-lm.x)&&eq(l.y,lm.y));
    if(i>0&&i<100) assert(u.y>l.y);
    assert(std::abs(u.x)<=width_at(s,u.y)&&std::abs(l.x)<=width_at(s,l.y));
  }
  assert(eq(width_at(s,0),0)&&eq(width_at(s,s.H),0));
  for(std::size_t i=1;i+1<s.contour_y.size();++i){
    auto y=s.contour_y[i],h=1e-7;
    const auto left=(width_at(s,y)-width_at(s,y-h))/h;
    const auto right=(width_at(s,y+h)-width_at(s,y))/h;
    assert(std::abs(left-right)<1e-4); // C1 joins of width profile
  }
  assert(s.iris_diameter<=s.globe_diameter);
  assert(s.mouth+s.lip_height*.5<s.nose);
  assert(s.nose_projection<s.skull_depth);
}
int main(){
  Params p;const auto s=build(p);verify(p,s);
  assert(eq(s.W,.8)&&eq(s.H,1.2)&&eq(s.nose_w,.12));
  // The normalized model uses F, W and H separately.
  assert(eq(p.aperture/s.H, .16/1.2));
  auto moved=p;moved.nose_projection_W*=1.5;auto s2=build(moved);verify(moved,s2);
  assert(eq(s2.nose_height,s.nose_height)&&!eq(s2.nose_projection,s.nose_projection));
  auto wide_iris=p;wide_iris.iris_per_globe=.99;auto s3=build(wide_iris);
  assert(s3.iris_diameter>p.aperture);verify(wide_iris,s3); // aperture occlusion is normal
  auto crossed=s.upper_right;crossed[1].y=s.lower_right[1].y-.2;
  assert(!valid_lids(crossed,s.lower_right));
  rejected([&]{auto a=p;a.width=std::numeric_limits<double>::quiet_NaN();build(a);});
  rejected([&]{auto a=p;a.nose_width=std::numeric_limits<double>::infinity();build(a);});
  rejected([&]{auto a=p;a.vertical[0]=0;build(a);});
  rejected([&]{auto a=p;a.vertical[0]=1e300;build(a);});
  rejected([&]{auto a=p;a.eye_width_share=.49;a.eye_gap_share=.2;build(a);});
  rejected([&]{auto a=p;a.eye_gap_share=.999;build(a);});
  rejected([&]{auto a=p;a.eye_tilt_deg=89;build(a);});
  rejected([&]{auto a=p;a.aperture=1;build(a);});
  rejected([&]{auto a=p;a.iris_per_globe=1.01;build(a);});
  rejected([&]{auto a=p;a.globe_per_eye=99;build(a);});
  rejected([&]{auto a=p;a.jaw_width=a.width;build(a);});
  rejected([&]{auto a=p;a.mouth_width_W=2;build(a);});
  rejected([&]{auto a=p;a.lip_height_F=.4;build(a);});
  rejected([&]{auto a=p;a.nose_width=2;build(a);});
  rejected([&]{auto a=p;a.nose_projection_W=2;build(a);});
  // Deterministic constrained exploration. Failures may be rejected; never emitted as valid.
  std::mt19937 rng(20261230);std::uniform_real_distribution<double> d(.7,1.3);
  int accepted=0,invalid=0;
  for(int i=0;i<1000;++i){
    auto a=p;
    a.eye_width_share*=d(rng);a.eye_gap_share*=d(rng);
    a.aperture*=d(rng);a.nose_projection_W*=d(rng);a.mouth_width_W*=d(rng);
    a.width*=d(rng);a.jaw_width*=d(rng);a.eye_tilt_deg*=d(rng);
    for(auto& v:a.vertical)v*=d(rng);
    try{auto b=build(a);verify(a,b);++accepted;}catch(const std::invalid_argument&){++invalid;}
  }
  assert(accepted>0&&invalid>0&&accepted+invalid==1000);
  std::cout<<"unit checks passed; deterministic exploration seed 20261230: "<<accepted<<" accepted, "<<invalid<<" rejected\n";
}
