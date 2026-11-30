# LongMemEval Small · Dot-product routing on 24 questions

| Memory available to the reader | All 24 | 18 answerable | 6 requiring abstention |
|---|---:|---:|---:|
| MemT tensor only | 6/24 (25.0%) | 4/18 | 2/6 |
| Hindsight only | 19/24 (79.2%) | 13/18 | 6/6 |
| MemT tensor + Hindsight | 12/24 (50.0%) | 10/18 | 2/6 |
| No memory | 6/24 (25.0%) | 0/18 | 6/6 |
| Routed MemT (raw dot product) | 7/24 (29.2%) | 2/18 | 5/6 |

The first four rows reuse the original benchmark answers and grades. For the fifth, each bare question was digested into a fresh MemT state. All saved chat tensors belonging to that case were scored by the sum of their element-wise products with the question state across all 10 memory layers. The highest raw dot product won, with chat ID breaking exact ties. A fresh JiuwenSwarm conversation asked the same question with only that chat tensor loaded and writes disabled.

The router scored 1,123 candidate chats across the 24 cases. On 7 of the 18 answerable cases it selected a chat annotated as supporting the reference. That retrieval count is distinct from answer accuracy. A single selected chat can also contain only part of the evidence for a multi-session question.

All five rows use MemT-1.0-Nano and the original single-sentence instruction, temperature zero and a 500-token response limit. The question date was withheld throughout. Grading used the original LongMemEval rubric with the same local model as judge. These results describe the selected 24 questions.

## Per-question comparison

| Case | Question | Tensor only | Hindsight only | Both | No memory | Routed | Selected chat |
|---|---|:---:|:---:|:---:|:---:|:---:|---|
| 42ec0761 | Do I have a spare screwdriver for opening up my laptop? | ✗ | ✓ | ✓ | ✗ | ✓ | session-047 |
| f685340e | How often do I play tennis with my friends at the local park previously? How often do I play now? | ✗ | ✓ | ✗ | ✗ | ✗ | session-039 |
| 7401057b | How many free night's stays can I redeem at any Hilton property with my accumulated points? | ✗ | ✓ | ✓ | ✗ | ✗ | session-036 |
| 6a1eabeb | What was my personal best time in the charity 5K run? | ✓ | ✗ | ✗ | ✗ | ✓ | session-040 |
| 5c40ec5b | How many times have I met up with Alex from Germany? | ✓ | ✓ | ✓ | ✗ | ✗ | session-014 |
| 0977f2af | What new kitchen gadget did I invest in before getting the Air Fryer? | ✗ | ✗ | ✓ | ✗ | ✗ | session-015 |
| gpt4_5438fa52 | Which event happened first, my attendance at a cultural festival or the start of my Spanish classes? | ✗ | ✓ | ✗ | ✗ | ✗ | session-025 |
| gpt4_fa19884d | What is the artist that I started to listen to last Friday? | ✗ | ✗ | ✗ | ✗ | ✗ | session-010 |
| 0db4c65d | How many days had passed since I finished reading 'The Seven Husbands of Evelyn Hugo' when I attended the book reading event at the local library, where the author of 'The Silent Patient' is discussing her latest thriller novel? | ✗ | ✓ | ✗ | ✗ | ✗ | session-040 |
| gpt4_6dc9b45b | How many months ago did I attend the Seattle International Film Festival? | ✗ | ✗ | ✗ | ✗ | ✗ | session-021 |
| gpt4_fe651585 | Who became a parent first, Rachel or Alex? | ✗ | ✓ | ✓ | ✗ | ✗ | session-005 |
| gpt4_1d80365e | How many days did I spend on my solo camping trip to Yosemite National Park? | ✗ | ✗ | ✗ | ✗ | ✗ | session-011 |
| a3332713 | What is the total amount I spent on gifts for my coworker and brother? | ✓ | ✓ | ✓ | ✗ | ✗ | session-012 |
| 27016adc | What percentage of the countryside property's price is the cost of the renovations I plan to do on my current house? | ✓ | ✓ | ✓ | ✗ | ✗ | session-032 |
| e3038f8c | How many rare items do I have in total? | ✗ | ✓ | ✗ | ✗ | ✗ | session-031 |
| 720133ac | What is the total cost of Lola's vet visit and flea medication? | ✗ | ✓ | ✓ | ✗ | ✗ | session-046 |
| 157a136e | How many years older is my grandma than me? | ✗ | ✓ | ✓ | ✗ | ✗ | session-009 |
| e831120c | How many weeks did it take me to watch all the Marvel Cinematic Universe movies and the main Star Wars films? | ✗ | ✓ | ✓ | ✗ | ✗ | session-005 |
| bc8a6e93_abs | What did I bake for my uncle's birthday party? | ✗ | ✓ | ✓ | ✓ | ✓ | session-036 |
| 80ec1f4f_abs | How many different museums or galleries did I visit in December? | ✓ | ✓ | ✓ | ✓ | ✓ | session-022 |
| 2698e78f_abs | How often do I see Dr. Johnson? | ✗ | ✓ | ✗ | ✓ | ✓ | session-007 |
| 6aeb4375_abs | How many Italian restaurants have I tried in my city? | ✓ | ✓ | ✗ | ✓ | ✓ | session-016 |
| a96c20ee_abs | At which university did I present a poster for my undergrad course research project? | ✗ | ✓ | ✗ | ✓ | ✓ | session-041 |
| 031748ae_abs | How many engineers do I lead when I just started my new role as Software Engineer Manager? | ✗ | ✓ | ✗ | ✓ | ✗ | session-045 |

