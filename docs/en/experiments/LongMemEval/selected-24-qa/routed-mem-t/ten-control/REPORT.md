# Ten-control residual memory routing

All 24 official questions were encoded individually. Ten control questions were fixed before scoring. Their distinctive terms were absent from the 24 questions and source histories. Coefficients were jointly fitted using the Gram matrix. Each benchmark question was matched to its own case’s archived session tensors. A top-k hit requires at least one annotated source. Six questions require abstention.

## Evidence retrieval

| Method | Top 1 of 18 | Top 3 of 18 | Top 1 of 17 shared cases | Top 3 of 17 shared cases |
|---|---:|---:|---:|---:|
| Raw dot | 7 | 12 | 6 | 11 |
| Screwdriver residual dot | — | — | 11 | 12 |
| Ten-control residual dot | 10 | 14 | 9 | 13 |
| Raw cosine | 0 | 0 | 0 | 0 |
| Screwdriver residual cosine | — | — | 1 | 1 |
| Ten-control residual cosine | 2 | 6 | 2 | 5 |

## Control questions

| Direction | Question | Gift-case coefficient |
|---|---|---:|
| [u01](u01.safetensors) | What distinguishes a quasicrystal from an ordinary periodic crystal? | 0.023102 |
| [u02](u02.safetensors) | How does a laccolith change the shape of the rock layers above it? | -0.006426 |
| [u03](u03.safetensors) | Which two punctuation marks are combined in an interrobang? | 0.114752 |
| [u04](u04.safetensors) | How is an epicycloid traced by a point on a rolling circle? | 0.044367 |
| [u05](u05.safetensors) | Why do timekeepers occasionally add a leap second? | 0.114527 |
| [u06](u06.safetensors) | What keeps a spacecraft near a Lagrange point? | 0.140068 |
| [u07](u07.safetensors) | What causes triboluminescence when certain materials fracture? | 0.091324 |
| [u08](u08.safetensors) | Which tooth typically grows into the tusk of a narwhal? | 0.094303 |
| [u09](u09.safetensors) | How can scholars recover the earlier writing on a palimpsest? | 0.169732 |
| [u10](u10.safetensors) | How many cubic cells bound a tesseract? | 0.258491 |

## Per-case routing

The number in parentheses is the first annotated source rank. Session numbers are local to each case.

