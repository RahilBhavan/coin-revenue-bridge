-- One pinned definition at a time. Revenue in USD millions, volume in USD billions.
WITH pair AS (
 SELECT a.r r0,b.r r1,a.v v0,b.v v1,a.r/a.v y0,b.r/b.v y1
 FROM inputs a JOIN inputs b ON a.family=b.family
 WHERE a.q=? AND b.q=? AND a.family=?
), steps AS (
 SELECT (v1-v0)*y0 vf, (v1-v0)*y1 vl, v1*(y1-y0) yl, v0*(y1-y0) yf, r1-r0 delta FROM pair
)
SELECT vf,yl,delta FROM steps UNION ALL
SELECT vl,yf,delta FROM steps UNION ALL
SELECT (vf+vl)/2,(yl+yf)/2,delta FROM steps;
