# Experiment summary (auto-generated from results/raw/*.csv)

Environment: Linux-7.0.0-42-generic-x86_64-with-glibc2.39; CPU 13th Gen Intel(R) Core(TM) i7-1355U; RAM 31.0 GiB; Python 3.12.3; interpreted CPython source (not PyInstaller).

## Experiment 1 - BFS / DFS

| graph | V | E | algo | visited | examined_edges | mean_ms | median_ms | std_ms |
|---|---|---|---|---|---|---|---|---|
| sparse E~2V | 100 | 197 | BFS | 100 | 394 | 0.141 | 0.141 | 0.004 |
| sparse E~2V | 100 | 197 | DFS | 100 | 394 | 0.242 | 0.243 | 0.008 |
| sparse E~2V | 500 | 998 | BFS | 500 | 1996 | 0.650 | 0.653 | 0.014 |
| sparse E~2V | 500 | 998 | DFS | 500 | 1996 | 1.198 | 1.097 | 0.189 |
| sparse E~2V | 1000 | 1999 | BFS | 1000 | 3998 | 1.406 | 1.389 | 0.031 |
| sparse E~2V | 1000 | 1999 | DFS | 1000 | 3998 | 2.229 | 2.236 | 0.042 |
| sparse E~2V | 5000 | 9999 | BFS | 5000 | 19998 | 8.607 | 8.222 | 1.022 |
| sparse E~2V | 5000 | 9999 | DFS | 5000 | 19998 | 13.156 | 13.246 | 0.336 |
| sparse E~2V | 10000 | 19999 | BFS | 10000 | 39998 | 23.220 | 22.787 | 2.011 |
| sparse E~2V | 10000 | 19999 | DFS | 10000 | 39998 | 35.908 | 35.362 | 2.287 |
| sparse E~2V | 50000 | 99997 | BFS | 50000 | 199994 | 197.765 | 191.446 | 8.469 |
| sparse E~2V | 50000 | 99997 | DFS | 50000 | 199994 | 253.179 | 250.652 | 8.649 |
| dense E~10V | 100 | 989 | BFS | 100 | 1978 | 0.447 | 0.440 | 0.016 |
| dense E~10V | 100 | 989 | DFS | 100 | 1978 | 0.677 | 0.672 | 0.015 |
| dense E~10V | 500 | 4991 | BFS | 500 | 9982 | 2.693 | 2.654 | 0.120 |
| dense E~10V | 500 | 4991 | DFS | 500 | 9982 | 5.078 | 4.282 | 1.404 |
| dense E~10V | 1000 | 9991 | BFS | 1000 | 19982 | 7.065 | 6.167 | 2.257 |
| dense E~10V | 1000 | 9991 | DFS | 1000 | 19982 | 9.123 | 8.810 | 0.816 |
| dense E~10V | 5000 | 49991 | BFS | 5000 | 99982 | 59.335 | 58.116 | 4.543 |
| dense E~10V | 5000 | 49991 | DFS | 5000 | 99982 | 83.818 | 83.800 | 5.466 |
| dense E~10V | 10000 | 99990 | BFS | 10000 | 199980 | 147.069 | 142.895 | 11.424 |
| dense E~10V | 10000 | 99990 | DFS | 10000 | 199980 | 195.063 | 193.656 | 6.443 |
| dense E~10V | 50000 | 499984 | BFS | 50000 | 999968 | 893.230 | 893.801 | 11.798 |
| dense E~10V | 50000 | 499984 | DFS | 50000 | 999968 | 1318.628 | 1299.507 | 82.552 |
| E~V log2 V | 100 | 655 | BFS | 100 | 1310 | 0.315 | 0.311 | 0.010 |
| E~V log2 V | 100 | 655 | DFS | 100 | 1310 | 0.515 | 0.505 | 0.028 |
| E~V log2 V | 500 | 4473 | BFS | 500 | 8946 | 2.404 | 2.368 | 0.119 |
| E~V log2 V | 500 | 4473 | DFS | 500 | 8946 | 3.648 | 3.643 | 0.123 |
| E~V log2 V | 1000 | 9956 | BFS | 1000 | 19912 | 7.111 | 6.152 | 2.744 |
| E~V log2 V | 1000 | 9956 | DFS | 1000 | 19912 | 9.219 | 8.982 | 0.765 |
| E~V log2 V | 5000 | 61426 | BFS | 5000 | 122852 | 84.205 | 78.116 | 22.929 |
| E~V log2 V | 5000 | 61426 | DFS | 5000 | 122852 | 110.346 | 104.021 | 13.219 |
| E~V log2 V | 10000 | 132859 | BFS | 10000 | 265718 | 215.113 | 208.944 | 27.814 |
| E~V log2 V | 10000 | 132859 | DFS | 10000 | 265718 | 265.645 | 264.058 | 3.931 |
| E~V log2 V | 50000 | 780459 | BFS | 50000 | 1560918 | 1458.724 | 1442.583 | 48.945 |
| E~V log2 V | 50000 | 780459 | DFS | 50000 | 1560918 | 2084.128 | 2086.635 | 17.214 |
| circuit | 28 | 37 | BFS | 28 | 74 | 0.061 | 0.057 | 0.009 |
| circuit | 28 | 37 | DFS | 28 | 74 | 0.080 | 0.079 | 0.003 |
| circuit | 28 | 35 | BFS | 28 | 70 | 0.060 | 0.056 | 0.013 |
| circuit | 28 | 35 | DFS | 28 | 70 | 0.074 | 0.072 | 0.004 |
| circuit | 45 | 79 | BFS | 45 | 108 | 0.076 | 0.075 | 0.003 |
| circuit | 45 | 79 | DFS | 45 | 158 | 0.117 | 0.116 | 0.006 |