| Case and residual tensor | Benchmark question | Residual dot winner (rank) | Residual cosine winner (rank) |
|---|---|---:|---:|
| [42ec0761](42ec0761/residual.safetensors) | Do I have a spare screwdriver for opening up my laptop? | session-047 (1) | session-004 (2) |
| [f685340e](f685340e/residual.safetensors) | How often do I play tennis with my friends at the local park previously? How often do I play now? | session-039 (1) | session-026 (4) |
| [7401057b](7401057b/residual.safetensors) | How many free night's stays can I redeem at any Hilton property with my accumulated points? | session-011 (1) | session-011 (1) |
| [6a1eabeb](6a1eabeb/residual.safetensors) | What was my personal best time in the charity 5K run? | session-040 (1) | session-031 (3) |
| [5c40ec5b](5c40ec5b/residual.safetensors) | How many times have I met up with Alex from Germany? | session-044 (2) | session-044 (3) |
| [0977f2af](0977f2af/residual.safetensors) | What new kitchen gadget did I invest in before getting the Air Fryer? | session-003 (8) | session-018 (13) |
| [gpt4_5438fa52](gpt4_5438fa52/residual.safetensors) | Which event happened first, my attendance at a cultural festival or the start of my Spanish classes? | session-019 (5) | session-042 (38) |
| [gpt4_fa19884d](gpt4_fa19884d/residual.safetensors) | What is the artist that I started to listen to last Friday? | session-041 (5) | session-009 (13) |
| [0db4c65d](0db4c65d/residual.safetensors) | How many days had passed since I finished reading 'The Seven Husbands of Evelyn Hugo' when I attended the book reading event at the local library, where the author of 'The Silent Patient' is discussing her latest thriller novel? | session-040 (1) | session-042 (8) |
| [gpt4_6dc9b45b](gpt4_6dc9b45b/residual.safetensors) | How many months ago did I attend the Seattle International Film Festival? | session-025 (4) | session-040 (31) |
| [gpt4_fe651585](gpt4_fe651585/residual.safetensors) | Who became a parent first, Rachel or Alex? | session-045 (3) | session-022 (6) |
| [gpt4_1d80365e](gpt4_1d80365e/residual.safetensors) | How many days did I spend on my solo camping trip to Yosemite National Park? | session-014 (1) | session-015 (5) |
| [a3332713](a3332713/residual.safetensors) | What is the total amount I spent on gifts for my coworker and brother? | session-031 (1) | session-031 (1) |
| [27016adc](27016adc/residual.safetensors) | What percentage of the countryside property's price is the cost of the renovations I plan to do on my current house? | session-032 (1) | session-044 (11) |
| [e3038f8c](e3038f8c/residual.safetensors) | How many rare items do I have in total? | session-026 (2) | session-012 (7) |
| [720133ac](720133ac/residual.safetensors) | What is the total cost of Lola's vet visit and flea medication? | session-046 (1) | session-001 (3) |
| [157a136e](157a136e/residual.safetensors) | How many years older is my grandma than me? | session-001 (3) | session-025 (8) |
| [e831120c](e831120c/residual.safetensors) | How many weeks did it take me to watch all the Marvel Cinematic Universe movies and the main Star Wars films? | session-024 (1) | session-011 (6) |
| [bc8a6e93_abs](bc8a6e93_abs/residual.safetensors) | What did I bake for my uncle's birthday party? | session-029 (abstention) | session-029 (abstention) |
| [80ec1f4f_abs](80ec1f4f_abs/residual.safetensors) | How many different museums or galleries did I visit in December? | session-001 (abstention) | session-015 (abstention) |
| [2698e78f_abs](2698e78f_abs/residual.safetensors) | How often do I see Dr. Johnson? | session-031 (abstention) | session-036 (abstention) |
| [6aeb4375_abs](6aeb4375_abs/residual.safetensors) | How many Italian restaurants have I tried in my city? | session-006 (abstention) | session-029 (abstention) |
| [a96c20ee_abs](a96c20ee_abs/residual.safetensors) | At which university did I present a poster for my undergrad course research project? | session-019 (abstention) | session-033 (abstention) |
| [031748ae_abs](031748ae_abs/residual.safetensors) | How many engineers do I lead when I just started my new role as Software Engineer Manager? | session-040 (abstention) | session-024 (abstention) |

## All fitted coefficients

Columns follow the order of the control questions above.

