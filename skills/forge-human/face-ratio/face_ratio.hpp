#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
#include <string>

namespace forge::face {
inline constexpr double pi=3.14159265358979323846;
struct Point { double x,y; };  // coordinates in units of hairline-to-chin F
using Curve=std::array<Point,4>;
struct Observed { double mean,sd; };
// Liu et al. 2019, Table 3: mixed demographic 2D Japanese animated characters.
// Not adult-only and not aesthetic acceptance thresholds. Vertical normalization F.
inline constexpr Observed face_width_F{.80,.16}, eye_aperture_F{.16,.08},
  nose_width_F{.12,.06}, jaw_width_F{.65,.15},
  hairline_brow_F{.29,.08}, brow_nose_F{.37,.068},
  nose_mouth_F{.12,.04}, mouth_chin_F{.21,.055};

struct Params {
  // Measured-prior seeds: vertical means normalized to resolve table rounding.
  std::array<double,4> vertical{{.29,.37,.12,.21}};
  double width=.80, aperture=.16, nose_width=.12, jaw_width=.65;
  // The following are editable design hypotheses, NOT published adult-anime ranges.
  double skull_height=1.20, eye_level=.64, eye_tilt_deg=2,
    eye_width_share=.25, eye_gap_share=.22, upper_lid_share=.55,
    globe_per_eye=1.15, iris_per_globe=.58,
    mouth_width_W=.34, lip_height_F=.025,
    nose_projection_W=.08, skull_depth_W=.90;
  // Exact 2D symmetry by construction. Asymmetric features belong to another layer.
};

struct Layout {
  double W,H,brow,nose,mouth,eye_y,eye_span,eye_w,gap,margin;
  double globe_diameter,iris_diameter,nose_projection,skull_depth;
  std::array<double,7> contour_y, contour_half_width;
  std::array<double,4> vertical;
  Curve upper_right,lower_right,upper_left,lower_left;
  double mouth_w,lip_height,nose_w,nose_height;
};

inline void require(bool ok,const char* message) {
  if(!ok) throw std::invalid_argument(message);
}
inline bool finite(double x){return std::isfinite(x);}
inline double width_at(const Layout& s,double y) {
  require(finite(y)&&y>=0&&y<=s.H,"contour y outside [0,H]");
  for(std::size_t i=1;i<s.contour_y.size();++i) {
    if(y<=s.contour_y[i]) {
      const auto a=s.contour_y[i-1],b=s.contour_y[i];
      const auto w0=s.contour_half_width[i-1],w1=s.contour_half_width[i];
      const auto t=(y-a)/(b-a);
      // Elliptic bottom/top caps have horizontal tangents at the midline;
      // smoothstep interpolants have zero derivative at all other junctions.
      if(i==1) return w1*std::sqrt(std::max(0.,1-(1-t)*(1-t)));
      if(i+1==s.contour_y.size()) return w0*std::sqrt(std::max(0.,1-t*t));
      return w0+(w1-w0)*(t*t*(3-2*t));
    }
  }
  return 0;
}
inline double minimum_width(const Layout& s,double lo,double hi) {
  require(lo>=0&&lo<=hi&&hi<=s.H,"contour interval outside head");
  double w=std::min(width_at(s,lo),width_at(s,hi));
  for(std::size_t i=0;i<s.contour_y.size();++i)
    if(s.contour_y[i]>=lo&&s.contour_y[i]<=hi) w=std::min(w,s.contour_half_width[i]);
  return w;
}
inline Point cubic(const Curve& c,double t) {
  require(finite(t)&&t>=0&&t<=1,"Bezier t outside [0,1]");
  const double u=1-t;
  return {u*u*u*c[0].x+3*u*u*t*c[1].x+3*u*t*t*c[2].x+t*t*t*c[3].x,
          u*u*u*c[0].y+3*u*u*t*c[1].y+3*u*t*t*c[2].y+t*t*t*c[3].y};
}
inline Curve mirror(const Curve& c) {
  Curve r{};
  for(std::size_t i=0;i<c.size();++i) r[i]={-c[c.size()-1-i].x,c[c.size()-1-i].y};
  return r;
}
inline bool valid_lids(const Curve& u,const Curve& l) {
  for(std::size_t i=0;i<4;++i) {
    if(!finite(u[i].x)||!finite(u[i].y)||!finite(l[i].x)||!finite(l[i].y)||u[i].x!=l[i].x) return false;
    if(i>0&&u[i].x<=u[i-1].x) return false;
    if((i==0||i==3)?u[i].y!=l[i].y:u[i].y<=l[i].y) return false;
  }
  // Shared increasing x(t), equal endpoints, positive internal y differences:
  // Bernstein basis guarantees no crossings on (0,1), without a sampling guarantee.
  return true;
}

inline Layout build(const Params& p) {
  Layout s{};
  double total=0;
  for(double x:p.vertical) {
    require(finite(x)&&x>0,"vertical segments must be finite and positive");
    total+=x;
  }
  require(finite(total)&&total>0,"vertical segments overflow");
  for(std::size_t i=0;i<4;++i) s.vertical[i]=p.vertical[i]/total;
  s.brow=1-s.vertical[0]; s.nose=s.brow-s.vertical[1]; s.mouth=s.nose-s.vertical[2];
  require(1>s.brow&&s.brow>s.nose&&s.nose>s.mouth&&s.mouth>0,"degenerate normalized vertical segments");
  for(double x:{p.width,p.skull_height,p.aperture,p.nose_width,p.jaw_width,p.globe_per_eye,
               p.iris_per_globe,p.mouth_width_W,p.lip_height_F,p.nose_projection_W,p.skull_depth_W})
    require(finite(x)&&x>0,"size parameters must be finite and positive");
  for(double x:{p.eye_level,p.eye_width_share,p.eye_gap_share,p.upper_lid_share})
    require(finite(x)&&x>0&&x<1,"eye fractions must be strictly between 0 and 1");
  require(finite(p.eye_tilt_deg)&&std::abs(p.eye_tilt_deg)<89,"eye tilt must lie strictly between -89 and 89 degrees");
  require(p.skull_height>1&&p.jaw_width<p.width,"skull height must exceed F; jaw must be narrower than cheeks");
  require(p.iris_per_globe<=1&&p.globe_per_eye>=1,"iris must not exceed globe; globe must cover eye width");
  s.W=p.width; s.H=p.skull_height;
  // Smooth symmetric contour proxy, not a generated mesh. Jaw/cheek y positions
  // are policy hypotheses tied to landmarks, not measurements from Liu et al.
  s.contour_y={0,s.mouth*.83,s.nose+(s.brow-s.nose)*.24,s.brow,1.,(1.+s.H)*.5,s.H};
  s.contour_half_width={0,p.jaw_width*.5,s.W*.5,s.W*.47,s.W*.37,s.W*.24,0};
  for(std::size_t i=1;i<s.contour_y.size();++i)
    require(s.contour_y[i]>s.contour_y[i-1],"head contour profile is degenerate");
  s.eye_y=s.nose+p.eye_level*(s.brow-s.nose);
  // Conservative Bezier control hull. Determine eye span over an envelope that
  // also accounts for the requested tilt at full possible face width.
  const auto slope=std::tan(p.eye_tilt_deg*pi/180);
  const auto tilt_bound=std::abs(slope)*s.W*p.eye_width_share*.5;
  double lo=s.eye_y-p.aperture*(1-p.upper_lid_share)*4/3-tilt_bound;
  double hi=s.eye_y+p.aperture*p.upper_lid_share*4/3+tilt_bound;
  require(lo>s.nose&&hi<s.H,"eyelid envelope overlaps nose baseline or exceeds skull");
  s.eye_span=2*minimum_width(s,lo,hi);
  s.eye_w=s.eye_span*p.eye_width_share; s.gap=s.eye_span*p.eye_gap_share;
  s.margin=(s.eye_span-2*s.eye_w-s.gap)*.5;
  require(s.eye_w>0&&s.gap>0&&s.margin>0,"eye widths plus gap leave no positive side margin");
  const auto x0=s.gap*.5;
  for(std::size_t i=0;i<4;++i) {
    const double t=i/3.,x=x0+t*s.eye_w,base=s.eye_y+(t-.5)*s.eye_w*slope;
    s.upper_right[i]={x,base}; s.lower_right[i]={x,base};
    if(i==1||i==2) {
      s.upper_right[i].y+=4./3*p.aperture*p.upper_lid_share;
      s.lower_right[i].y-=4./3*p.aperture*(1-p.upper_lid_share);
    }
  }
  require(valid_lids(s.upper_right,s.lower_right),"crossed or degenerate right eyelids");
  s.upper_left=mirror(s.upper_right);s.lower_left=mirror(s.lower_right);
  require(valid_lids(s.upper_left,s.lower_left),"crossed or degenerate left eyelids");
  s.globe_diameter=s.eye_w*p.globe_per_eye;
  s.iris_diameter=s.globe_diameter*p.iris_per_globe;
  // Here globe/iris dimensions are conceptual projected diameters, not 3D collision tests.
  // Iris may extend outside eyelid aperture; visibility is handled by an eyelid mask later.
  require(finite(s.globe_diameter)&&finite(s.iris_diameter)&&s.globe_diameter>0&&s.iris_diameter>0&&s.globe_diameter<=2*x0+s.eye_w,
          "eye globes would overlap at the shared depth in symmetric layout");
  s.mouth_w=p.mouth_width_W*s.W;s.lip_height=p.lip_height_F;
  require(s.mouth-s.lip_height*.5>0&&s.mouth+s.lip_height*.5<s.nose,"mouth height overlaps chin or nose");
  require(s.mouth_w*.5<minimum_width(s,s.mouth-s.lip_height*.5,s.mouth+s.lip_height*.5),
          "mouth extends beyond face contour");
  s.nose_w=p.nose_width;s.nose_height=s.brow-s.nose;
  require(s.nose_w*.5<width_at(s,s.nose),"nose extends beyond face contour");
  s.nose_projection=p.nose_projection_W*s.W;s.skull_depth=p.skull_depth_W*s.W;
  require(finite(s.nose_projection)&&finite(s.skull_depth)&&s.nose_projection<s.skull_depth,
          "nose projection must be smaller than skull depth in this proxy");
  return s;
}
} // namespace forge::face