## Experiment 2 - Dijkstra / A* (Balanced preset)

| instance | V | preset | algo | expanded | relaxed | heap_push | heap_pop | cost | mean_ms |
|---|---|---|---|---|---|---|---|---|---|
| random | 50 | Balanced | Dijkstra | 50 | 60 | 61 | 61 | 1.249023256 | 1.019 |
| random | 50 | Balanced | A* (ratio heuristic) | 50 | 70 | 71 | 69 | 1.249023256 | 0.921 |
| random | 50 | Balanced | A* (h=0, weak) | 50 | 60 | 61 | 61 | 1.249023256 | 0.826 |
| random | 50 | Speed | Dijkstra | 50 | 64 | 65 | 63 | 1.164992721 | 1.087 |
| random | 50 | Speed | A* (ratio heuristic) | 50 | 67 | 68 | 64 | 1.164992721 | 2.965 |
| random | 50 | Speed | A* (h=0, weak) | 50 | 64 | 65 | 63 | 1.164992721 | 2.323 |
| random | 50 | Economy | Dijkstra | 50 | 65 | 66 | 66 | 1.314106598 | 2.173 |
| random | 50 | Economy | A* (ratio heuristic) | 50 | 69 | 70 | 69 | 1.314106598 | 1.716 |
| random | 50 | Economy | A* (h=0, weak) | 50 | 65 | 66 | 66 | 1.314106598 | 1.310 |
| random | 50 | Safety | Dijkstra | 50 | 67 | 68 | 68 | 1.000965083 | 1.405 |
| random | 50 | Safety | A* (ratio heuristic) | 50 | 67 | 68 | 68 | 1.000965083 | 1.529 |
| random | 50 | Safety | A* (h=0, weak) | 50 | 67 | 68 | 68 | 1.000965083 | 1.949 |
| random | 100 | Balanced | Dijkstra | 96 | 133 | 134 | 122 | 1.073595815 | 4.653 |
| random | 100 | Balanced | A* (ratio heuristic) | 71 | 139 | 140 | 77 | 1.073595815 | 2.429 |
| random | 100 | Balanced | A* (h=0, weak) | 96 | 133 | 134 | 122 | 1.073595815 | 1.733 |
| random | 100 | Speed | Dijkstra | 95 | 131 | 132 | 116 | 0.998056783 | 2.183 |
| random | 100 | Speed | A* (ratio heuristic) | 68 | 134 | 135 | 76 | 0.998056783 | 3.248 |
| random | 100 | Speed | A* (h=0, weak) | 95 | 131 | 132 | 116 | 0.998056783 | 1.765 |
| random | 100 | Economy | Dijkstra | 98 | 137 | 138 | 132 | 1.049549438 | 4.079 |
| random | 100 | Economy | A* (ratio heuristic) | 81 | 143 | 144 | 100 | 1.049549438 | 2.957 |
| random | 100 | Economy | A* (h=0, weak) | 98 | 137 | 138 | 132 | 1.049549438 | 2.206 |
| random | 100 | Safety | Dijkstra | 58 | 130 | 131 | 64 | 0.490997166 | 1.611 |
| random | 100 | Safety | A* (ratio heuristic) | 36 | 107 | 108 | 37 | 0.490997166 | 0.974 |
| random | 100 | Safety | A* (h=0, weak) | 58 | 130 | 131 | 64 | 0.490997166 | 2.307 |
| random | 500 | Balanced | Dijkstra | 411 | 681 | 682 | 482 | 0.97652222 | 22.759 |
| random | 500 | Balanced | A* (ratio heuristic) | 229 | 624 | 625 | 254 | 0.97652222 | 9.454 |
| random | 500 | Balanced | A* (h=0, weak) | 411 | 681 | 682 | 482 | 0.97652222 | 8.129 |
| random | 500 | Speed | Dijkstra | 356 | 683 | 684 | 411 | 0.837809172 | 13.190 |
| random | 500 | Speed | A* (ratio heuristic) | 156 | 530 | 531 | 169 | 0.837809172 | 4.682 |
| random | 500 | Speed | A* (h=0, weak) | 356 | 683 | 684 | 411 | 0.837809172 | 7.477 |
| random | 500 | Economy | Dijkstra | 446 | 694 | 695 | 548 | 0.944566451 | 10.436 |
| random | 500 | Economy | A* (ratio heuristic) | 313 | 680 | 681 | 351 | 0.944566451 | 7.280 |
| random | 500 | Economy | A* (h=0, weak) | 446 | 694 | 695 | 548 | 0.944566451 | 13.621 |
| random | 500 | Safety | Dijkstra | 366 | 704 | 705 | 428 | 0.729281539 | 15.092 |
| random | 500 | Safety | A* (ratio heuristic) | 267 | 663 | 664 | 291 | 0.729281539 | 10.297 |
| random | 500 | Safety | A* (h=0, weak) | 366 | 704 | 705 | 428 | 0.729281539 | 10.977 |
| random | 1000 | Balanced | Dijkstra | 464 | 1204 | 1205 | 504 | 0.794328688 | 32.501 |
| random | 1000 | Balanced | A* (ratio heuristic) | 160 | 668 | 669 | 169 | 0.794328688 | 10.928 |
| random | 1000 | Balanced | A* (h=0, weak) | 464 | 1204 | 1205 | 504 | 0.794328688 | 11.087 |
| random | 1000 | Speed | Dijkstra | 498 | 1239 | 1240 | 543 | 0.764485166 | 28.408 |
| random | 1000 | Speed | A* (ratio heuristic) | 172 | 713 | 714 | 181 | 0.764485166 | 5.924 |
| random | 1000 | Speed | A* (h=0, weak) | 498 | 1239 | 1240 | 543 | 0.764485166 | 11.888 |
| random | 1000 | Economy | Dijkstra | 364 | 1107 | 1108 | 390 | 0.672533716 | 10.368 |
| random | 1000 | Economy | A* (ratio heuristic) | 133 | 585 | 586 | 139 | 0.672533716 | 4.501 |
| random | 1000 | Economy | A* (h=0, weak) | 364 | 1107 | 1108 | 390 | 0.672533716 | 11.075 |
| random | 1000 | Safety | Dijkstra | 420 | 1213 | 1214 | 450 | 0.583366911 | 22.149 |
| random | 1000 | Safety | A* (ratio heuristic) | 261 | 965 | 966 | 272 | 0.583366911 | 7.777 |
| random | 1000 | Safety | A* (h=0, weak) | 420 | 1213 | 1214 | 450 | 0.583366911 | 11.326 |
| random | 5000 | Balanced | Dijkstra | 4845 | 6746 | 6747 | 6307 | 1.219292306 | 131.675 |
| random | 5000 | Balanced | A* (ratio heuristic) | 3922 | 6864 | 6865 | 4602 | 1.219292306 | 103.102 |
| random | 5000 | Balanced | A* (h=0, weak) | 4845 | 6746 | 6747 | 6307 | 1.219292306 | 169.491 |
| random | 5000 | Speed | Dijkstra | 4755 | 6823 | 6824 | 6105 | 1.042656496 | 171.117 |
| random | 5000 | Speed | A* (ratio heuristic) | 3432 | 6835 | 6836 | 3950 | 1.042656496 | 92.286 |
| random | 5000 | Speed | A* (h=0, weak) | 4755 | 6823 | 6824 | 6105 | 1.042656496 | 117.405 |
| random | 5000 | Economy | Dijkstra | 4808 | 6914 | 6915 | 6273 | 1.094925224 | 169.243 |
| random | 5000 | Economy | A* (ratio heuristic) | 3960 | 7010 | 7011 | 4684 | 1.094925224 | 114.395 |
| random | 5000 | Economy | A* (h=0, weak) | 4808 | 6914 | 6915 | 6273 | 1.094925224 | 125.963 |
| random | 5000 | Safety | Dijkstra | 4889 | 7443 | 7444 | 6970 | 1.09291749 | 140.589 |
| random | 5000 | Safety | A* (ratio heuristic) | 4681 | 7475 | 7476 | 6365 | 1.09291749 | 159.886 |
| random | 5000 | Safety | A* (h=0, weak) | 4889 | 7443 | 7444 | 6970 | 1.09291749 | 126.201 |
| random | 20000 | Balanced | Dijkstra | 14605 | 26486 | 26487 | 16714 | 1.137797708 | 778.078 |
| random | 20000 | Balanced | A* (ratio heuristic) | 6858 | 21951 | 21952 | 7234 | 1.137797708 | 299.771 |
| random | 20000 | Balanced | A* (h=0, weak) | 14605 | 26486 | 26487 | 16714 | 1.137797708 | 457.877 |
| random | 20000 | Speed | Dijkstra | 17114 | 26951 | 26952 | 20550 | 1.08835316 | 773.033 |
| random | 20000 | Speed | A* (ratio heuristic) | 9083 | 24741 | 24742 | 9780 | 1.08835316 | 482.810 |
| random | 20000 | Speed | A* (h=0, weak) | 17114 | 26951 | 26952 | 20550 | 1.08835316 | 622.030 |
| random | 20000 | Economy | Dijkstra | 13657 | 26852 | 26853 | 15425 | 0.990297826 | 487.069 |
| random | 20000 | Economy | A* (ratio heuristic) | 6740 | 21948 | 21949 | 7125 | 0.990297826 | 264.675 |
| random | 20000 | Economy | A* (h=0, weak) | 13657 | 26852 | 26853 | 15425 | 0.990297826 | 444.959 |
| random | 20000 | Safety | Dijkstra | 16148 | 29603 | 29604 | 19651 | 0.980025117 | 696.980 |
| random | 20000 | Safety | A* (ratio heuristic) | 12940 | 28725 | 28726 | 14775 | 0.980025117 | 461.332 |
| random | 20000 | Safety | A* (h=0, weak) | 16148 | 29603 | 29604 | 19651 | 0.980025117 | 552.383 |
| circuit_1 | 28 | Balanced | Dijkstra | 23 | 26 | 27 | 23 | 2.522719033 | 0.531 |
| circuit_1 | 28 | Balanced | A* (ratio heuristic) | 18 | 20 | 21 | 19 | 2.522719033 | 0.470 |
| circuit_1 | 28 | Balanced | A* (h=0, weak) | 23 | 26 | 27 | 23 | 2.522719033 | 0.461 |
| circuit_1 | 28 | Speed | Dijkstra | 23 | 27 | 28 | 24 | 2.598124023 | 0.322 |
| circuit_1 | 28 | Speed | A* (ratio heuristic) | 16 | 20 | 21 | 16 | 2.598124023 | 0.237 |
| circuit_1 | 28 | Speed | A* (h=0, weak) | 23 | 27 | 28 | 24 | 2.598124023 | 0.569 |
| circuit_1 | 28 | Economy | Dijkstra | 23 | 28 | 29 | 24 | 2.27931992 | 0.457 |
| circuit_1 | 28 | Economy | A* (ratio heuristic) | 18 | 22 | 23 | 19 | 2.27931992 | 0.388 |
| circuit_1 | 28 | Economy | A* (h=0, weak) | 23 | 28 | 29 | 24 | 2.27931992 | 0.358 |
| circuit_1 | 28 | Safety | Dijkstra | 26 | 32 | 33 | 30 | 1.923995261 | 0.400 |
| circuit_1 | 28 | Safety | A* (ratio heuristic) | 24 | 31 | 32 | 28 | 1.923995261 | 0.327 |
| circuit_1 | 28 | Safety | A* (h=0, weak) | 26 | 32 | 33 | 30 | 1.923995261 | 0.368 |
| circuit_2 | 28 | Balanced | Dijkstra | 23 | 25 | 26 | 24 | 2.107377591 | 0.354 |
| circuit_2 | 28 | Balanced | A* (ratio heuristic) | 16 | 22 | 23 | 16 | 2.107377591 | 0.393 |
| circuit_2 | 28 | Balanced | A* (h=0, weak) | 23 | 25 | 26 | 24 | 2.107377591 | 0.276 |
| circuit_2 | 28 | Speed | Dijkstra | 23 | 25 | 26 | 24 | 2.192798963 | 0.331 |
| circuit_2 | 28 | Speed | A* (ratio heuristic) | 17 | 22 | 23 | 17 | 2.192798963 | 0.287 |
| circuit_2 | 28 | Speed | A* (h=0, weak) | 23 | 25 | 26 | 24 | 2.192798963 | 0.287 |
| circuit_2 | 28 | Economy | Dijkstra | 23 | 25 | 26 | 24 | 1.970721254 | 0.334 |
| circuit_2 | 28 | Economy | A* (ratio heuristic) | 16 | 22 | 23 | 16 | 1.970721254 | 0.266 |
| circuit_2 | 28 | Economy | A* (h=0, weak) | 23 | 25 | 26 | 24 | 1.970721254 | 0.281 |
| circuit_2 | 28 | Safety | Dijkstra | 23 | 26 | 27 | 25 | 1.534073957 | 0.513 |
| circuit_2 | 28 | Safety | A* (ratio heuristic) | 22 | 23 | 24 | 22 | 1.534073957 | 0.402 |
| circuit_2 | 28 | Safety | A* (h=0, weak) | 23 | 26 | 27 | 25 | 1.534073957 | 0.362 |
| circuit_3 | 45 | Balanced | Dijkstra | 33 | 38 | 39 | 35 | 1.653590774 | 0.441 |
| circuit_3 | 45 | Balanced | A* (ratio heuristic) | 14 | 26 | 27 | 15 | 1.653590774 | 0.345 |
| circuit_3 | 45 | Balanced | A* (h=0, weak) | 33 | 38 | 39 | 35 | 1.653590774 | 0.565 |
| circuit_3 | 45 | Speed | Dijkstra | 34 | 40 | 41 | 36 | 1.783734753 | 0.658 |
| circuit_3 | 45 | Speed | A* (ratio heuristic) | 14 | 26 | 27 | 15 | 1.783734753 | 0.321 |
| circuit_3 | 45 | Speed | A* (h=0, weak) | 34 | 40 | 41 | 36 | 1.783734753 | 0.490 |
| circuit_3 | 45 | Economy | Dijkstra | 32 | 37 | 38 | 34 | 1.782928025 | 0.608 |
| circuit_3 | 45 | Economy | A* (ratio heuristic) | 16 | 25 | 26 | 17 | 1.782928025 | 0.290 |
| circuit_3 | 45 | Economy | A* (h=0, weak) | 32 | 37 | 38 | 34 | 1.782928025 | 0.433 |
| circuit_3 | 45 | Safety | Dijkstra | 22 | 32 | 33 | 24 | 0.920439461 | 0.346 |
| circuit_3 | 45 | Safety | A* (ratio heuristic) | 15 | 27 | 28 | 15 | 0.920439461 | 0.295 |
| circuit_3 | 45 | Safety | A* (h=0, weak) | 22 | 32 | 33 | 24 | 0.920439461 | 0.319 |

