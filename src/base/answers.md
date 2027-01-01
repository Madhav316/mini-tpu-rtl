# Review key
1. Enabled index 6, the seventh advance. A hold adds one wall cycle only.
2. The far corner needs 7 horizontal and 7 vertical hops plus the initial edge.
3. (−128)²=16384. Even 64 such products reach only 2^20.
4. 120/(64×22)=8.52%. Fixed drain and padding both cost slots.
5. Nine spatial positions and 27 entries per patch give (9×27)(27×4), two row tiles.
6. +5 and −4 combine to 1. Clipping individually gives 5.
7. −2.5 rounds to −3. ReLU first gives 0.
8. Two 8-byte beats finish the page, then 14 start at 0x1000.
9. Capture data and strobes, wait for address, commit once and issue one response.
10. Track write counts per expected byte. Final memory alone misses it.
11. No. 1280/78=16.41 B/cycle combined versus 8 serialized. Even reads alone need 13.13.
12. 2048 accumulator bits plus 2×8×7×8 forwarded bits. Unused outer edge registers disappear.
13. Compare matched workloads and corners including added clock load and drain cycles. Integrate total power through completion and normalize by useful MACs.
