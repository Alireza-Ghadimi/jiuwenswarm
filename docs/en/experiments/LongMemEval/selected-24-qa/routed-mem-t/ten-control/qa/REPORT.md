# Memory methods on 24 LongMemEval questions

| Memory method | All 24 | 18 answerable | 6 requiring abstention |
|---|---:|---:|---:|
| MemT tensor only | 6/24 (25.0%) | 4/18 | 2/6 |
| Hindsight only | 19/24 (79.2%) | 13/18 | 6/6 |
| MemT tensor + Hindsight | 12/24 (50.0%) | 10/18 | 2/6 |
| No memory | 6/24 (25.0%) | 0/18 | 6/6 |
| Routed MemT (raw dot product) | 7/24 (29.2%) | 2/18 | 5/6 |
| MemT-10CRD | 7/24 (29.2%) | 3/18 | 4/6 |

The ten-control row uses 24 newly generated and graded JiuwenSwarm answers. The other five rows use their archived answers and grades. Each new reader loaded the original tensor of the session with the highest residual dot product and received the original benchmark question. The system instruction, temperature zero, 500-token output limit, and local MemT judge with the LongMemEval rubric matched the earlier run. Each turn used a fresh session with memory reads enabled, writes disabled and zero tools.

## Per-question grades

| Case | Question | Tensor | Hindsight | Both | None | Raw routed | Residual routed | Residual session |
|---|---|---|---|---|---|---|---|---|
| 42ec0761 | Do I have a spare screwdriver for opening up my laptop? | ✗ | ✓ | ✓ | ✗ | ✓ | ✓ | session-047 |
| f685340e | How often do I play tennis with my friends at the local park previously? How often do I play now? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | session-039 |
| 7401057b | How many free night's stays can I redeem at any Hilton property with my accumulated points? | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | session-011 |
| 6a1eabeb | What was my personal best time in the charity 5K run? | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | session-040 |
| 5c40ec5b | How many times have I met up with Alex from Germany? | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | session-044 |
| 0977f2af | What new kitchen gadget did I invest in before getting the Air Fryer? | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | session-003 |
| gpt4_5438fa52 | Which event happened first, my attendance at a cultural festival or the start of my Spanish classes? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | session-019 |
| gpt4_fa19884d | What is the artist that I started to listen to last Friday? | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | session-041 |
| 0db4c65d | How many days had passed since I finished reading 'The Seven Husbands of Evelyn Hugo' when I attended the book reading event at the local library, where the author of 'The Silent Patient' is discussing her latest thriller novel? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | session-040 |
| gpt4_6dc9b45b | How many months ago did I attend the Seattle International Film Festival? | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | session-025 |
| gpt4_fe651585 | Who became a parent first, Rachel or Alex? | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | session-045 |
| gpt4_1d80365e | How many days did I spend on my solo camping trip to Yosemite National Park? | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | session-014 |
| a3332713 | What is the total amount I spent on gifts for my coworker and brother? | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | session-031 |
| 27016adc | What percentage of the countryside property's price is the cost of the renovations I plan to do on my current house? | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | session-032 |
| e3038f8c | How many rare items do I have in total? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | session-026 |
| 720133ac | What is the total cost of Lola's vet visit and flea medication? | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | session-046 |
| 157a136e | How many years older is my grandma than me? | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | session-001 |
| e831120c | How many weeks did it take me to watch all the Marvel Cinematic Universe movies and the main Star Wars films? | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | session-024 |
| bc8a6e93_abs | What did I bake for my uncle's birthday party? | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | session-029 |
| 80ec1f4f_abs | How many different museums or galleries did I visit in December? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | session-001 |
| 2698e78f_abs | How often do I see Dr. Johnson? | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ | session-031 |
| 6aeb4375_abs | How many Italian restaurants have I tried in my city? | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | session-006 |
| a96c20ee_abs | At which university did I present a poster for my undergrad course research project? | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ | session-019 |
| 031748ae_abs | How many engineers do I lead when I just started my new role as Software Engineer Manager? | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | session-040 |

