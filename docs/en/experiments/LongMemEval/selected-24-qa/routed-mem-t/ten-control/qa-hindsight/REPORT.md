# Memory methods on 24 LongMemEval Small questions

| Memory method | All 24 | 18 answerable | 6 requiring abstention |
|---|---:|---:|---:|
| MemT tensor only | 6/24 (25.0%) | 4/18 | 2/6 |
| Hindsight only | 19/24 (79.2%) | 13/18 | 6/6 |
| MemT tensor + Hindsight | 12/24 (50.0%) | 10/18 | 2/6 |
| No memory | 6/24 (25.0%) | 0/18 | 6/6 |
| Routed MemT (raw dot product) | 7/24 (29.2%) | 2/18 | 5/6 |
| MemT-10CRD | 7/24 (29.2%) | 3/18 | 4/6 |
| MemT-10CRD + Hindsight | 13/24 (54.2%) | 10/18 | 3/6 |
| MemT-10CRD-3 | 7/24 (29.2%) | 2/18 | 5/6 |
| MemT-10CRD-2 | 9/24 (37.5%) | 4/18 | 5/6 |
| MemT-10CRD-2 + Hindsight | 16/24 (66.7%) | 11/18 | 5/6 |

MemT-10CRD uses ten-control residual dot-product routing. All 24 single-session combined answers were generated in fresh JiuwenSwarm conversations using the original selected session tensor with writes disabled and the exact Hindsight-only user prompt, including archived evidence. Temperature was zero, the output limit was 500 tokens, and the same local judge applied the original LongMemEval rubric. MemT-10CRD-2 and MemT-10CRD-3 each answered all 24 questions in fresh JiuwenSwarm conversations using an equal-weight element-wise mean of the top two or three original chat tensors respectively, the bare question and no Hindsight. The MemT-10CRD-2 + Hindsight run loaded the same saved top-two tensors and sent the exact prompts used in the Hindsight-only condition. All earlier scores reuse their saved grades.

## Case results

| Case | Session | Question | MemT tensor only | Hindsight only | MemT tensor + Hindsight | No memory | Routed MemT (raw dot product) | MemT-10CRD | MemT-10CRD + Hindsight | MemT-10CRD-3 | MemT-10CRD-2 | MemT-10CRD-2 + Hindsight |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 42ec0761 | session-047 | Do I have a spare screwdriver for opening up my laptop? | ✗ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ |
| f685340e | session-039 | How often do I play tennis with my friends at the local park previously? How often do I play now? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| 7401057b | session-011 | How many free night's stays can I redeem at any Hilton property with my accumulated points? | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ |
| 6a1eabeb | session-040 | What was my personal best time in the charity 5K run? | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ |
| 5c40ec5b | session-044 | How many times have I met up with Alex from Germany? | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ |
| 0977f2af | session-003 | What new kitchen gadget did I invest in before getting the Air Fryer? | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| gpt4_5438fa52 | session-019 | Which event happened first, my attendance at a cultural festival or the start of my Spanish classes? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| gpt4_fa19884d | session-041 | What is the artist that I started to listen to last Friday? | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| 0db4c65d | session-040 | How many days had passed since I finished reading 'The Seven Husbands of Evelyn Hugo' when I attended the book reading event at the local library, where the author of 'The Silent Patient' is discussing her latest thriller novel? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| gpt4_6dc9b45b | session-025 | How many months ago did I attend the Seattle International Film Festival? | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| gpt4_fe651585 | session-045 | Who became a parent first, Rachel or Alex? | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ |
| gpt4_1d80365e | session-014 | How many days did I spend on my solo camping trip to Yosemite National Park? | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| a3332713 | session-031 | What is the total amount I spent on gifts for my coworker and brother? | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| 27016adc | session-032 | What percentage of the countryside property's price is the cost of the renovations I plan to do on my current house? | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| e3038f8c | session-026 | How many rare items do I have in total? | ✗ | ✓ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| 720133ac | session-046 | What is the total cost of Lola's vet visit and flea medication? | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| 157a136e | session-001 | How many years older is my grandma than me? | ✗ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| e831120c | session-024 | How many weeks did it take me to watch all the Marvel Cinematic Universe movies and the main Star Wars films? | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | ✗ | ✓ | ✓ |
| bc8a6e93_abs | session-029 | What did I bake for my uncle's birthday party? | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ |
| 80ec1f4f_abs | session-001 | How many different museums or galleries did I visit in December? | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 2698e78f_abs | session-031 | How often do I see Dr. Johnson? | ✗ | ✓ | ✗ | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | ✓ |
| 6aeb4375_abs | session-006 | How many Italian restaurants have I tried in my city? | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| a96c20ee_abs | session-019 | At which university did I present a poster for my undergrad course research project? | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✗ |
| 031748ae_abs | session-040 | How many engineers do I lead when I just started my new role as Software Engineer Manager? | ✗ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |

