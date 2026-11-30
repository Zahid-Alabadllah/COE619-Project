"""Fixed rolling AR2 candidate;20 resolved pairs, ridge1e-6, no future inputs."""
def ar(v,t):
 start=max(1,t-20);n=t-start
 if n<10:return v[t]
 rows=[(v[j],v[j-1],v[j+1]) for j in range(start,t)]
 mx=sum(x for x,z,y in rows)/n;mz=sum(z for x,z,y in rows)/n;my=sum(y for x,z,y in rows)/n
 xx=sum((x-mx)**2 for x,z,y in rows)+1e-6;zz=sum((z-mz)**2 for x,z,y in rows)+1e-6
 xz=sum((x-mx)*(z-mz) for x,z,y in rows);xy=sum((x-mx)*(y-my) for x,z,y in rows);zy=sum((z-mz)*(y-my) for x,z,y in rows)
 det=xx*zz-xz*xz;b=(xy*zz-zy*xz)/det;c=(zy*xx-xy*xz)/det
 return max(0,min(1,my+b*(v[t]-mx)+c*(v[t-1]-mz)))