## Experiment 2 - fewer/equal/more

| case | fewer | equal | more | note |
|---|---|---|---|---|
| 400 random graphs | 384 | 16 | 0 | A* expansions vs Dijkstra |
| uniform grid (ties) | 0 | 1 | 0 | Dijkstra 900 vs A* 900 expanded |

## Experiment 3 - DP vs greedy

| m | B | dp_benefit | greedy_benefit | dp_states | dp_mean_ms | greedy_mean_ms |
|---|---|---|---|---|---|---|
| 5 | 20 | 87 | 87 | 105 | 0.037 | 0.030 |
| 5 | 50 | 183 | 183 | 255 | 0.058 | 0.038 |
| 5 | 100 | 114 | 114 | 505 | 0.102 | 0.045 |
| 5 | 500 | 124 | 124 | 2505 | 0.309 | 0.043 |
| 5 | 1000 | 169 | 169 | 5005 | 0.606 | 0.042 |
| 5 | 5000 | 147 | 147 | 25005 | 2.870 | 0.037 |
| 10 | 20 | 236 | 228 | 210 | 0.051 | 0.041 |
| 10 | 50 | 291 | 291 | 510 | 0.087 | 0.048 |
| 10 | 100 | 265 | 265 | 1010 | 0.144 | 0.042 |
| 10 | 500 | 335 | 335 | 5010 | 0.623 | 0.060 |
| 10 | 1000 | 229 | 229 | 10010 | 1.258 | 0.048 |
| 10 | 5000 | 342 | 342 | 50010 | 6.096 | 0.052 |
| 20 | 20 | 458 | 446 | 420 | 0.088 | 0.063 |
| 20 | 50 | 409 | 409 | 1020 | 0.165 | 0.071 |
| 20 | 100 | 388 | 387 | 2020 | 0.253 | 0.063 |
| 20 | 500 | 589 | 588 | 10020 | 1.322 | 0.076 |
| 20 | 1000 | 438 | 434 | 20020 | 2.353 | 0.059 |
| 20 | 5000 | 389 | 383 | 100020 | 10.324 | 0.062 |
| 50 | 20 | 425 | 420 | 1050 | 0.165 | 0.134 |
| 50 | 50 | 629 | 629 | 2550 | 0.336 | 0.137 |
| 50 | 100 | 617 | 614 | 5050 | 0.594 | 0.137 |
| 50 | 500 | 779 | 767 | 25050 | 2.817 | 0.196 |
| 50 | 1000 | 681 | 672 | 50050 | 5.473 | 0.133 |
| 50 | 5000 | 441 | 439 | 250050 | 23.459 | 0.139 |
| 100 | 20 | 880 | 880 | 2100 | 0.302 | 0.391 |
| 100 | 50 | 1058 | 1046 | 5100 | 0.628 | 0.409 |
| 100 | 100 | 999 | 999 | 10100 | 1.248 | 0.461 |
| 100 | 500 | 1070 | 1070 | 50100 | 5.227 | 0.423 |
| 100 | 1000 | 1104 | 1102 | 100100 | 10.289 | 0.406 |
| 100 | 5000 | 1041 | 1027 | 500100 | 46.900 | 0.419 |
| 200 | 20 | 965 | 965 | 4200 | 0.637 | 1.386 |
| 200 | 50 | 994 | 994 | 10200 | 1.241 | 1.612 |
| 200 | 100 | 1370 | 1369 | 20200 | 2.286 | 1.489 |
| 200 | 500 | 1089 | 1084 | 100200 | 9.743 | 1.494 |
| 200 | 1000 | 1537 | 1527 | 200200 | 22.931 | 3.282 |
| 200 | 5000 | 1185 | 1175 | 1000200 | 95.200 | 3.501 |