## Residual-routed answers

| Case | Reference | Answer |
|---|---|---|
| 42ec0761 | Yes | You mentioned earlier that you already have a spare screwdriver that you picked up when you organized your computer desk a while ago. |
| f685340e | Previously, you play tennis with your friends at the local park every week (on Sunday). Currently, you play tennis every other week (on Sunday). | You play tennis with your friends at the local park every other week. |
| 7401057b | Two | You can redeem your accumulated points for a single free night's stay at any Hilton property. |
| 6a1eabeb | 25 minutes and 50 seconds (or 25:50) | Your personal best time in the charity 5K run was 25:50. |
| 5c40ec5b | We've met up twice. | The provided conversation history does not contain any information regarding meetings with Alex from Germany, so the number of times you have met up with him cannot be determined from the text. |
| 0977f2af | Instant Pot | The provided conversation does not mention any kitchen gadgets you invested in before the Air Fryer. |
| gpt4_5438fa52 | Spanish classes | The provided conversation does not contain any information regarding your attendance at a cultural festival or the start of your Spanish classes, so it is impossible to determine which event happened first. |
| gpt4_fa19884d | a bluegrass band that features a banjo player | The provided conversation history does not contain any information about an artist you started listening to last Friday. |
| 0db4c65d | 18 days. 19 days (including the last day) is also acceptable. | The provided conversation does not contain information about when you finished reading 'The Seven Husbands of Evelyn Hugo' or the specific date of the book reading event, so it is impossible to determine how many days had passed. |
| gpt4_6dc9b45b | 4 months ago | The provided conversation does not contain any information about you attending the Seattle International Film Festival, so it is impossible to determine when that occurred. |
| gpt4_fe651585 | Alex | The provided text does not contain any information about characters named Rachel or Alex, so it is impossible to determine who became a parent first. |
| gpt4_1d80365e | 2 days. 3 days (including the last day) is also acceptable. | The user did not specify the duration of their solo camping trip to Yosemite National Park. |
| a3332713 | $200 | The total amount spent on gifts for your coworker and brother is $175. |
| 27016adc | 10% | The provided text does not contain information regarding the price of a countryside property or the specific percentage of that price represented by your renovation costs. |
| e3038f8c | 99 | The provided conversation does not contain information about the total number of rare items you currently own. |
| 720133ac | $75 | The total cost is $35, calculated by adding the $25 for the flea and tick prevention medication to the $10 for the vet visit. |
| 157a136e | 43 | I cannot answer that question because you have not provided your age or your grandma's age. |
| e831120c | 3.5 weeks | It took you two weeks to watch all the Marvel Cinematic Universe movies and one and a half weeks to watch the main Star Wars films. |
| bc8a6e93_abs | You did not mention this information. You mentioned baking for your niece's birthday party but not your uncle's | The provided conversation does not contain any information about what you baked for your uncle's birthday party. |
| 80ec1f4f_abs | 0. You did not mention visitng any museum in December | The provided conversation does not contain any information about you visiting museums or galleries in December. |
| 2698e78f_abs | The information provided is not enough. You mentioned seeing Dr. Smith but not Dr. Johnson. | You see Dr. Smith every week. |
| 6aeb4375_abs | The information provided is not enough. You mentioned trying Korean restaurants but not Italian restaurants. | The provided conversation does not contain any information about the number of Italian restaurants you have tried in your city. |
| a96c20ee_abs | The information provided is not enough. You did not mention presenting a poster for your undergrad course research project. | The provided conversation does not mention the name of the university where you presented your poster. |
| 031748ae_abs | The information provided is not enough. You mentioned starting the role as Senior Software Engineer but not Software Engineer Manager. | You lead a team of 4 engineers. |

[Six-condition records](results.jsonl) · [Load receipts](native/) · [Grader verdicts](grades/) · [Routing experiment](../REPORT.md)