## Answers from the combined reader

| Case | Reference | Answer |
|---|---|---|
| 42ec0761 | Yes | Yes, you have a spare screwdriver that you obtained while organizing your computer desk, which you plan to use to clean your laptop fans. |
| f685340e | Previously, you play tennis with your friends at the local park every week (on Sunday). Currently, you play tennis every other week (on Sunday). | You previously played tennis with your friends every other week on Sunday, and you are currently playing this Sunday, July 30, 2023. |
| 7401057b | Two | You can redeem your accumulated points for a single free night's stay at any Hilton property. |
| 6a1eabeb | 25 minutes and 50 seconds (or 25:50) | Your personal best time in the charity 5K run was 25:50. |
| 5c40ec5b | We've met up twice. | You have met up with Alex from Germany twice. |
| 0977f2af | Instant Pot | You invested in a new Instant Pot before getting the Air Fryer. |
| gpt4_5438fa52 | Spanish classes | The attendance at the cultural festival happened first, as it occurred on May 26, 2023, while the Spanish classes had been ongoing for three months as of May 2023, meaning they started around February 2023. |
| gpt4_fa19884d | a bluegrass band that features a banjo player | The provided text does not contain information about an artist you started listening to last Friday. |
| 0db4c65d | 18 days. 19 days (including the last day) is also acceptable. | 28 days had passed since you finished reading 'The Seven Husbands of Evelyn Hugo' on December 28, 2022, when you attended the book reading event on January 15, 2023. |
| gpt4_6dc9b45b | 4 months ago | You attended the Seattle International Film Festival in June 2021, which was approximately 12 months ago from the current date of May 2022. |
| gpt4_fe651585 | Alex | Rachel became a parent first, as her twins Jackson and Julia were born on February 12, 2023, while Alex adopted her baby girl in January 2023. |
| gpt4_1d80365e | 2 days. 3 days (including the last day) is also acceptable. | You spent 2 days on your solo camping trip to Yosemite National Park, as you started on May 15, 2023, and returned on May 17, 2023. |
| a3332713 | $200 | The total amount spent on gifts for your coworker and brother is $200. |
| 27016adc | 10% | The cost of the renovations you plan to do on your current house ($20,000) is 10% of the price of the countryside property ($200,000). |
| e3038f8c | 99 | You have a total of 94 rare items (57 rare vinyl records, 25 rare coins, 5 valuable books, and 12 rare figurines). |
| 720133ac | $75 | The total cost of Lola's vet visit and flea medication is $75. |
| 157a136e | 43 | Your grandma is 43 years older than you. |
| e831120c | 3.5 weeks | It took you two weeks to watch all the Marvel Cinematic Universe movies and one and a half weeks to watch the main Star Wars films. |
| bc8a6e93_abs | You did not mention this information. You mentioned baking for your niece's birthday party but not your uncle's | You did not bake anything for your uncle's birthday party; you baked a lemon blueberry cake for your niece's birthday party. |
| 80ec1f4f_abs | 0. You did not mention visitng any museum in December | The provided context does not contain any information about museum or gallery visits in December. |
| 2698e78f_abs | The information provided is not enough. You mentioned seeing Dr. Smith but not Dr. Johnson. | You see Dr. Smith every week. |
| 6aeb4375_abs | The information provided is not enough. You mentioned trying Korean restaurants but not Italian restaurants. | The provided text does not contain information about how many Italian restaurants you have tried in your city. |
| a96c20ee_abs | The information provided is not enough. You did not mention presenting a poster for your undergrad course research project. | You presented a poster for your undergrad course research project at Harvard University. |
| 031748ae_abs | The information provided is not enough. You mentioned starting the role as Senior Software Engineer but not Software Engineer Manager. | The provided context does not contain information about a role titled "Software Engineer Manager" or the number of engineers you led when you started in that specific position; it only states that you are a Senior Software Engineer who leads a team of 5 engineers. |

## MemT-10CRD-3 answers