## Experiment 3 - greedy strictly worse

| m | B | trials | greedy_strictly_worse | freq | mean_gap_when_worse |
|---|---|---|---|---|---|
| 5 | 100 | 1000 | 0 | 0.000 | 0.000 |
| 10 | 100 | 1000 | 235 | 0.235 | 0.027 |
| 20 | 100 | 1000 | 520 | 0.520 | 0.019 |
| 50 | 100 | 1000 | 597 | 0.597 | 0.011 |
| 100 | 100 | 1000 | 621 | 0.621 | 0.007 |
| 200 | 100 | 1000 | 560 | 0.560 | 0.004 |

## Experiment 3 - refuel DP

| scale | capacity_units | stops_m | feasible | states | mean_ms |
|---|---|---|---|---|---|
| 1 | 100 | 5 | True | 3919 | 0.622 |
| 1 | 100 | 10 | True | 18643 | 2.086 |
| 1 | 100 | 20 | True | 49424 | 5.290 |
| 1 | 100 | 40 | True | 112348 | 12.696 |
| 10 | 1000 | 5 | True | 287558 | 30.915 |
| 10 | 1000 | 10 | True | 1889208 | 195.829 |
| 10 | 1000 | 20 | True | 4536683 | 497.764 |
| 10 | 1000 | 40 | True | 10869611 | 1129.157 |