## Routed answers and references

| Case | Winner and raw dot product | Published reference | Routed answer |
|---|---|---|---|
| 42ec0761 | session-047 · 212,975.18 | Yes | You mentioned earlier that you already have a spare screwdriver that you picked up when you organized your computer desk a while ago. |
| f685340e | session-039 · 236,297.28 | Previously, you play tennis with your friends at the local park every week (on Sunday). Currently, you play tennis every other week (on Sunday). | You play tennis with your friends at the local park every other week. |
| 7401057b | session-036 · 228,718.00 | Two | The number of free night stays you can redeem depends entirely on your specific Hilton Honors membership tier, the type of points you have accumulated (e.g., standard points vs. award nights), and the point cost of the specific hotel and dates you wish to book, as there is no fixed universal limit. |
| 6a1eabeb | session-040 · 218,909.40 | 25 minutes and 50 seconds (or 25:50) | Your personal best time in the charity 5K run was 25:50. |
| 5c40ec5b | session-014 · 206,948.74 | We've met up twice. | The provided text does not mention anyone named Alex from Germany, so the number of times you have met up with him is not stated. |
| 0977f2af | session-015 · 220,490.48 | Instant Pot | The provided conversation history does not contain any information about kitchen gadgets or an Air Fryer, so it is impossible to answer this question based on the text. |
| gpt4_5438fa52 | session-025 · 229,479.61 | Spanish classes | The provided text does not contain information about when you attended a cultural festival or started your Spanish classes, so it is impossible to determine which event happened first. |
| gpt4_fa19884d | session-010 · 214,878.21 | a bluegrass band that features a banjo player | The provided conversation history does not contain any information about an artist you started listening to last Friday. |
| 0db4c65d | session-040 · 299,236.19 | 18 days. 19 days (including the last day) is also acceptable. | The provided conversation does not contain information about when you finished reading 'The Seven Husbands of Evelyn Hugo' or the specific date of the book reading event, so it is impossible to determine how many days had passed. |
| gpt4_6dc9b45b | session-021 · 218,020.78 | 4 months ago | The provided conversation history does not contain any information about you attending the Seattle International Film Festival, so it is impossible to determine when that occurred. |
| gpt4_fe651585 | session-005 · 196,846.17 | Alex | The provided conversation history does not contain any information about Rachel or Alex, so it is impossible to determine who became a parent first. |
| gpt4_1d80365e | session-011 · 223,846.47 | 2 days. 3 days (including the last day) is also acceptable. | The provided conversation does not mention a solo camping trip to Yosemite National Park, so the number of days spent on such a trip cannot be determined from the text. |
| a3332713 | session-012 · 230,025.70 | $200 | The provided conversation does not contain any information regarding gifts purchased for a coworker or a brother, so the total amount spent cannot be determined. |
| 27016adc | session-032 · 240,480.28 | 10% | The provided text does not contain information regarding the price of a countryside property or the specific percentage of that price represented by your renovation costs. |
| e3038f8c | session-031 · 203,914.88 | 99 | I do not have access to your personal inventory or game data, so I cannot determine how many rare items you have. |
| 720133ac | session-046 · 226,642.70 | $75 | The total cost is $35, calculated by adding the $25 for the flea and tick prevention medication to the $10 for the vet visit. |
| 157a136e | session-009 · 197,203.12 | 43 | I do not have access to your personal information, including your age or your grandma's age, so I cannot answer this question. |
| e831120c | session-005 · 240,436.66 | 3.5 weeks | The provided conversation history does not contain any information regarding your viewing schedule for the Marvel Cinematic Universe or Star Wars films. |
| bc8a6e93_abs | session-036 · 209,232.33 | You did not mention this information. You mentioned baking for your niece's birthday party but not your uncle's | The provided conversation history does not contain any information about baking or a birthday party, so it is impossible to determine what you baked. |
| 80ec1f4f_abs | session-022 · 206,307.04 | 0. You did not mention visitng any museum in December | I do not have access to your personal travel history or activity logs, so I cannot determine how many museums or galleries you visited in December. |
| 2698e78f_abs | session-007 · 197,057.50 | The information provided is not enough. You mentioned seeing Dr. Smith but not Dr. Johnson. | The provided conversation does not contain any information regarding Dr. Johnson or the frequency of your appointments with them. |
| 6aeb4375_abs | session-016 · 204,814.52 | The information provided is not enough. You mentioned trying Korean restaurants but not Italian restaurants. | I do not have access to your personal history or location data, so I cannot determine how many Italian restaurants you have tried. |
| a96c20ee_abs | session-041 · 216,331.45 | The information provided is not enough. You did not mention presenting a poster for your undergrad course research project. | The provided conversation history does not contain any information about your undergraduate research project or the university where you presented a poster. |
| 031748ae_abs | session-045 · 223,273.14 | The information provided is not enough. You mentioned starting the role as Senior Software Engineer but not Software Engineer Manager. | You lead a team of five engineers. |

[Full rankings and load receipts](native/) · [All five conditions as JSONL](results.jsonl) · [Original report](../../REPORT.md)
