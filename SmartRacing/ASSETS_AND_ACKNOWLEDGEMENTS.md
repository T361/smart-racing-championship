# Assets and acknowledgements

## Game assets
All graphics are **generated procedurally** at run time with pygame drawing primitives (cars, icons, panels, checkered
flag, minimap). **No images, sound files or fonts were downloaded or copied** (decision D-10), so there is nothing to
license. The only font used is pygame's built-in default font (`freesansbold.ttf`, GNU FreeFont, GPL with the font
exception that allows use in documents/programs), loaded through `pygame.font.Font(None, size)`.
The asset downloader mentioned in the specification is NOT part of the shipped game and was not needed.

## Third-party libraries (permitted)
| Library | Use | License |
|---|---|---|
| pygame-ce | window, drawing, input | LGPL 2.1 |
| matplotlib | experiment charts (headless Agg backend) | PSF-based / BSD-style |
| numpy | log-log slope fits (illustration only) | BSD-3 |
| reportlab | technical report PDF | BSD |
| pypdf | re-reading and checking the generated PDF | BSD-3 |
| pytest, pytest-cov | tests and coverage | MIT |
| PyInstaller | optional packaging | GPL-2 with bootloader exception |

None of the 12 mandatory algorithms uses a library implementation: no `heapq`, no `sorted()`/`list.sort()` in the code
base outside test oracles / experiment verification, no `networkx`.

## References
Cormen, Leiserson, Rivest, Stein - *Introduction to Algorithms* (CLRS), 4th ed., MIT Press: BFS/DFS (ch. 20),
Dijkstra and Bellman-Ford (ch. 22), MST/Kruskal and union-find (ch. 21 and 19), dynamic programming/0-1 knapsack (ch. 14),
greedy algorithms (ch. 15), heaps/heapsort/quicksort/merge sort (ch. 6, 7, 2). Hart, Nilsson, Raphael (1968) for A*.
All code was written by the group for this project.