## Experiment 4 - heap scaling

| events | insert_total_ms | insert_avg_us | drain_total_ms | heap_push | heap_pop | order_matches_sorted_oracle |
|---|---|---|---|---|---|---|
| 100 | 0.090 | 0.898 | 0.224 | 100 | 100 | True |
| 1000 | 0.727 | 0.727 | 2.708 | 1000 | 1000 | True |
| 10000 | 6.745 | 0.675 | 32.103 | 10000 | 10000 | True |
| 100000 | 62.015 | 0.620 | 550.919 | 100000 | 100000 | True |
| 500000 | 311.870 | 0.624 | 3800.459 | 500000 | 500000 | True |

## Experiment 4 - lazy cancellation

| events | cancel_ratio | stored_after_cancel | live | dead_entries_held_in_memory | drain_ms |
|---|---|---|---|---|---|
| 100000 | 0.0 | 100000 | 100000 | 0 | 754.599 |
| 100000 | 0.1 | 100000 | 90000 | 10000 | 779.735 |
| 100000 | 0.5 | 100000 | 50000 | 50000 | 739.716 |
| 100000 | 0.9 | 100000 | 10000 | 90000 | 700.693 |

## Experiment 5 - sorting

| n | input | algo | comparisons | swaps | mean_ms | median_ms |
|---|---|---|---|---|---|---|
| 100 | random | Merge | 537 | 0 | 0.527 | 0.500 |
| 100 | random | Quick (3-way, ninther) | 806 | 551 | 0.460 | 0.431 |
| 100 | random | Heap | 1012 | 573 | 0.999 | 1.003 |
| 100 | sorted | Merge | 316 | 0 | 0.330 | 0.332 |
| 100 | sorted | Quick (3-way, ninther) | 835 | 572 | 0.442 | 0.425 |
| 100 | sorted | Heap | 1081 | 640 | 0.692 | 0.569 |
| 100 | reverse-sorted | Merge | 356 | 0 | 0.357 | 0.395 |
| 100 | reverse-sorted | Quick (3-way, ninther) | 810 | 555 | 0.408 | 0.383 |
| 100 | reverse-sorted | Heap | 944 | 516 | 0.473 | 0.478 |
| 100 | duplicate-heavy (10 values) | Merge | 534 | 0 | 0.349 | 0.352 |
| 100 | duplicate-heavy (10 values) | Quick (3-way, ninther) | 759 | 508 | 0.497 | 0.476 |
| 100 | duplicate-heavy (10 values) | Heap | 1030 | 589 | 0.913 | 0.874 |
| 100 | all-equal | Merge | 316 | 0 | 0.530 | 0.543 |
| 100 | all-equal | Quick (3-way, ninther) | 835 | 572 | 1.209 | 1.198 |
| 100 | all-equal | Heap | 1081 | 640 | 0.897 | 0.799 |
| 1000 | random | Merge | 8698 | 0 | 4.350 | 4.301 |
| 1000 | random | Quick (3-way, ninther) | 11568 | 8937 | 6.868 | 5.562 |
| 1000 | random | Heap | 16894 | 9105 | 11.327 | 10.000 |
| 1000 | sorted | Merge | 4932 | 0 | 4.027 | 3.403 |
| 1000 | sorted | Quick (3-way, ninther) | 11745 | 9094 | 5.864 | 5.883 |
| 1000 | sorted | Heap | 17583 | 9708 | 8.071 | 7.763 |
| 1000 | reverse-sorted | Merge | 5044 | 0 | 6.017 | 5.352 |
| 1000 | reverse-sorted | Quick (3-way, ninther) | 11858 | 9199 | 5.461 | 5.460 |
| 1000 | reverse-sorted | Heap | 15965 | 8316 | 8.244 | 7.517 |
| 1000 | duplicate-heavy (10 values) | Merge | 8481 | 0 | 5.871 | 4.636 |
| 1000 | duplicate-heavy (10 values) | Quick (3-way, ninther) | 11338 | 8711 | 10.135 | 7.149 |
| 1000 | duplicate-heavy (10 values) | Heap | 16842 | 9102 | 8.696 | 8.617 |
| 1000 | all-equal | Merge | 4932 | 0 | 3.971 | 3.960 |
| 1000 | all-equal | Quick (3-way, ninther) | 11745 | 9094 | 7.197 | 7.190 |
| 1000 | all-equal | Heap | 17583 | 9708 | 10.935 | 10.956 |
| 10000 | random | Merge | 120493 | 0 | 50.896 | 48.047 |
| 10000 | random | Quick (3-way, ninther) | 151197 | 124789 | 72.428 | 60.903 |
| 10000 | random | Heap | 235470 | 124288 | 94.130 | 93.590 |
| 10000 | sorted | Merge | 64608 | 0 | 34.669 | 33.500 |
| 10000 | sorted | Quick (3-way, ninther) | 145953 | 119120 | 58.597 | 58.090 |
| 10000 | sorted | Heap | 244460 | 131956 | 111.723 | 97.909 |
| 10000 | reverse-sorted | Merge | 69008 | 0 | 39.010 | 35.932 |
| 10000 | reverse-sorted | Quick (3-way, ninther) | 146868 | 119997 | 65.397 | 62.689 |
| 10000 | reverse-sorted | Heap | 226682 | 116696 | 108.869 | 95.874 |
| 10000 | duplicate-heavy (10 values) | Merge | 116322 | 0 | 51.306 | 50.855 |
| 10000 | duplicate-heavy (10 values) | Quick (3-way, ninther) | 151299 | 125001 | 90.262 | 87.445 |
| 10000 | duplicate-heavy (10 values) | Heap | 235754 | 124650 | 111.500 | 109.898 |
| 10000 | all-equal | Merge | 64608 | 0 | 46.780 | 39.395 |
| 10000 | all-equal | Quick (3-way, ninther) | 145953 | 119120 | 79.077 | 71.745 |
| 10000 | all-equal | Heap | 244460 | 131956 | 147.659 | 134.360 |
| 100000 | random | Merge | 1536467 | 0 | 826.731 | 776.788 |
| 100000 | random | Quick (3-way, ninther) | 1856141 | 1592972 | 937.856 | 925.169 |
| 100000 | random | Heap | 3019863 | 1575188 | 1542.948 | 1507.728 |
| 100000 | sorted | Merge | 815024 | 0 | 581.132 | 575.609 |
| 100000 | sorted | Quick (3-way, ninther) | 1773089 | 1503792 | 961.885 | 955.335 |
| 100000 | sorted | Heap | 3112517 | 1650854 | 1250.249 | 1246.936 |
| 100000 | reverse-sorted | Merge | 853904 | 0 | 479.173 | 476.191 |
| 100000 | reverse-sorted | Quick (3-way, ninther) | 1777155 | 1506520 | 946.617 | 936.443 |
| 100000 | reverse-sorted | Heap | 2926640 | 1497434 | 1240.472 | 1233.405 |
| 100000 | duplicate-heavy (10 values) | Merge | 1480635 | 0 | 627.430 | 620.214 |
| 100000 | duplicate-heavy (10 values) | Quick (3-way, ninther) | 1844602 | 1580854 | 959.573 | 958.249 |
| 100000 | duplicate-heavy (10 values) | Heap | 3023771 | 1579558 | 1540.564 | 1517.970 |
| 100000 | all-equal | Merge | 815024 | 0 | 500.763 | 480.275 |
| 100000 | all-equal | Quick (3-way, ninther) | 1773089 | 1503792 | 847.814 | 847.610 |
| 100000 | all-equal | Heap | 3112517 | 1650854 | 1705.573 | 1732.793 |