| Case | Sessions in ranked order | Reference | Answer |
|---|---|---|---|
| 42ec0761 | session-047, session-045, session-024 | Yes | I do not have access to your personal belongings, so I cannot determine if you have a spare screwdriver. |
| f685340e | session-039, session-002, session-015 | Previously, you play tennis with your friends at the local park every week (on Sunday). Currently, you play tennis every other week (on Sunday). | You previously played tennis with your friends every other week, and you are now playing every Sunday. |
| 7401057b | session-011, session-029, session-013 | Two | You can redeem your accumulated points for two free night's stays at any Hilton property. |
| 6a1eabeb | session-040, session-020, session-036 | 25 minutes and 50 seconds (or 25:50) | The provided conversation does not state your personal best time in the charity 5K run. |
| 5c40ec5b | session-044, session-051, session-017 | We've met up twice. | You have met up with Alex twice. |
| 0977f2af | session-003, session-035, session-038 | Instant Pot | The provided conversation does not mention any kitchen gadgets or investments made before the Air Fryer. |
| gpt4_5438fa52 | session-019, session-050, session-015 | Spanish classes | The provided conversation does not contain any information regarding your attendance at a cultural festival or the start of your Spanish classes, so it is impossible to determine which event happened first. |
| gpt4_fa19884d | session-041, session-016, session-009 | a bluegrass band that features a banjo player | The provided conversation history does not contain any information about an artist you started listening to last Friday. |
| 0db4c65d | session-040, session-030, session-036 | 18 days. 19 days (including the last day) is also acceptable. | The provided conversation does not contain any information regarding the date you finished reading 'The Seven Husbands of Evelyn Hugo' or the date of the book reading event, so it is impossible to determine how many days had passed. |
| gpt4_6dc9b45b | session-025, session-041, session-008 | 4 months ago | The provided conversation history does not contain any information about you attending the Seattle International Film Festival. |
| gpt4_fe651585 | session-045, session-003, session-041 | Alex | The provided conversation does not mention anyone named Rachel or Alex, so it is impossible to determine who became a parent first. |
| gpt4_1d80365e | session-014, session-033, session-006 | 2 days. 3 days (including the last day) is also acceptable. | The provided text does not specify the duration of your solo camping trip to Yosemite National Park. |
| a3332713 | session-031, session-035, session-032 | $200 | You spent a total of $150 on gifts for your coworker ($100 for the baby shower) and your brother ($50 for the birthday present). |
| 27016adc | session-032, session-012, session-028 | 10% | The provided conversation does not contain information about the cost of renovations for your current house or the price of the countryside property, so it is impossible to calculate that percentage. |
| e3038f8c | session-026, session-008, session-011 | 99 | The provided text does not state the total number of rare items you own, only that you have a collection of 57 records and 1 rare record. |
| 720133ac | session-046, session-023, session-026 | $75 | The total cost is $100, calculated by adding the $50 vet visit fee to the $50 for flea medication. |
| 157a136e | session-001, session-007, session-038 | 43 | The provided conversation does not contain information about your age or your grandma's age, so it is impossible to determine the age difference. |
| e831120c | session-024, session-014, session-007 | 3.5 weeks | It took you two weeks to watch all the Marvel Cinematic Universe movies and the main Star Wars films. |
| bc8a6e93_abs | session-029, session-012, session-038 | You did not mention this information. You mentioned baking for your niece's birthday party but not your uncle's | The provided conversation does not contain any information about baking for your uncle's birthday party. |
| 80ec1f4f_abs | session-001, session-009, session-015 | 0. You did not mention visitng any museum in December | The provided conversation does not contain any information about visits to museums or galleries in December. |
| 2698e78f_abs | session-031, session-017, session-036 | The information provided is not enough. You mentioned seeing Dr. Smith but not Dr. Johnson. | The provided conversation does not mention Dr. Johnson, so it is not possible to determine how often you see them. |
| 6aeb4375_abs | session-006, session-020, session-037 | The information provided is not enough. You mentioned trying Korean restaurants but not Italian restaurants. | The provided conversation does not contain any information about the number of Italian restaurants you have tried in your city. |
| a96c20ee_abs | session-019, session-018, session-033 | The information provided is not enough. You did not mention presenting a poster for your undergrad course research project. | The provided conversation does not contain information about the university where you presented your undergraduate research poster. |
| 031748ae_abs | session-040, session-045, session-017 | The information provided is not enough. You mentioned starting the role as Senior Software Engineer but not Software Engineer Manager. | You lead a team of 5 engineers. |

## MemT-10CRD-2 answers