| Case | a1 | a2 | a3 | a4 | a5 | a6 | a7 | a8 | a9 | a10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 42ec0761 | 0.010969 | 0.040776 | 0.099587 | 0.046400 | 0.157111 | 0.128743 | 0.025901 | 0.128991 | 0.184607 | 0.159182 |
| f685340e | 0.034296 | 0.060759 | 0.045108 | 0.128321 | 0.223754 | 0.061759 | 0.034228 | 0.088038 | 0.173376 | 0.136396 |
| 7401057b | -0.035921 | 0.053381 | 0.079950 | 0.076183 | 0.164798 | 0.108953 | 0.001525 | 0.089509 | 0.151503 | 0.332643 |
| 6a1eabeb | 0.048381 | -0.010282 | 0.089043 | 0.084837 | 0.185552 | 0.117250 | 0.061681 | 0.097328 | 0.181150 | 0.145748 |
| 5c40ec5b | -0.008907 | 0.006979 | 0.096847 | 0.044192 | 0.206418 | 0.069477 | 0.016106 | 0.051109 | 0.173983 | 0.316382 |
| 0977f2af | 0.057659 | 0.044137 | 0.158443 | 0.018208 | 0.106469 | 0.119359 | 0.059665 | 0.157064 | 0.167119 | 0.102154 |
| gpt4_5438fa52 | 0.058296 | 0.013790 | 0.208582 | 0.078764 | 0.128059 | 0.070378 | 0.048249 | 0.158577 | 0.157775 | 0.071977 |
| gpt4_fa19884d | 0.051713 | -0.007624 | 0.132887 | 0.028380 | 0.148644 | 0.130979 | 0.059434 | 0.096030 | 0.232466 | 0.131964 |
| 0db4c65d | -0.024358 | 0.122903 | 0.144013 | 0.212518 | 0.067052 | -0.025139 | 0.021015 | 0.188112 | 0.233713 | 0.143511 |
| gpt4_6dc9b45b | -0.012925 | 0.027177 | 0.095459 | 0.050269 | 0.207065 | 0.075030 | 0.008733 | 0.068115 | 0.162453 | 0.321992 |
| gpt4_fe651585 | 0.022719 | -0.009667 | 0.132339 | 0.010359 | 0.155143 | 0.127074 | 0.035910 | 0.171821 | 0.131794 | 0.164682 |
| gpt4_1d80365e | -0.009806 | 0.033623 | 0.039310 | 0.093873 | 0.172359 | 0.133065 | -0.007974 | 0.086668 | 0.153896 | 0.327280 |
| a3332713 | 0.023102 | -0.006426 | 0.114752 | 0.044367 | 0.114527 | 0.140068 | 0.091324 | 0.094303 | 0.169732 | 0.258491 |
| 27016adc | 0.039232 | 0.146552 | 0.083246 | 0.072565 | 0.043958 | 0.097112 | 0.024316 | 0.121483 | 0.164921 | 0.215286 |
| e3038f8c | 0.072921 | 0.005896 | 0.110711 | -0.013148 | 0.137868 | 0.032009 | 0.027130 | 0.033649 | 0.175469 | 0.385886 |
| 720133ac | 0.028241 | 0.045571 | 0.074619 | 0.058510 | 0.123110 | 0.150906 | 0.128676 | 0.076400 | 0.100279 | 0.253368 |
| 157a136e | 0.035766 | 0.039461 | 0.080345 | 0.000077 | 0.211564 | 0.049902 | -0.027213 | 0.053928 | 0.144330 | 0.368162 |
| e831120c | 0.021676 | 0.067210 | 0.046200 | 0.076010 | 0.164795 | 0.073105 | -0.021301 | 0.129363 | 0.160007 | 0.311861 |
| bc8a6e93_abs | 0.017290 | 0.046794 | 0.070128 | 0.036816 | 0.111664 | 0.141556 | 0.113526 | 0.105547 | 0.158030 | 0.174757 |
| 80ec1f4f_abs | 0.047197 | 0.010464 | 0.134494 | -0.013533 | 0.108117 | 0.043212 | 0.025086 | 0.031415 | 0.195332 | 0.401894 |
| 2698e78f_abs | 0.023942 | 0.003927 | 0.046770 | 0.033466 | 0.267689 | 0.109887 | 0.007960 | 0.047867 | 0.169041 | 0.239905 |
| 6aeb4375_abs | 0.023931 | 0.017764 | 0.098048 | 0.024498 | 0.104182 | 0.064124 | 0.019858 | 0.068153 | 0.186566 | 0.364063 |
| a96c20ee_abs | 0.028326 | 0.004785 | 0.117919 | 0.080385 | 0.065572 | 0.118398 | 0.012497 | 0.164265 | 0.232200 | 0.159276 |
| 031748ae_abs | -0.006359 | 0.055559 | 0.066126 | 0.051962 | 0.196271 | 0.103598 | -0.035570 | 0.079483 | 0.207584 | 0.292275 |

[Full precision coefficients, Gram matrix, and all session scores](results.json)