## Experiment 5 - top-k

| n | k | topk_heap_ms | topk_heap_cmp | heapify_extract_ms | full_merge_sort_ms | full_merge_cmp |
|---|---|---|---|---|---|---|
| 1000 | 1 | 0.717 | 999 | 1.290 | 4.431 | 8730 |
| 1000 | 5 | 0.701 | 1122 | 1.330 | 4.431 | 8730 |
| 1000 | 10 | 0.804 | 1295 | 1.396 | 4.431 | 8730 |
| 1000 | 100 | 2.929 | 5131 | 2.433 | 4.431 | 8730 |
| 1000 | 500 | 7.290 | 13882 | 5.692 | 4.431 | 8730 |
| 1000 | 999 | 8.810 | 17188 | 8.334 | 4.431 | 8730 |
| 10000 | 1 | 4.722 | 9999 | 11.849 | 45.752 | 120454 |
| 10000 | 5 | 4.929 | 10141 | 12.185 | 45.752 | 120454 |
| 10000 | 10 | 5.224 | 10445 | 12.613 | 45.752 | 120454 |
| 10000 | 100 | 9.617 | 16628 | 13.145 | 45.752 | 120454 |
| 10000 | 1000 | 34.979 | 68780 | 24.243 | 45.752 | 120454 |
| 10000 | 5000 | 102.337 | 196141 | 71.275 | 45.752 | 120454 |
| 10000 | 9999 | 128.375 | 239354 | 123.346 | 45.752 | 120454 |
| 100000 | 1 | 36.059 | 99999 | 116.965 | 637.114 | 1536240 |
| 100000 | 5 | 35.900 | 100217 | 113.734 | 637.114 | 1536240 |
| 100000 | 10 | 37.378 | 100650 | 120.754 | 637.114 | 1536240 |
| 100000 | 1000 | 86.479 | 204051 | 132.550 | 637.114 | 1536240 |
| 100000 | 10000 | 429.568 | 912347 | 294.575 | 637.114 | 1536240 |
| 100000 | 50000 | 1359.449 | 2506110 | 953.867 | 637.114 | 1536240 |
| 100000 | 99999 | 1785.430 | 3059920 | 1682.108 | 637.114 | 1536240 |