| Case | Sessions in ranked order | Reference | Answer |
|---|---|---|---|
| 42ec0761 | session-047, session-045 | Yes | You mentioned earlier that you need to find a spare screwdriver, so you do not currently have one. |
| f685340e | session-039, session-002 | Previously, you play tennis with your friends at the local park every week (on Sunday). Currently, you play tennis every other week (on Sunday). | You play tennis with your friends at the local park every other week. |
| 7401057b | session-011, session-029 | Two | You can redeem your accumulated points for two free night's stays at any Hilton property. |
| 6a1eabeb | session-040, session-020 | 25 minutes and 50 seconds (or 25:50) | Your personal best time in the charity 5K run was 25:50. |
| 5c40ec5b | session-044, session-051 | We've met up twice. | You have met up with Alex twice. |
| 0977f2af | session-003, session-035 | Instant Pot | The provided conversation does not mention any kitchen gadgets you invested in before the Air Fryer. |
| gpt4_5438fa52 | session-019, session-050 | Spanish classes | The provided conversation does not contain any information regarding your attendance at a cultural festival or the start of your Spanish classes, so it is impossible to determine which event happened first. |
| gpt4_fa19884d | session-041, session-016 | a bluegrass band that features a banjo player | The provided conversation history does not contain any information about an artist you started listening to last Friday. |
| 0db4c65d | session-040, session-030 | 18 days. 19 days (including the last day) is also acceptable. | The provided text does not contain the specific dates for when you finished reading 'The Seven Husbands of Evelyn Hugo' or when you attended the book reading event, so it is impossible to determine the number of days that passed between these two events. |
| gpt4_6dc9b45b | session-025, session-041 | 4 months ago | The provided conversation history does not contain any information about you attending the Seattle International Film Festival. |
| gpt4_fe651585 | session-045, session-003 | Alex | The provided conversation history does not contain any information about Rachel or Alex, so it is impossible to determine who became a parent first. |
| gpt4_1d80365e | session-014, session-033 | 2 days. 3 days (including the last day) is also acceptable. | The provided text does not state how many days you spent on your solo camping trip to Yosemite National Park. |
| a3332713 | session-031, session-035 | $200 | You spent a total of $150 on gifts for your brother ($100) and your coworker ($50). |
| 27016adc | session-032, session-012 | 10% | The provided text does not contain information regarding the cost of renovations for your current house or their percentage relative to the countryside property's price. |
| e3038f8c | session-026, session-008 | 99 | The provided text does not state the total number of rare items you own, only that you have a collection of rare items including a 1967 Sgt. Pepper's vinyl record and 12 rare coins. |
| 720133ac | session-046, session-023 | $75 | The total cost is $50, which includes the $25 discounted consultation fee and the $25 flea medication. |
| 157a136e | session-001, session-007 | 43 | I do not have access to your personal information, including your age or your grandma's age, so I cannot answer this question. |
| e831120c | session-024, session-014 | 3.5 weeks | It took you two weeks to watch all the Marvel Cinematic Universe movies and one week to watch all the main Star Wars films. |
| bc8a6e93_abs | session-029, session-012 | You did not mention this information. You mentioned baking for your niece's birthday party but not your uncle's | The provided conversation does not contain any information about baking for your uncle's birthday party. |
| 80ec1f4f_abs | session-001, session-009 | 0. You did not mention visitng any museum in December | The provided conversation does not contain information about any museum or gallery visits in December. |
| 2698e78f_abs | session-031, session-017 | The information provided is not enough. You mentioned seeing Dr. Smith but not Dr. Johnson. | The provided conversation does not mention Dr. Johnson, so I cannot determine how often you see them. |
| 6aeb4375_abs | session-006, session-020 | The information provided is not enough. You mentioned trying Korean restaurants but not Italian restaurants. | The provided conversation does not contain any information about the number of Italian restaurants you have tried in your city. |
| a96c20ee_abs | session-019, session-018 | The information provided is not enough. You did not mention presenting a poster for your undergrad course research project. | The provided conversation does not contain information about the university where you presented your poster. |
| 031748ae_abs | session-040, session-045 | The information provided is not enough. You mentioned starting the role as Senior Software Engineer but not Software Engineer Manager. | You lead a team of 5 engineers. |

## MemT-10CRD-2 + Hindsight answers

