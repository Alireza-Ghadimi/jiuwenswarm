# How MemT ranked the answer-bearing chats in LongMemEval Small

Across the 18 answerable questions, ten-control residual dot product placed an annotated source first for 10 questions and in the top three for 14. Raw dot product did so for 7 and 12. The benchmark subset contains 24 cases. Six ask for information missing from the history and are scored separately as abstentions in answer evaluation.

Each question was encoded as a MemT tensor. Each historical chat had its own saved tensor. For each question, the router scored only chats from the same case and sorted them from highest to lowest score. An annotated source is a chat the benchmark identifies as supporting the answer.

## 1. How often did a target chat appear near the top?

A top-1 hit means the first chat was an annotated source. A top-3 hit means at least one annotated source appeared in positions 1–3. For questions requiring several sources, even a top-1 hit may provide only part of the evidence needed to answer.

| Routing method | Top 1, all 18 | Top 3, all 18 | Top 1, shared 17 | Top 3, shared 17 |
|---|---:|---:|---:|---:|
| Raw dot | 7/18 | 12/18 | 6/17 | 11/17 |
| Screwdriver residual dot | — | — | 11/17 | 12/17 |
| Ten-control residual dot | 10/18 | 14/18 | 9/17 | 13/17 |
| Raw cosine | 0/18 | 0/18 | 0/17 | 0/17 |
| Screwdriver residual cosine | — | — | 1/17 | 1/17 |
| Ten-control residual cosine | 2/18 | 6/18 | 2/17 | 5/17 |

**Why two denominators?** The screwdriver question itself served as the control in the single-control experiment. Subtracting its projection onto itself leaves a zero tensor, so that method cannot rank its chats. The shared 17 exclude that case and allow all six methods to be compared on identical questions.

**How the scores work.** Raw dot product reflects both alignment and tensor magnitude. Cosine divides the dot product by both tensor norms. The screwdriver residual subtracts the projection of the question tensor onto the screwdriver question tensor. The ten-control residual subtracts its projection onto the span of ten fixed control-question tensors, with all ten coefficients fitted jointly. Both residual methods then score the resulting question tensor against the original chat tensors.

## 2. Where did each method rank the first target chat?

Read across a row to compare methods. A smaller rank is better. Session numbers are local to each case. When several chats are annotated, the cell shows the best rank among them. A dash indicates an undefined rank or an abstention.

| Case | Benchmark question | Target chats | Raw dot | Screwdriver residual dot | Ten-control residual dot | Raw cosine | Screwdriver residual cosine | Ten-control residual cosine |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 42ec0761 | Do I have a spare screwdriver for opening up my laptop? | 45, 47 | 1 | — | 1 | 28 | — | 2 |
| f685340e | How often do I play tennis with my friends at the local park previously? How often do I play now? | 2, 39 | 1 | 1 | 1 | 14 | 11 | 4 |
| 7401057b | How many free night's stays can I redeem at any Hilton property with my accumulated points? | 11, 29 | 3 | 1 | 1 | 27 | 9 | 1 |
| 6a1eabeb | What was my personal best time in the charity 5K run? | 20, 40 | 1 | 1 | 1 | 24 | 9 | 3 |
| 5c40ec5b | How many times have I met up with Alex from Germany? | 17, 51 | 4 | 1 | 2 | 27 | 12 | 3 |
| 0977f2af | What new kitchen gadget did I invest in before getting the Air Fryer? | 21, 40 | 5 | 5 | 8 | 25 | 20 | 13 |
| gpt4_5438fa52 | Which event happened first, my attendance at a cultural festival or the start of my Spanish classes? | 4, 25 | 1 | 2 | 5 | 43 | 40 | 38 |
| gpt4_fa19884d | What is the artist that I started to listen to last Friday? | 28, 34 | 2 | 6 | 5 | 36 | 27 | 13 |
| 0db4c65d | How many days had passed since I finished reading 'The Seven Husbands of Evelyn Hugo' when I attended the book reading event at the local library, where the author of 'The Silent Patient' is discussing her latest thriller novel? | 30, 40 | 1 | 1 | 1 | 29 | 11 | 8 |
| gpt4_6dc9b45b | How many months ago did I attend the Seattle International Film Festival? | 42 | 2 | 1 | 4 | 48 | 23 | 31 |
| gpt4_fe651585 | Who became a parent first, Rachel or Alex? | 41, 47 | 6 | 5 | 3 | 33 | 20 | 6 |
| gpt4_1d80365e | How many days did I spend on my solo camping trip to Yosemite National Park? | 14, 33 | 2 | 1 | 1 | 38 | 18 | 5 |
| a3332713 | What is the total amount I spent on gifts for my coworker and brother? | 31, 35 | 12 | 1 | 1 | 6 | 1 | 1 |
| 27016adc | What percentage of the countryside property's price is the cost of the renovations I plan to do on my current house? | 12, 32 | 1 | 1 | 1 | 32 | 15 | 11 |
| e3038f8c | How many rare items do I have in total? | 8, 10, 11, 16 | 7 | 11 | 2 | 26 | 25 | 7 |
| 720133ac | What is the total cost of Lola's vet visit and flea medication? | 23, 46 | 1 | 1 | 1 | 13 | 14 | 3 |
| 157a136e | How many years older is my grandma than me? | 38, 45 | 3 | 8 | 3 | 30 | 23 | 8 |
| e831120c | How many weeks did it take me to watch all the Marvel Cinematic Universe movies and the main Star Wars films? | 14, 24 | 5 | 1 | 1 | 27 | 19 | 6 |
| bc8a6e93_abs | What did I bake for my uncle's birthday party? | Abstention | — | — | — | — | — | — |
| 80ec1f4f_abs | How many different museums or galleries did I visit in December? | Abstention | — | — | — | — | — | — |
| 2698e78f_abs | How often do I see Dr. Johnson? | Abstention | — | — | — | — | — | — |
| 6aeb4375_abs | How many Italian restaurants have I tried in my city? | Abstention | — | — | — | — | — | — |
| a96c20ee_abs | At which university did I present a poster for my undergrad course research project? | Abstention | — | — | — | — | — | — |
| 031748ae_abs | How many engineers do I lead when I just started my new role as Software Engineer Manager? | Abstention | — | — | — | — | — | — |

**Example.** The screwdriver question has two annotated chats, 45 and 47. Raw dot ranked chat 47 first and chat 45 third. Ten-control residual dot ranked them first and second, respectively. Both methods therefore show rank 1 in the table, but only the ten-control method retrieved both sources in its top two.

**Connection to the answering experiments.** MemT-10CRD uses the top chat. MemT-10CRD-2 and MemT-10CRD-3 use the same ranking and average the top two or three tensors before answering. At least one annotated chat appeared in the top two for 12/18 questions. These tables measure evidence retrieval. Final answer accuracy requires grading the generated reply.

The figures were reconstructed from the archived [ten-control rankings](../selected-24-qa/routed-mem-t/ten-control/results.json) and [screwdriver-control rankings](../selected-24-qa/routed-mem-t/fixed-screwdriver/benchmark-routing.json) on the GB10.