## Supplement - measured space (tracemalloc peak)

| algo | size_label | size | peak_kib | own_working_kib | theory |
|---|---|---|---|---|---|
| BFS | V | 1000 | 145.6 | 145.6 | O(V) |
| DFS | V | 1000 | 425.7 | 425.7 | O(V) |
| Dijkstra | V | 1000 | 160.2 | 160.2 | O(V) |
| A* | V | 1000 | 176.0 | 176.0 | O(V) |
| BFS | V | 2000 | 288.5 | 288.5 | O(V) |
| DFS | V | 2000 | 887.7 | 887.7 | O(V) |
| Dijkstra | V | 2000 | 455.9 | 455.9 | O(V) |
| A* | V | 2000 | 332.8 | 332.8 | O(V) |
| BFS | V | 4000 | 570.1 | 570.1 | O(V) |
| DFS | V | 4000 | 1636.3 | 1636.3 | O(V) |
| Dijkstra | V | 4000 | 465.6 | 465.6 | O(V) |
| A* | V | 4000 | 369.6 | 369.6 | O(V) |
| BFS | V | 8000 | 1130.0 | 1130.0 | O(V) |
| DFS | V | 8000 | 3857.6 | 3857.6 | O(V) |
| Dijkstra | V | 8000 | 1612.8 | 1612.8 | O(V) |
| A* | V | 8000 | 1111.6 | 1111.6 | O(V) |
| BFS | V | 16000 | 2250.0 | 2250.0 | O(V) |
| DFS | V | 16000 | 6840.1 | 6840.1 | O(V) |
| Dijkstra | V | 16000 | 450.0 | 450.0 | O(V) |
| A* | V | 16000 | 143.7 | 143.7 | O(V) |
| BFS | V | 32000 | 4874.0 | 4874.0 | O(V) |
| DFS | V | 32000 | 16093.8 | 16093.8 | O(V) |
| Dijkstra | V | 32000 | 9179.4 | 9179.4 | O(V) |
| A* | V | 32000 | 9667.5 | 9667.5 | O(V) |
| Knapsack DP table (m=100) | B | 250 | 455.7 | 454.9 | O(mB) |
| Knapsack DP value-only (m=100) | B | 250 | 9.7 | 8.8 | O(B) |
| Knapsack DP table (m=100) | B | 500 | 1140.4 | 1139.6 | O(mB) |
| Knapsack DP value-only (m=100) | B | 500 | 19.5 | 18.6 | O(B) |
| Knapsack DP table (m=100) | B | 1000 | 2813.8 | 2812.9 | O(mB) |
| Knapsack DP value-only (m=100) | B | 1000 | 39.0 | 38.1 | O(B) |
| Knapsack DP table (m=100) | B | 2000 | 6412.3 | 6411.4 | O(mB) |
| Knapsack DP value-only (m=100) | B | 2000 | 78.0 | 77.2 | O(B) |
| Knapsack DP table (m=100) | B | 4000 | 13615.4 | 13614.6 | O(mB) |
| Knapsack DP value-only (m=100) | B | 4000 | 156.2 | 155.3 | O(B) |
| Merge sort | n | 5000 | 157.2 | 118.0 | O(n) aux |
| Quick sort | n | 5000 | 40.6 | 1.5 | O(log n) aux |
| Heap sort | n | 5000 | 39.8 | 0.7 | O(1) aux |
| Binary heap (n pushes) | n | 5000 | 501.7 | 501.7 | O(n) |
| Merge sort | n | 10000 | 313.3 | 235.1 | O(n) aux |
| Quick sort | n | 10000 | 79.9 | 1.7 | O(log n) aux |
| Heap sort | n | 10000 | 78.8 | 0.7 | O(1) aux |
| Binary heap (n pushes) | n | 10000 | 1129.9 | 1129.9 | O(n) |
| Merge sort | n | 20000 | 625.8 | 469.5 | O(n) aux |
| Quick sort | n | 20000 | 158.1 | 1.8 | O(log n) aux |
| Heap sort | n | 20000 | 157.0 | 0.7 | O(1) aux |
| Binary heap (n pushes) | n | 20000 | 2387.5 | 2387.5 | O(n) |
| Merge sort | n | 40000 | 1250.8 | 938.3 | O(n) aux |
| Quick sort | n | 40000 | 314.4 | 1.8 | O(log n) aux |
| Heap sort | n | 40000 | 313.2 | 0.7 | O(1) aux |
| Binary heap (n pushes) | n | 40000 | 4905.1 | 4905.1 | O(n) |
| Merge sort | n | 80000 | 2500.8 | 1875.8 | O(n) aux |
| Quick sort | n | 80000 | 627.1 | 2.0 | O(log n) aux |
| Heap sort | n | 80000 | 625.7 | 0.7 | O(1) aux |
| Binary heap (n pushes) | n | 80000 | 9945.1 | 9945.1 | O(n) |