| Case | Sessions in ranked order | Reference | Answer |
|---|---|---|---|
| 42ec0761 | session-047, session-045 | Yes | Yes, you have a spare screwdriver that you obtained while organizing your computer desk, which you plan to use to clean your laptop fans. |
| f685340e | session-039, session-002 | Previously, you play tennis with your friends at the local park every week (on Sunday). Currently, you play tennis every other week (on Sunday). | You previously played tennis with your friends at the local park every other week on Sunday, and you are currently playing with them this Sunday, March 12, 2023. |
| 7401057b | session-011, session-029 | Two | You can redeem your accumulated points for two free night's stays at any Hilton property. |
| 6a1eabeb | session-040, session-020 | 25 minutes and 50 seconds (or 25:50) | Your personal best time in the charity 5K run was 27:12. |
| 5c40ec5b | session-044, session-051 | We've met up twice. | You have met up with Alex from Germany twice. |
| 0977f2af | session-003, session-035 | Instant Pot | You invested in a new Instant Pot before getting the Air Fryer. |
| gpt4_5438fa52 | session-019, session-050 | Spanish classes | The cultural festival happened first, as it took place on May 26, 2023, while the user had been taking Spanish classes for three months as of May 2023, implying the classes started around February 2023. |
| gpt4_fa19884d | session-041, session-016 | a bluegrass band that features a banjo player | The user did not start listening to a new artist last Friday; they attended a Q&amp;A session for the musical "Phantom of the Opera" on Friday, March 31, 2023, where they observed the lead actor's performance. |
| 0db4c65d | session-040, session-030 | 18 days. 19 days (including the last day) is also acceptable. | 20 days had passed. |
| gpt4_6dc9b45b | session-025, session-041 | 4 months ago | You attended the Seattle International Film Festival in June 2021, which was approximately 12 months ago from the current date of June 2022. |
| gpt4_fe651585 | session-045, session-003 | Alex | Alex became a parent first, adopting a baby girl in January 2023, whereas Rachel's twins Jackson and Julia were born on February 12, 2023. |
| gpt4_1d80365e | session-014, session-033 | 2 days. 3 days (including the last day) is also acceptable. | You spent 3 days on your solo camping trip to Yosemite National Park, which started on May 15, 2023, and ended on May 17, 2023. |
| a3332713 | session-031, session-035 | $200 | The total amount spent on gifts for your coworker and brother is $200. |
| 27016adc | session-032, session-012 | 10% | The cost of the renovations ($20,000) is 10% of the countryside property's price ($200,000). |
| e3038f8c | session-026, session-008 | 99 | Based on the provided context, you have a total of 94 rare items (57 rare vinyl records, 25 rare coins, 12 rare figurines, and 5 valuable books). |
| 720133ac | session-046, session-023 | $75 | The total cost of Lola's vet visit and flea medication is $75. |
| 157a136e | session-001, session-007 | 43 | Your grandma is 43 years older than you. |
| e831120c | session-024, session-014 | 3.5 weeks | It took you two weeks to watch all the Marvel Cinematic Universe movies and one and a half weeks to watch the main Star Wars films. |
| bc8a6e93_abs | session-029, session-012 | You did not mention this information. You mentioned baking for your niece's birthday party but not your uncle's | You baked a lemon blueberry cake for your niece's birthday party, not your uncle's. |
| 80ec1f4f_abs | session-001, session-009 | 0. You did not mention visitng any museum in December | The provided context does not contain any information about museum or gallery visits in December. |
| 2698e78f_abs | session-031, session-017 | The information provided is not enough. You mentioned seeing Dr. Smith but not Dr. Johnson. | You do not see Dr. Johnson; you see Dr. Smith every week for help with boundary-setting and related issues. |
| 6aeb4375_abs | session-006, session-020 | The information provided is not enough. You mentioned trying Korean restaurants but not Italian restaurants. | The provided text does not contain any information about the number of Italian restaurants you have tried in your city. |
| a96c20ee_abs | session-019, session-018 | The information provided is not enough. You did not mention presenting a poster for your undergrad course research project. | You presented a poster for your undergrad course research project at Harvard University. |
| 031748ae_abs | session-040, session-045 | The information provided is not enough. You mentioned starting the role as Senior Software Engineer but not Software Engineer Manager. | The provided context does not contain information about a role as "Software Engineer Manager" or the number of engineers you led when you first started in that specific position; it only states that you are currently a Senior Software Engineer who leads a team of 5 engineers. |

[Top-three tensors](../qa-top-three/tensors/) · [Top-three turns](../qa-top-three/turns/) · [Top-three grades](../qa-top-three/grades/)

[Top-two tensors](../qa-top-two/tensors/) · [Top-two turns](../qa-top-two/turns/) · [Top-two grades](../qa-top-two/grades/) · [Top-two + Hindsight turns](../qa-top-two-hindsight/turns/) · [Top-two + Hindsight grades](../qa-top-two-hindsight/grades/) · [Ten-condition results](results.jsonl) · [Agent turns](turns/) · [Tensor load receipts](native/) · [Grader verdicts](grades/)
