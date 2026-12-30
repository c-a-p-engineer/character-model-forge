#include "face_ratio.hpp"
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
using namespace forge::face;

static void curve_json(std::ostream& o,const Curve& c){
  o<<'[';
  for(std::size_t i=0;i<c.size();++i) {if(i)o<<',';o<<'['<<c[i].x<<','<<c[i].y<<']';}
  o<<']';
}
static void json(std::ostream& o,const Params& p,const Layout& s){
  o<<std::setprecision(15)<<"{\n  \"schema\":\"face-ratio/0.1\",\n  \"coordinate\":\"F=hairline_to_chin; y-up, x-right; conceptual frontal layout\",\n"
    <<"  \"prior\":\"Liu2019 mixed Japanese animation sample; not adult-only preference\",\n"
    <<"  \"W_over_F\":"<<s.W<<", \"H_over_F\":"<<s.H<<",\n  \"vertical_F\":[";
  for(std::size_t i=0;i<4;++i){if(i)o<<',';o<<s.vertical[i];}
  o<<"],\n  \"brow_y_F\":"<<s.brow<<", \"nose_base_y_F\":"<<s.nose<<", \"mouth_y_F\":"<<s.mouth<<",\n";
  o<<"  \"eye_y_F\":"<<s.eye_y<<", \"eye_width_W\":"<<s.eye_w/s.W
    <<", \"eye_aperture_F\":"<<p.aperture<<", \"eye_aperture_H\":"<<p.aperture/s.H
    <<", \"eye_gap_W\":"<<s.gap/s.W<<", \"eye_margin_W\":"<<s.margin/s.W
    <<", \"eye_envelope_width_W\":"<<s.eye_span/s.W<<",\n";
  o<<"  \"globe_diameter_W\":"<<s.globe_diameter/s.W<<", \"iris_diameter_over_globe\":"<<s.iris_diameter/s.globe_diameter
    <<", \"mouth_width_W\":"<<s.mouth_w/s.W<<", \"mouth_y_over_lower_face\":"<<s.mouth/s.nose<<", \"lip_height_F\":"<<s.lip_height<<",\n";
  o<<"  \"nose_width_F\":"<<s.nose_w<<", \"nose_height_F\":"<<s.nose_height<<", \"nose_projection_W\":"<<s.nose_projection/s.W
    <<", \"jaw_width_F\":"<<p.jaw_width<<", \"skull_depth_W\":"<<s.skull_depth/s.W<<",\n";
  o<<"  \"contour_nodes_F\":[";
  for(std::size_t i=0;i<s.contour_y.size();++i){if(i)o<<',';o<<'['<<s.contour_half_width[i]<<','<<s.contour_y[i]<<']';}
  o<<"],\n  \"upper_right_F\":";curve_json(o,s.upper_right);o<<",\n  \"lower_right_F\":";curve_json(o,s.lower_right);
  o<<",\n  \"upper_left_F\":";curve_json(o,s.upper_left);o<<",\n  \"lower_left_F\":";curve_json(o,s.lower_left);
  o<<",\n  \"geometry_proxy_valid\":true,\n  \"mesh_collision_valid\":null, \"motion_valid\":null, \"aesthetic_valid\":null\n}\n";
}
static double number(const std::string& a){
  std::size_t n=0;double v=std::stod(a,&n);
  if(n!=a.size()||!std::isfinite(v))throw std::invalid_argument("not a finite number: "+a);
  return v;
}
int main(int argc,char** argv){
  Params p;
  std::map<std::string,double*> opts{
    {"width",&p.width},{"aperture",&p.aperture},{"nose-width",&p.nose_width},{"jaw-width",&p.jaw_width},
    {"hairline-brow",&p.vertical[0]},{"brow-nose",&p.vertical[1]},{"nose-mouth",&p.vertical[2]},{"mouth-chin",&p.vertical[3]},
    {"skull-height",&p.skull_height},{"eye-level",&p.eye_level},{"eye-tilt",&p.eye_tilt_deg},
    {"eye-width-share",&p.eye_width_share},{"eye-gap-share",&p.eye_gap_share},{"upper-lid-share",&p.upper_lid_share},
    {"globe-per-eye",&p.globe_per_eye},{"iris-per-globe",&p.iris_per_globe},{"mouth-width",&p.mouth_width_W},
    {"lip-height",&p.lip_height_F},{"nose-projection",&p.nose_projection_W},{"skull-depth",&p.skull_depth_W}};
  try{
    std::set<std::string> seen;
    for(int i=1;i<argc;++i){
      std::string k=argv[i];
      if(k=="--help"){
        std::cout<<"face-ratio [--parameter finite_number]...\nOutputs normalized numerical JSON; not a mesh generator.\n";
        for(const auto& kv:opts) std::cout<<"--"<<std::left<<std::setw(22)<<kv.first<<" default "<<*kv.second<<'\n';
        return 0;
      }
      if(k.rfind("--",0)!=0||!opts.count(k.substr(2)))throw std::invalid_argument("unknown option: "+k);
      if(!seen.insert(k).second||i+1>=argc)throw std::invalid_argument("duplicate or missing argument: "+k);
      *opts.at(k.substr(2))=number(argv[++i]);
    }
    const auto s=build(p);json(std::cout,p,s);return 0;
  }catch(const std::exception& e){std::cerr<<"INVALID: "<<e.what()<<'\n';return 2;}
}
