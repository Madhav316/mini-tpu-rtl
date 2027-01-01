# Design review
1. When does p=1 reach (2,3)? What if one hold intervenes?
2. Why does K=1 still require 15 enabled edges?
3. Which signed product has largest magnitude? Can K=64 overflow?
4. For m=3,n=5,K=8 what fraction of slots do useful work?
5. Lower 5×5×3 input with four 3×3 filters. What GEMM shape results?
6. Why is applying ReLU to each K chunk wrong? Give a counterexample.
7. Quantize −5 with scale 1 and shift 1 with and without ReLU.
8. How does a 16-beat request at 0xFF0 split?
9. What if W arrives before AW?
10. Which checker catches a duplicated write of identical data?
11. Can the bus sustain continuous full K=64 tiles at equal clock?
12. Why are there 2944 flip-flops instead of 3072?
13. What would establish that adding pipeline stages saves energy?