## Supplement - model fits (spread of log(y/f(x)); smaller = better fit)

| series | quantity | points | loglog_slope | spread_const | spread_logn | spread_n | spread_nlogn | spread_n2 | best_model |
|---|---|---|---|---|---|---|---|---|---|
| BFS, sparse E~2V | time vs V+E | 6 | 1.161 | 2.385 | 2.147 | 0.378 | 0.229 | 1.728 | n log n |
| BFS, sparse E~2V | examined edges vs V+E | 6 | 1.001 | 2.049 | 1.808 | 0.002 | 0.241 | 2.046 | n |
| DFS, sparse E~2V | time vs V+E | 6 | 1.122 | 2.303 | 2.065 | 0.294 | 0.182 | 1.804 | n log n |
| DFS, sparse E~2V | examined edges vs V+E | 6 | 1.001 | 2.049 | 1.808 | 0.002 | 0.241 | 2.046 | n |
| Dijkstra | time vs V+E (Balanced) | 6 | 1.015 | 2.137 | 1.875 | 0.285 | 0.357 | 2.074 | n |
| A* (ratio heuristic) | time vs V+E (Balanced) | 6 | 0.985 | 2.065 | 1.805 | 0.197 | 0.361 | 2.126 | n |
| Heap | time vs n (random) | 4 | 1.05 | 2.707 | 2.371 | 0.189 | 0.275 | 2.449 | n |
| Heap | comparisons vs n (random) | 4 | 1.157 | 2.979 | 2.639 | 0.409 | 0.068 | 2.172 | n log n |
| Merge | time vs n (random) | 4 | 1.062 | 2.739 | 2.404 | 0.225 | 0.271 | 2.419 | n |
| Merge | comparisons vs n (random) | 4 | 1.151 | 2.964 | 2.624 | 0.394 | 0.052 | 2.186 | n log n |
| Quick (3-way, ninther) | time vs n (random) | 4 | 1.103 | 2.841 | 2.503 | 0.275 | 0.123 | 2.309 | n log n |
| Quick (3-way, ninther) | comparisons vs n (random) | 4 | 1.12 | 2.884 | 2.545 | 0.312 | 0.031 | 2.265 | n log n |
| A* | peak memory vs V | 6 | 0.767 | 1.427 | 1.345 | 1.135 | 1.179 | 1.828 | n |
| BFS | peak memory vs V | 6 | 1.006 | 1.191 | 1.053 | 0.027 | 0.136 | 1.177 | n |
| Binary heap (n pushes) | peak memory vs n | 5 | 1.074 | 1.053 | 0.953 | 0.078 | 0.037 | 0.909 | n log n |
| DFS | peak memory vs V | 6 | 1.037 | 1.228 | 1.09 | 0.073 | 0.114 | 1.142 | n |
| Dijkstra | peak memory vs V | 6 | 0.884 | 1.289 | 1.181 | 0.765 | 0.803 | 1.521 | n |
| Heap sort | peak memory vs n | 5 | -0.0 | 0.0 | 0.1 | 0.98 | 1.08 | 1.961 | 1 |
| Knapsack DP table (m=100) | peak memory vs B | 5 | 1.23 | 1.207 | 1.063 | 0.231 | 0.092 | 0.757 | n log n |
| Knapsack DP value-only (m=100) | peak memory vs B | 5 | 1.034 | 1.013 | 0.87 | 0.036 | 0.111 | 0.947 | n |
| Merge sort | peak memory vs n | 5 | 0.998 | 0.978 | 0.879 | 0.002 | 0.102 | 0.982 | n |
| Quick sort | peak memory vs n | 5 | 0.091 | 0.094 | 0.029 | 0.891 | 0.991 | 1.871 | log n |
