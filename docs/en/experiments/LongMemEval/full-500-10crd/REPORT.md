# MemT-10CRD routing on all 500 LongMemEval Small cases

| Routing outcome | Answerable cases |
|---|---:|
| First-ranked chat was an annotated source | 275/470 (58.5%) |
| At least one annotated source in the top two | 316/470 (67.2%) |
| First annotated source at exactly rank 2 | 41/470 (8.7%) |
| Every annotated source in the top two | 198/470 (42.1%) |

The router ranked the archived chats within each case, for 23,867 candidate scores in total. Each question was encoded alone in a fresh MemT session or loaded from the original 24-case experiment. We removed its projection onto the span of the same ten frozen control-question tensors using jointly fitted coefficients. We ranked by descending residual dot product, breaking ties by ascending local chat ID. All scores and annotated ranks on the original 24 cases were checked against the earlier run.

Each row gives every answer-bearing annotated chat and its rank. For example, `047 @ 1` means local session 47 ranked first. For multi-source questions, any one source qualifies for a hit. Top two includes rank 1. The 30 abstention cases are shown separately in the count and have no answer-bearing target. Their dataset-provided session IDs and ranks remain in the CSV for audit. This test measures retrieval only.

[Download the case table as CSV](case-ranks.csv) · [All candidate scores by case](cases/) · [Original ten-control method](../selected-24-qa/routed-mem-t/ten-control/REPORT.md)

| Case | Question | Candidate chats | Target chat @ rank | Best rank |
|---|---|---:|---|---:|
| `42ec0761` | Do I have a spare screwdriver for opening up my laptop? | 48 | 047 @ 1, 045 @ 2 | 1 |
| `f685340e` | How often do I play tennis with my friends at the local park previously? How often do I play now? | 41 | 039 @ 1, 002 @ 2 | 1 |
| `7401057b` | How many free night's stays can I redeem at any Hilton property with my accumulated points? | 47 | 011 @ 1, 029 @ 2 | 1 |
| `6a1eabeb` | What was my personal best time in the charity 5K run? | 40 | 040 @ 1, 020 @ 2 | 1 |
| `5c40ec5b` | How many times have I met up with Alex from Germany? | 51 | 051 @ 2, 017 @ 3 | 2 |
| `0977f2af` | What new kitchen gadget did I invest in before getting the Air Fryer? | 44 | 040 @ 8, 021 @ 15 | 8 |
| `gpt4_5438fa52` | Which event happened first, my attendance at a cultural festival or the start of my Spanish classes? | 50 | 004 @ 5, 025 @ 13 | 5 |
| `gpt4_fa19884d` | What is the artist that I started to listen to last Friday? | 50 | 028 @ 5, 034 @ 23 | 5 |
| `0db4c65d` | How many days had passed since I finished reading 'The Seven Husbands of Evelyn Hugo' when I attended the book reading event at the local library, where the author of 'The Silent Patient' is discussing her latest thriller novel? | 44 | 040 @ 1, 030 @ 2 | 1 |
| `gpt4_6dc9b45b` | How many months ago did I attend the Seattle International Film Festival? | 48 | 042 @ 4 | 4 |
| `gpt4_fe651585` | Who became a parent first, Rachel or Alex? | 48 | 041 @ 3, 047 @ 12 | 3 |
| `gpt4_1d80365e` | How many days did I spend on my solo camping trip to Yosemite National Park? | 51 | 014 @ 1, 033 @ 2 | 1 |
| `a3332713` | What is the total amount I spent on gifts for my coworker and brother? | 42 | 031 @ 1, 035 @ 2 | 1 |
| `27016adc` | What percentage of the countryside property's price is the cost of the renovations I plan to do on my current house? | 45 | 032 @ 1, 012 @ 2 | 1 |
| `e3038f8c` | How many rare items do I have in total? | 45 | 008 @ 2, 011 @ 3, 016 @ 5, 010 @ 7 | 2 |
| `720133ac` | What is the total cost of Lola's vet visit and flea medication? | 47 | 046 @ 1, 023 @ 2 | 1 |
| `157a136e` | How many years older is my grandma than me? | 47 | 038 @ 3, 045 @ 16 | 3 |
| `e831120c` | How many weeks did it take me to watch all the Marvel Cinematic Universe movies and the main Star Wars films? | 47 | 024 @ 1, 014 @ 2 | 1 |
| `bc8a6e93_abs` | What did I bake for my uncle's birthday party? | 47 | Abstention | — |
| `80ec1f4f_abs` | How many different museums or galleries did I visit in December? | 44 | Abstention | — |
| `2698e78f_abs` | How often do I see Dr. Johnson? | 46 | Abstention | — |
| `6aeb4375_abs` | How many Italian restaurants have I tried in my city? | 46 | Abstention | — |
| `a96c20ee_abs` | At which university did I present a poster for my undergrad course research project? | 53 | Abstention | — |
| `031748ae_abs` | How many engineers do I lead when I just started my new role as Software Engineer Manager? | 52 | Abstention | — |
| `e47becba` | What degree did I graduate with? | 53 | 052 @ 28 | 28 |
| `118b2229` | How long is my daily commute to work? | 45 | 008 @ 14 | 14 |
| `51a45a95` | Where did I redeem a $5 coupon on coffee creamer? | 50 | 043 @ 1 | 1 |
| `58bf7951` | What play did I attend at the local community theater? | 57 | 030 @ 1 | 1 |
| `1e043500` | What is the name of the playlist I created on Spotify? | 50 | 014 @ 3 | 3 |
| `c5e8278d` | What was my last name before I changed it? | 44 | 037 @ 1 | 1 |
| `6ade9755` | Where do I take yoga classes? | 51 | 051 @ 2 | 2 |
| `6f9b354f` | What color did I repaint my bedroom walls? | 50 | 038 @ 11 | 11 |
| `58ef2f1c` | When did I volunteer at the local animal shelter's fundraising dinner? | 50 | 050 @ 1 | 1 |
| `f8c5f88b` | Where did I buy my new tennis racket from? | 46 | 028 @ 3 | 3 |
| `5d3d2817` | What was my previous occupation? | 53 | 027 @ 21 | 21 |
| `7527f7e2` | How much did I spend on a designer handbag? | 45 | 016 @ 1 | 1 |
| `c960da58` | How many playlists do I have on Spotify? | 46 | 005 @ 4 | 4 |
| `3b6f954b` | Where did I attend for my study abroad program? | 50 | 022 @ 6 | 6 |
| `726462e0` | What was the discount I got on my first purchase from the new clothing brand? | 48 | 012 @ 2 | 2 |
| `94f70d80` | How long did it take me to assemble the IKEA bookshelf? | 49 | 047 @ 1 | 1 |
| `66f24dbb` | What did I buy for my sister's birthday gift? | 50 | 020 @ 1 | 1 |
| `ad7109d1` | What speed is my new internet plan? | 44 | 017 @ 14 | 14 |
| `af8d2e46` | How many shirts did I pack for my 5-day trip to Costa Rica? | 50 | 045 @ 1 | 1 |
| `dccbc061` | What was my previous stance on spirituality? | 49 | 018 @ 17 | 17 |
| `c8c3f81d` | What brand are my favorite running shoes? | 52 | 047 @ 1 | 1 |
| `8ebdbe50` | What certification did I complete last month? | 48 | 041 @ 3 | 3 |
| `6b168ec8` | How many bikes do I own? | 50 | 035 @ 3 | 3 |
| `75499fd8` | What breed is my dog? | 52 | 027 @ 4 | 4 |
| `21436231` | How many largemouth bass did I catch on my fishing trip to Lake Michigan? | 50 | 007 @ 1 | 1 |
| `95bcc1c8` | How many amateur comedians did I watch perform at the open mic night? | 46 | 009 @ 1 | 1 |
| `0862e8bf` | What is the name of my cat? | 50 | 028 @ 3 | 3 |
| `853b0a1d` | How old was I when my grandma gave me the silver necklace? | 52 | 017 @ 1 | 1 |
| `a06e4cfe` | What is my preferred gin-to-vermouth ratio for a classic gin martini? | 53 | 010 @ 1 | 1 |
| `37d43f65` | How much RAM did I upgrade my laptop to? | 49 | 040 @ 1 | 1 |
| `b86304ba` | How much is the painting of a sunset worth in terms of the amount I paid for it? | 41 | 040 @ 1 | 1 |
| `d52b4f67` | Where did I attend my cousin's wedding? | 52 | 048 @ 2 | 2 |
| `25e5aa4f` | Where did I complete my Bachelor's degree in Computer Science? | 45 | 036 @ 1 | 1 |
| `caf9ead2` | How long did it take to move to the new apartment? | 43 | 014 @ 1 | 1 |
| `8550ddae` | What type of cocktail recipe did I try last weekend? | 42 | 006 @ 3 | 3 |
| `60d45044` | What type of rice is my favorite? | 51 | 033 @ 2 | 2 |
| `3f1e9474` | Who did I have a conversation with about destiny? | 52 | 012 @ 2 | 2 |
| `86b68151` | Where did I buy my new bookshelf from? | 47 | 036 @ 2 | 2 |
| `577d4d32` | What time do I stop checking work emails and messages? | 46 | 042 @ 5 | 5 |
| `ec81a493` | How many copies of my favorite artist's debut album were released worldwide? | 51 | 039 @ 15 | 15 |
| `15745da0` | How long have I been collecting vintage cameras? | 47 | 007 @ 7 | 7 |
| `e01b8e2f` | Where did I go on a week-long trip with my family? | 53 | 018 @ 11 | 11 |
| `bc8a6e93` | What did I bake for my niece's birthday party? | 48 | 030 @ 17 | 17 |
| `ccb36322` | What is the name of the music streaming service have I been using lately? | 46 | 005 @ 2 | 2 |
| `001be529` | How long did I wait for the decision on my asylum application? | 51 | 043 @ 1 | 1 |
| `b320f3f8` | What type of action figure did I buy from a thrift store? | 46 | 040 @ 1 | 1 |
| `19b5f2b3` | How long was I in Japan for? | 43 | 038 @ 32 | 32 |
| `4fd1909e` | Where did I attend the Imagine Dragons concert? | 55 | 024 @ 1 | 1 |
| `545bd2b5` | How much screen time have I been averaging on Instagram per day? | 44 | 032 @ 2 | 2 |
| `8a137a7f` | What type of bulb did I replace in my bedside lamp? | 51 | 010 @ 1 | 1 |
| `76d63226` | What size is my new Samsung TV? | 48 | 009 @ 28 | 28 |
| `86f00804` | What book am I currently reading? | 43 | 010 @ 1 | 1 |
| `8e9d538c` | How many skeins of worsted weight yarn did I find in my stash? | 48 | 035 @ 1 | 1 |
| `311778f1` | How many hours did I spend watching documentaries on Netflix last month? | 52 | 034 @ 2 | 2 |
| `c19f7a0b` | What time do I usually get home from work on weeknights? | 46 | 020 @ 1 | 1 |
| `4100d0a0` | What is my ethnicity? | 50 | 050 @ 6 | 6 |
| `29f2956b` | How much time do I dedicate to practicing guitar every day? | 47 | 012 @ 3 | 3 |
| `1faac195` | Where does my sister Emily live? | 45 | 004 @ 11 | 11 |
| `faba32e5` | How long did Alex marinate the BBQ ribs in special sauce? | 46 | 029 @ 1 | 1 |
| `f4f1d8a4` | Who gave me a new stand mixer as a birthday gift? | 52 | 051 @ 3 | 3 |
| `c14c00dd` | What brand of shampoo do I currently use? | 51 | 011 @ 10 | 10 |
| `36580ce8` | What health issue did I initially think was just a cold? | 55 | 048 @ 5 | 5 |
| `3d86fd0a` | Where did I meet Sophia? | 55 | 009 @ 1 | 1 |
| `a82c026e` | What game did I finally beat last weekend? | 47 | 032 @ 11 | 11 |
| `0862e8bf_abs` | What is the name of my hamster? | 52 | Abstention | — |
| `15745da0_abs` | How long have I been collecting vintage films? | 50 | Abstention | — |
| `19b5f2b3_abs` | How long was I in Korea for? | 50 | Abstention | — |
| `29f2956b_abs` | How much time do I dedicate to practicing violin every day? | 50 | Abstention | — |
| `f4f1d8a4_abs` | What did my dad gave me as a birthday gift? | 50 | Abstention | — |
| `0a995998` | How many items of clothing do I need to pick up or return from a store? | 44 | 031 @ 1, 020 @ 2, 012 @ 3 | 1 |
| `6d550036` | How many projects have I led or am currently leading? | 47 | 017 @ 8, 040 @ 11, 025 @ 14, 007 @ 30 | 8 |
| `gpt4_59c863d7` | How many model kits have I worked on or bought? | 47 | 033 @ 3, 044 @ 11, 002 @ 13, 041 @ 24 | 3 |
| `b5ef892d` | How many days did I spend on camping trips in the United States this year? | 52 | 035 @ 4, 025 @ 6, 044 @ 7 | 4 |
| `3a704032` | How many plants did I acquire in the last month? | 48 | 002 @ 11, 014 @ 23, 017 @ 31 | 11 |
| `gpt4_d84a3211` | How much total money have I spent on bike-related expenses since the start of the year? | 48 | 001 @ 1, 011 @ 2, 047 @ 3, 010 @ 4 | 1 |
| `aae3761f` | How many hours in total did I spend driving to my three road trip destinations combined? | 47 | 029 @ 3, 006 @ 4, 007 @ 10 | 3 |
| `gpt4_f2262a51` | How many different doctors did I visit? | 45 | 003 @ 11, 006 @ 12, 013 @ 16 | 11 |
| `dd2973ad` | What time did I go to bed on the day before I had a doctor's appointment? | 49 | 023 @ 1, 045 @ 9 | 1 |
| `c4a1ceb8` | How many different types of citrus fruits have I used in my cocktail recipes? | 49 | 022 @ 1, 049 @ 2, 004 @ 3, 032 @ 4 | 1 |
| `gpt4_a56e767c` | How many movie festivals that I attended? | 48 | 030 @ 7, 033 @ 28, 007 @ 40 | 7 |
| `6cb6f249` | How many days did I take social media breaks in total? | 41 | 023 @ 1, 022 @ 2 | 1 |
| `46a3abf7` | How many tanks do I currently have, including the one I set up for my friend's kid? | 50 | 018 @ 7, 009 @ 10, 037 @ 17 | 7 |
| `36b9f61e` | What is the total amount I spent on luxury items in the past few months? | 47 | 016 @ 1, 014 @ 2, 033 @ 7 | 1 |
| `28dc39ac` | How many hours have I spent playing games in total? | 38 | 028 @ 5, 020 @ 13, 012 @ 14, 024 @ 18, 002 @ 22 | 5 |
| `gpt4_2f8be40d` | How many weddings have I attended in this year? | 46 | 042 @ 7, 010 @ 11, 007 @ 12 | 7 |
| `2e6d26dc` | How many babies were born to friends and family members in the last few months? | 54 | 035 @ 1, 005 @ 2, 018 @ 3, 024 @ 5 | 1 |
| `gpt4_15e38248` | How many pieces of furniture did I buy, assemble, sell, or fix in the past few months? | 46 | 033 @ 1, 043 @ 11, 028 @ 14, 007 @ 23 | 1 |
| `88432d0a` | How many times did I bake something in the past two weeks? | 45 | 009 @ 4, 040 @ 20, 038 @ 23, 023 @ 31 | 4 |
| `80ec1f4f` | How many different museums or galleries did I visit in the month of February? | 46 | 028 @ 2, 035 @ 3, 033 @ 10 | 2 |
| `d23cf73b` | How many different cuisines have I learned to cook or tried out in the past few months? | 51 | 048 @ 5, 021 @ 6, 044 @ 11, 033 @ 24 | 5 |
| `gpt4_7fce9456` | How many properties did I view before making an offer on the townhouse in the Brookside neighborhood? | 44 | 029 @ 1, 023 @ 2, 030 @ 3, 040 @ 5, 036 @ 7 | 1 |
| `d682f1a2` | How many different types of food delivery services have I used recently? | 47 | 028 @ 7, 042 @ 15, 009 @ 25 | 7 |
| `7024f17c` | How many hours of jogging and yoga did I do last week? | 47 | 005 @ 1, 027 @ 2, 023 @ 4 | 1 |
| `gpt4_5501fe77` | Which social media platform did I gain the most followers on over the past month? | 45 | 040 @ 1, 037 @ 2, 041 @ 3 | 1 |
| `gpt4_2ba83207` | Which grocery store did I spend the most money at in the past month? | 53 | 049 @ 1, 045 @ 2, 033 @ 4, 031 @ 5 | 1 |
| `2318644b` | How much more did I spend on accommodations per night in Hawaii compared to Tokyo? | 41 | 017 @ 1, 021 @ 10 | 1 |
| `2ce6a0f2` | How many different art-related events did I attend in the past month? | 47 | 039 @ 1, 009 @ 2, 025 @ 10, 041 @ 30 | 1 |
| `gpt4_d12ceb0e` | What is the average age of me, my parents, and my grandparents? | 45 | 017 @ 1, 026 @ 2, 007 @ 6 | 1 |
| `00ca467f` | How many doctor's appointments did I go to in March? | 47 | 013 @ 4, 041 @ 9, 002 @ 14 | 4 |
| `b3c15d39` | How many days did it take for me to receive the new remote shutter release after I ordered it? | 51 | 001 @ 1, 029 @ 2 | 1 |
| `gpt4_31ff4165` | How many health-related devices do I use in a day? | 42 | 031 @ 1, 014 @ 2, 029 @ 4, 015 @ 6, 041 @ 17 | 1 |
| `eeda8a6d` | How many fish are there in total in both of my aquariums? | 49 | 036 @ 1, 011 @ 2 | 1 |
| `2788b940` | How many fitness classes do I attend in a typical week? | 47 | 002 @ 1, 040 @ 4, 044 @ 8, 042 @ 10 | 1 |
| `60bf93ed` | How many days did it take for my laptop backpack to arrive after I bought it? | 51 | 019 @ 1, 013 @ 2 | 1 |
| `9d25d4e0` | How many pieces of jewelry did I acquire in the last two months? | 44 | 034 @ 1, 031 @ 4, 007 @ 5 | 1 |
| `129d1232` | How much money did I raise in total through all the charity events I participated in? | 48 | 047 @ 1, 019 @ 9, 042 @ 18 | 1 |
| `60472f9c` | How many projects have I been working on simultaneously, excluding my thesis? | 45 | 025 @ 1, 030 @ 6, 038 @ 12 | 1 |
| `gpt4_194be4b3` | How many musical instruments do I currently own? | 44 | 007 @ 4, 036 @ 8, 009 @ 11, 010 @ 25, 002 @ 32 | 4 |
| `a9f6b44c` | How many bikes did I service or plan to service in March? | 45 | 018 @ 2, 036 @ 3, 014 @ 12 | 2 |
| `d851d5ba` | How much money did I raise for charity in total? | 46 | 015 @ 1, 008 @ 2, 032 @ 3, 037 @ 4 | 1 |
| `5a7937c8` | How many days did I spend participating in faith-related activities in December? | 42 | 034 @ 1, 023 @ 2, 006 @ 7 | 1 |
| `gpt4_ab202e7f` | How many kitchen items did I replace or fix? | 46 | 044 @ 2, 030 @ 8, 005 @ 11, 035 @ 16, 011 @ 21 | 2 |
| `gpt4_e05b82a6` | How many times did I ride rollercoasters across all the events I attended from July to October? | 46 | 043 @ 1, 038 @ 3, 021 @ 4, 005 @ 9 | 1 |
| `gpt4_731e37d7` | How much total money did I spend on attending workshops in the last four months? | 48 | 027 @ 1, 018 @ 2, 022 @ 4, 024 @ 9 | 1 |
| `edced276` | How many days did I spend in total traveling in Hawaii and in New York City? | 46 | 002 @ 1, 021 @ 2 | 1 |
| `10d9b85a` | How many days did I spend attending workshops, lectures, and conferences in April? | 44 | 030 @ 8, 040 @ 33 | 8 |
| `2b8f3739` | What is the total amount of money I earned from selling my products at the markets? | 47 | 012 @ 1, 043 @ 2, 047 @ 7 | 1 |
| `1a8a66a6` | How many magazine subscriptions do I currently have? | 51 | 040 @ 6, 002 @ 11, 012 @ 17, 011 @ 44 | 6 |
| `c2ac3c61` | How many online courses have I completed in total? | 53 | 052 @ 2, 016 @ 4 | 2 |
| `bf659f65` | How many music albums or EPs have I purchased or downloaded? | 52 | 004 @ 1, 048 @ 2, 033 @ 3 | 1 |
| `gpt4_372c3eed` | How many years in total did I spend in formal education from high school to the completion of my Bachelor's degree? | 45 | 039 @ 1, 006 @ 8, 026 @ 20 | 1 |
| `gpt4_2f91af09` | How many total pieces of writing have I completed since I started writing again three weeks ago, including short stories, poems, and pieces for the writing challenge? | 53 | 052 @ 1, 008 @ 2, 040 @ 4 | 1 |
| `81507db6` | How many graduation ceremonies have I attended in the past three months? | 50 | 032 @ 1, 011 @ 3, 028 @ 4, 004 @ 5, 017 @ 6 | 1 |
| `88432d0a_abs` | How many times did I bake egg tarts in the past two weeks? | 44 | Abstention | — |
| `eeda8a6d_abs` | How many fish are there in my 30-gallon tank? | 49 | Abstention | — |
| `60bf93ed_abs` | How many days did it take for my iPad case to arrive after I bought it? | 51 | Abstention | — |
| `edced276_abs` | How many days did I spend in total traveling in Hawaii and in Seattle? | 47 | Abstention | — |
| `gpt4_372c3eed_abs` | How many years in total did I spend in formal education from high school to the completion of my Master's degree? | 44 | Abstention | — |
| `8a2466db` | Can you recommend some resources where I can learn more about video editing? | 50 | 009 @ 16 | 16 |
| `06878be2` | Can you suggest some accessories that would complement my current photography setup? | 48 | 036 @ 4 | 4 |
| `75832dbd` | Can you recommend some recent publications or conferences that I might find interesting? | 48 | 008 @ 30 | 30 |
| `0edc2aef` | Can you suggest a hotel for my upcoming trip to Miami? | 46 | 040 @ 1 | 1 |
| `35a27287` | Can you recommend some interesting cultural events happening around me this weekend? | 51 | 041 @ 1 | 1 |
| `32260d93` | Can you recommend a show or movie for me to watch tonight? | 46 | 038 @ 3 | 3 |
| `195a1a1b` | Can you suggest some activities that I can do in the evening? | 46 | 046 @ 3 | 3 |
| `afdc33df` | My kitchen's becoming a bit of a mess again. Any tips for keeping it clean? | 46 | 009 @ 2 | 2 |
| `caf03d32` | I've been struggling with my slow cooker recipes. Any advice on getting better results? | 51 | 051 @ 1 | 1 |
| `54026fce` | I've been thinking about ways to stay connected with my colleagues. Any suggestions? | 49 | 027 @ 1 | 1 |
| `06f04340` | What should I serve for dinner this weekend with my homegrown ingredients? | 55 | 017 @ 15 | 15 |
| `6b7dfb22` | I've been feeling a bit stuck with my paintings lately. Do you have any ideas on how I can find new inspiration? | 45 | 010 @ 3 | 3 |
| `1a1907b4` | I've been thinking about making a cocktail for an upcoming get-together, but I'm not sure which one to choose. Any suggestions? | 48 | 006 @ 3 | 3 |
| `09d032c9` | I've been having trouble with the battery life on my phone lately. Any tips? | 43 | 029 @ 17 | 17 |
| `38146c39` | I've been feeling like my chocolate chip cookies need something extra. Any advice? | 46 | 031 @ 3 | 3 |
| `d24813b1` | I'm thinking of inviting my colleagues over for a small gathering. Any tips on what to bake? | 44 | 038 @ 2 | 2 |
| `57f827a0` | I was thinking about rearranging the furniture in my bedroom this weekend. Any tips? | 51 | 035 @ 13 | 13 |
| `95228167` | I'm getting excited about my visit to the music store this weekend. Any tips on what to look for in a new guitar? | 49 | 028 @ 26 | 26 |
| `505af2f5` | I was thinking of trying a new coffee creamer recipe. Any recommendations? | 53 | 009 @ 3 | 3 |
| `75f70248` | I've been sneezing quite a bit lately. Do you think it might be my living room? | 42 | 026 @ 1 | 1 |
| `d6233ab6` | I've been feeling nostalgic lately. Do you think it would be a good idea to attend my high school reunion? | 44 | 013 @ 17 | 17 |
| `1da05512` | I'm trying to decide whether to buy a NAS device now or wait. What do you think? | 47 | 039 @ 3 | 3 |
| `fca70973` | I am planning another theme park weekend; do you have any suggestions? | 45 | 045 @ 4 | 4 |
| `b6025781` | I'm planning my meal prep next week, any suggestions for new recipes? | 47 | 020 @ 1 | 1 |
| `a89d7624` | I'm planning a trip to Denver soon. Any suggestions on what to do there? | 49 | 035 @ 5 | 5 |
| `b0479f84` | I've got some free time tonight, any documentary recommendations? | 48 | 039 @ 28 | 28 |
| `1d4e3b97` | I noticed my bike seems to be performing even better during my Sunday group rides. Could there be a reason for this? | 45 | 041 @ 4 | 4 |
| `07b6f563` | Can you suggest some useful accessories for my phone? | 52 | 041 @ 5 | 5 |
| `1c0ddc50` | Can you suggest some activities I can do during my commute to work? | 51 | 035 @ 30 | 30 |
| `0a34ad58` | I’m a bit anxious about getting around Tokyo. Do you have any helpful tips? | 42 | 014 @ 2 | 2 |
| `d3ab962e` | What is the total distance of the hikes I did on two consecutive weekends? | 49 | 038 @ 2, 009 @ 5 | 2 |
| `2311e44b` | How many pages do I have left to read in 'The Nightingale'? | 50 | 046 @ 1, 038 @ 2 | 1 |
| `cc06de0d` | For my daily commute, how much more expensive was the taxi ride compared to the train fare? | 42 | 033 @ 1, 020 @ 2 | 1 |
| `a11281a2` | What was the approximate increase in Instagram followers I experienced in two weeks? | 50 | 038 @ 1, 024 @ 2 | 1 |
| `4f54b7c9` | How many antique items did I inherit or acquire from my family members? | 45 | 022 @ 1, 043 @ 2 | 1 |
| `85fa3a3f` | What is the total cost of the new food bowl, measuring cup, dental chews, and flea and tick collar I got for Max? | 47 | 008 @ 1, 031 @ 2 | 1 |
| `9aaed6a3` | How much cashback did I earn at SaveMart last Thursday? | 51 | 011 @ 2, 016 @ 3 | 2 |
| `1f2b8d4f` | What is the difference in price between my luxury boots and the similar pair found at the budget store? | 51 | 013 @ 1, 012 @ 2 | 1 |
| `e6041065` | What percentage of packed shoes did I wear on my last trip? | 45 | 004 @ 1, 038 @ 2 | 1 |
| `51c32626` | When did I submit my research paper on sentiment analysis? | 51 | 010 @ 4, 048 @ 9 | 4 |
| `d905b33f` | What percentage discount did I get on the book from my favorite author? | 48 | 019 @ 1, 034 @ 2 | 1 |
| `7405e8b1` | Did I receive a higher percentage discount on my first order from HelloFresh, compared to my first UberEats order? | 48 | 031 @ 1, 011 @ 2 | 1 |
| `f35224e0` | What is the total number of episodes I've listened to from 'How I Built This' and 'My Favorite Murder'? | 53 | 046 @ 1, 033 @ 2 | 1 |
| `6456829e` | How many plants did I initially plant for tomatoes and cucumbers? | 47 | 042 @ 1, 039 @ 7 | 1 |
| `a4996e51` | How many hours do I work in a typical week during peak campaign seasons? | 48 | 044 @ 1, 020 @ 2 | 1 |
| `3c1045c8` | How much older am I than the average age of employees in my department? | 52 | 025 @ 1, 027 @ 26 | 1 |
| `60036106` | What was the total number of people reached by my Facebook ad campaign and Instagram influencer collaboration? | 44 | 040 @ 1, 039 @ 2 | 1 |
| `681a1674` | How many Marvel movies did I re-watch? | 49 | 007 @ 1, 035 @ 4 | 1 |
| `e25c3b8d` | How much did I save on the designer handbag at TK Maxx? | 48 | 020 @ 1, 012 @ 2 | 1 |
| `4adc0475` | What is the total number of goals and assists I have in the recreational indoor soccer league? | 45 | 038 @ 1, 028 @ 3 | 1 |
| `4bc144e2` | How much did I spend on car wash and parking ticket? | 48 | 006 @ 1, 041 @ 2 | 1 |
| `ef66a6e5` | How many sports have I played competitively in the past? | 45 | 029 @ 2, 027 @ 3 | 2 |
| `5025383b` | What are the two hobbies that led me to join online communities? | 46 | 046 @ 3, 042 @ 6 | 3 |
| `a1cc6108` | How old was I when Alex was born? | 43 | 021 @ 1, 010 @ 2 | 1 |
| `9ee3ecd6` | How many points do I need to earn to redeem a free skincare product at Sephora? | 50 | 046 @ 1, 008 @ 2 | 1 |
| `3fdac837` | What is the total number of days I spent in Japan and Chicago? | 44 | 039 @ 4, 017 @ 7 | 4 |
| `91b15a6e` | What is the minimum amount I could get if I sold the vintage diamond necklace and the antique vanity? | 49 | 015 @ 1, 029 @ 2 | 1 |
| `77eafa52` | How much more did I have to pay for the trip after the initial quote? | 51 | 002 @ 1, 035 @ 2 | 1 |
| `8979f9ec` | What is the total number of lunch meals I got from the chicken fajitas and lentil soup? | 43 | 030 @ 1, 021 @ 3 | 1 |
| `0100672e` | How much did I spend on each coffee mug for my coworkers? | 49 | 037 @ 1, 046 @ 2 | 1 |
| `a96c20ee` | At which university did I present a poster on my thesis research? | 51 | 009 @ 1, 013 @ 13 | 1 |
| `92a0aa75` | How long have I been working in my current role? | 42 | 030 @ 6, 034 @ 10 | 6 |
| `3fe836c9` | How much more was the pre-approval amount than the final sale price of the house? | 45 | 041 @ 1, 017 @ 2 | 1 |
| `1c549ce4` | What is the total cost of the car cover and detailing spray I purchased? | 45 | 022 @ 1, 034 @ 2 | 1 |
| `6c49646a` | What is the total distance I covered in my four road trips? | 43 | 018 @ 3, 029 @ 4 | 3 |
| `1192316e` | What is the total time it takes I to get ready and commute to work? | 42 | 012 @ 1, 004 @ 5 | 1 |
| `0ea62687` | How much more miles per gallon was my car getting a few months ago compared to now? | 43 | 001 @ 1, 025 @ 2 | 1 |
| `67e0d0f2` | What is the total number of online courses I've completed? | 52 | 007 @ 2, 038 @ 4 | 2 |
| `bb7c3b45` | How much did I save on the Jimmy Choo heels? | 47 | 015 @ 1, 043 @ 3 | 1 |
| `ba358f49` | How many years will I be when my friend Rachel gets married? | 41 | 008 @ 4, 029 @ 7 | 4 |
| `61f8c8f8` | How much faster did I finish the 5K run compared to my previous year's time? | 48 | 032 @ 1, 024 @ 2 | 1 |
| `60159905` | How many dinner parties have I attended in the past month? | 44 | 005 @ 12, 009 @ 22 | 12 |
| `ef9cf60a` | How much did I spend on gifts for my sister? | 54 | 052 @ 1, 014 @ 2 | 1 |
| `73d42213` | What time did I reach the clinic on Monday? | 49 | 045 @ 1, 006 @ 4 | 1 |
| `bc149d6b` | What is the total weight of the new feed I purchased in the past two months? | 46 | 010 @ 1, 011 @ 4 | 1 |
| `099778bb` | What percentage of leadership positions do women hold in the my company? | 46 | 043 @ 1, 007 @ 2 | 1 |
| `09ba9854` | How much will I save by taking the train from the airport to my hotel instead of a taxi? | 44 | 029 @ 1, 014 @ 2 | 1 |
| `d6062bb9` | What is the total number of views on my most popular videos on YouTube and TikTok? | 50 | 020 @ 1, 015 @ 2 | 1 |
| `c18a7dc8` | How many years older am I than when I graduated from college? | 49 | 035 @ 2, 027 @ 3 | 2 |
| `55241a1f` | What is the total number of comments on my recent Facebook Live session and my most popular YouTube video? | 49 | 023 @ 1, 018 @ 2 | 1 |
| `a08a253f` | How many days a week do I attend fitness classes? | 53 | 037 @ 1, 029 @ 2 | 1 |
| `f0e564bc` | What is the total amount I spent on the designer handbag and high-end skincare products? | 50 | 035 @ 1, 012 @ 2 | 1 |
| `078150f1` | How much more money did I raise than my initial goal in the charity cycling event? | 46 | 001 @ 1, 035 @ 3 | 1 |
| `8cf4d046` | What is the average GPA of my undergraduate and graduate studies? | 45 | 044 @ 1, 016 @ 2 | 1 |
| `a346bb18` | How many minutes did I exceed my target time by in the marathon? | 49 | 002 @ 3, 024 @ 9 | 3 |
| `37f165cf` | What was the page count of the two novels I finished in January and March? | 45 | 010 @ 1, 034 @ 3 | 1 |
| `8e91e7d9` | What is the total number of siblings I have? | 47 | 019 @ 3, 023 @ 14 | 3 |
| `87f22b4a` | How much have I made from selling eggs this month? | 47 | 013 @ 1, 035 @ 9 | 1 |
| `e56a43b9` | How much discount will I get on my next purchase at FreshMart? | 45 | 032 @ 1, 013 @ 2 | 1 |
| `efc3f7c2` | How much earlier do I wake up on Fridays compared to other weekdays? | 48 | 022 @ 1, 044 @ 2 | 1 |
| `21d02d0d` | How many fun runs did I miss in March due to work commitments? | 47 | 004 @ 1, 031 @ 3 | 1 |
| `2311e44b_abs` | How many pages do I have left to read in 'Sapiens'? | 49 | Abstention | — |
| `6456829e_abs` | How many plants did I initially plant for tomatoes and chili peppers? | 53 | Abstention | — |
| `e5ba910e_abs` | What is the total cost of my recently purchased headphones and the iPad? | 48 | Abstention | — |
| `ba358f49_abs` | How old will Rachel be when I get married? | 48 | Abstention | — |
| `09ba9854_abs` | How much will I save by taking the bus from the airport to my hotel instead of a taxi? | 50 | Abstention | — |
| `gpt4_59149c77` | How many days passed between my visit to the Museum of Modern Art (MoMA) and the 'Ancient Civilizations' exhibit at the Metropolitan Museum of Art? | 48 | 028 @ 1, 005 @ 2 | 1 |
| `gpt4_f49edff3` | Which three events happened in the order from first to last: the day I helped my friend prepare the nursery, the day I helped my cousin pick out stuff for her baby shower, and the day I ordered a customized phone case for my friend's birthday? | 47 | 020 @ 1, 044 @ 5, 041 @ 10 | 1 |
| `71017276` | How many weeks ago did I meet up with my aunt and receive the crystal chandelier? | 49 | 045 @ 1 | 1 |
| `b46e15ed` | How many months have passed since I participated in two charity events in a row, on consecutive days? | 46 | 046 @ 1, 028 @ 4, 045 @ 16, 007 @ 31 | 1 |
| `gpt4_fa19884c` | How many days passed between the day I started playing along to my favorite songs on my old keyboard and the day I discovered a bluegrass band? | 46 | 018 @ 1, 037 @ 8 | 1 |
| `0bc8ad92` | How many months have passed since I last visited a museum with a friend? | 49 | 010 @ 1, 012 @ 31, 028 @ 32 | 1 |
| `af082822` | How many weeks ago did I attend the friends and family sale at Nordstrom? | 43 | 010 @ 6 | 6 |
| `gpt4_4929293a` | Which event happened first, my cousin's wedding or Michael's engagement party? | 44 | 028 @ 1, 017 @ 2 | 1 |
| `gpt4_b5700ca9` | How many days ago did I attend the Maundy Thursday service at the Episcopal Church? | 52 | 024 @ 1 | 1 |
| `9a707b81` | How many days ago did I attend a baking class at a local culinary school when I made my friend's birthday cake? | 54 | 047 @ 10, 019 @ 12 | 10 |
| `gpt4_1d4ab0c9` | How many days passed between the day I started watering my herb garden and the day I harvested my first batch of fresh herbs? | 53 | 014 @ 1, 031 @ 2 | 1 |
| `gpt4_e072b769` | How many weeks ago did I start using the cashback app 'Ibotta'? | 45 | 020 @ 1 | 1 |
| `gpt4_7f6b06db` | What is the order of the three trips I took in the past three months, from earliest to latest? | 52 | 040 @ 18, 045 @ 24, 031 @ 26 | 18 |
| `gpt4_8279ba02` | How many days ago did I buy a smoker? | 47 | 012 @ 18 | 18 |
| `gpt4_18c2b244` | What is the order of the three events: 'I signed up for the rewards program at ShopRite', 'I used a Buy One Get One Free coupon on Luvs diapers at Walmart', and 'I redeemed $12 cashback for a $10 Amazon gift card from Ibotta'? | 44 | 037 @ 1, 026 @ 2, 038 @ 3 | 1 |
| `gpt4_a1b77f9c` | How many weeks in total do I spent on reading 'The Nightingale' and listening to 'Sapiens: A Brief History of Humankind' and 'The Power'? | 49 | 036 @ 1, 042 @ 2, 027 @ 3, 029 @ 4, 041 @ 7, 039 @ 8 | 1 |
| `gpt4_1916e0ea` | How many days passed between the day I cancelled my FarmFresh subscription and the day I did my online grocery shopping from Instacart? | 56 | 018 @ 1, 005 @ 3 | 1 |
| `gpt4_7a0daae1` | How many weeks passed between the day I bought my new tennis racket and the day I received it? | 61 | 010 @ 1, 013 @ 3 | 1 |
| `gpt4_468eb063` | How many days ago did I meet Emma? | 44 | 011 @ 12 | 12 |
| `gpt4_7abb270c` | What is the order of the six museums I visited from earliest to latest? | 48 | 045 @ 3, 007 @ 7, 010 @ 20, 033 @ 27, 015 @ 34, 020 @ 40 | 3 |
| `gpt4_1e4a8aeb` | How many days passed between the day I attended the gardening workshop and the day I planted the tomato saplings? | 48 | 003 @ 2, 041 @ 4 | 2 |
| `gpt4_4fc4f797` | How many days passed between the day I received feedback about my car's suspension and the day I tested my new suspension setup? | 45 | 036 @ 1, 022 @ 2 | 1 |
| `4dfccbf7` | How many days had passed since I started taking ukulele lessons when I decided to take my acoustic guitar to the guitar tech for servicing? | 47 | 036 @ 1, 039 @ 2 | 1 |
| `gpt4_61e13b3c` | How many weeks passed between the time I sold homemade baked goods at the Farmers' Market for the last time and the time I participated in the Spring Fling Market? | 48 | 032 @ 1, 045 @ 2 | 1 |
| `gpt4_45189cb4` | What is the order of the sports events I watched in January? | 45 | 002 @ 5, 004 @ 7, 005 @ 21 | 5 |
| `2ebe6c90` | How many days did it take me to finish 'The Nightingale' by Kristin Hannah? | 43 | 020 @ 1, 017 @ 2 | 1 |
| `gpt4_e061b84f` | What is the order of the three sports events I participated in during the past month, from earliest to latest? | 46 | 030 @ 9, 021 @ 17, 023 @ 22 | 9 |
| `370a8ff4` | How many weeks had passed since I recovered from the flu when I went on my 10th jog outdoors? | 46 | 019 @ 1, 040 @ 2 | 1 |
| `gpt4_d6585ce8` | What is the order of the concerts and musical events I attended in the past two months, starting from the earliest? | 50 | 050 @ 1, 024 @ 2, 027 @ 3, 019 @ 5, 003 @ 14 | 1 |
| `gpt4_4ef30696` | How many days passed between the day I finished reading 'The Nightingale' and the day I started reading 'The Hitchhiker's Guide to the Galaxy'? | 49 | 040 @ 1, 003 @ 3 | 1 |
| `gpt4_ec93e27f` | Which mode of transport did I use most recently, a bus or a train? | 47 | 027 @ 1, 011 @ 3 | 1 |
| `6e984301` | How many weeks have I been taking sculpting classes when I invested in my own set of sculpting tools? | 50 | 041 @ 6, 045 @ 24 | 6 |
| `8077ef71` | How many days ago did I attend a networking event? | 47 | 014 @ 1 | 1 |
| `gpt4_f420262c` | What is the order of airlines I flew with from earliest to latest before today? | 47 | 045 @ 1, 039 @ 2, 030 @ 3, 020 @ 4, 044 @ 8 | 1 |
| `gpt4_8e165409` | How many days passed between the day I repotted the previous spider plant and the day I gave my neighbor, Mrs. Johnson, a few cuttings from my spider plant? | 47 | 031 @ 1, 004 @ 2 | 1 |
| `gpt4_74aed68e` | How many days passed between the day I replaced my spark plugs and the day I participated in the Turbocharged Tuesdays auto racking event? | 45 | 033 @ 1, 003 @ 5 | 1 |
| `bcbe585f` | How many weeks ago did I attend a bird watching workshop at the local Audubon society? | 48 | 021 @ 1 | 1 |
| `gpt4_21adecb5` | How many months passed between the completion of my undergraduate degree and the submission of my master's thesis? | 52 | 038 @ 13, 025 @ 28 | 13 |
| `5e1b23de` | How many months ago did I attend the photography workshop? | 45 | 015 @ 39 | 39 |
| `gpt4_98f46fc6` | Which event did I participate in first, the charity gala or the charity bake sale? | 49 | 014 @ 1, 007 @ 2 | 1 |
| `gpt4_af6db32f` | How many days ago did I watch the Super Bowl? | 42 | 038 @ 1 | 1 |
| `eac54adc` | How many days ago did I launch my website when I signed a contract with my first client? | 46 | 028 @ 1, 001 @ 7 | 1 |
| `gpt4_7ddcf75f` | How many days ago did I go on a whitewater rafting trip in the Oregon mountains? | 47 | 014 @ 1 | 1 |
| `gpt4_a2d1d1f6` | How many days ago did I harvest my first batch of fresh herbs from the herb garden kit? | 44 | 014 @ 1 | 1 |
| `gpt4_85da3956` | How many weeks ago did I attend the 'Summer Nights' festival at Universal Studios Hollywood? | 53 | 024 @ 1 | 1 |
| `gpt4_b0863698` | How many days ago did I participate in the 5K charity run? | 42 | 038 @ 2 | 2 |
| `gpt4_68e94287` | Which event happened first, my participation in the #PlankChallenge or my post about vegan chili recipe? | 50 | 022 @ 1, 014 @ 6 | 1 |
| `gpt4_e414231e` | How many days passed between the day I fixed my mountain bike and the day I decided to upgrade my road bike's pedals? | 46 | 002 @ 1, 025 @ 3 | 1 |
| `gpt4_7ca326fa` | Who graduated first, second and third among Emma, Rachel and Alex? | 54 | 053 @ 1, 015 @ 3, 021 @ 4 | 1 |
| `gpt4_7bc6cf22` | How many days ago did I read the March 15th issue of The New Yorker? | 48 | 006 @ 1 | 1 |
| `2ebe6c92` | Which book did I finish a week ago? | 48 | 044 @ 10, 008 @ 18 | 10 |
| `gpt4_e061b84g` | I mentioned participating in a sports event two weeks ago. What was the event? | 58 | 012 @ 9, 039 @ 13, 033 @ 39 | 9 |
| `71017277` | I received a piece of jewelry last Saturday from whom? | 51 | 037 @ 6 | 6 |
| `b46e15ee` | What charity event did I participate in a month ago? | 42 | 029 @ 1, 011 @ 6, 023 @ 26, 002 @ 32 | 1 |
| `gpt4_d6585ce9` | Who did I go with to the music event last Saturday? | 42 | 011 @ 2, 008 @ 3, 017 @ 5, 012 @ 10, 001 @ 12 | 2 |
| `gpt4_1e4a8aec` | What gardening-related activity did I do two weeks ago? | 50 | 029 @ 24, 045 @ 30 | 24 |
| `gpt4_f420262d` | What was the airline that I flied with on Valentine's day? | 43 | 030 @ 1, 016 @ 2, 039 @ 4, 021 @ 5, 035 @ 6 | 1 |
| `gpt4_59149c78` | I mentioned that I participated in an art-related event two weeks ago. Where was that event held at? | 51 | 003 @ 14, 030 @ 25 | 14 |
| `gpt4_e414231f` | Which bike did I fixed or serviced the past weekend? | 46 | 035 @ 2, 034 @ 3 | 2 |
| `gpt4_4929293b` | What was the the life event of one of my relatives that I participated in a week ago? | 49 | 046 @ 1, 031 @ 5 | 1 |
| `gpt4_468eb064` | Who did I meet with during the lunch last Tuesday? | 48 | 015 @ 15 | 15 |
| `9a707b82` | I mentioned cooking something for my friend a couple of days ago. What was it? | 53 | 013 @ 9, 012 @ 12 | 9 |
| `eac54add` | What was the significant buisiness milestone I mentioned four weeks ago? | 43 | 036 @ 9, 010 @ 11 | 9 |
| `4dfccbf8` | What did I do with Rachel on the Wednesday two months ago? | 43 | 039 @ 21, 042 @ 27 | 21 |
| `0bc8ad93` | I mentioned visiting a museum two months ago. Did I visit with a friend or not? | 47 | 009 @ 1, 021 @ 18, 012 @ 19 | 1 |
| `6e984302` | I mentioned an investment for a competition four weeks ago? What did I buy? | 43 | 018 @ 17, 041 @ 31 | 17 |
| `gpt4_8279ba03` | What kitchen appliance did I buy 10 days ago? | 43 | 034 @ 25 | 25 |
| `gpt4_b5700ca0` | Where did I attend the religious activity last week? | 50 | 034 @ 4 | 4 |
| `gpt4_68e94288` | What was the social media activity I participated 5 days ago? | 44 | 035 @ 4, 032 @ 18 | 4 |
| `gpt4_2655b836` | What was the first issue I had with my new car after its first service? | 45 | 013 @ 4, 012 @ 7, 018 @ 8 | 4 |
| `gpt4_2487a7cb` | Which event did I attend first, the 'Effective Time Management' workshop or the 'Data Analysis using Python' webinar? | 47 | 021 @ 1, 041 @ 2 | 1 |
| `gpt4_76048e76` | Which vehicle did I take care of first in February, the bike or the car? | 44 | 019 @ 1, 021 @ 2 | 1 |
| `gpt4_2312f94c` | Which device did I got first, the Samsung Galaxy S22 or the Dell XPS 13? | 45 | 008 @ 1, 020 @ 2 | 1 |
| `0bb5a684` | How many days before the team meeting I was preparing for did I attend the workshop on 'Effective Communication in the Workplace'? | 42 | 006 @ 2, 020 @ 3 | 2 |
| `08f4fc43` | How many days had passed between the Sunday mass at St. Mary's Church and the Ash Wednesday service at the cathedral? | 47 | 024 @ 1, 028 @ 4 | 1 |
| `2c63a862` | How many days did it take for me to find a house I loved after starting to work with Rachel? | 54 | 042 @ 1, 032 @ 2 | 1 |
| `gpt4_385a5000` | Which seeds were started first, the tomatoes or the marigolds? | 51 | 011 @ 1, 048 @ 3 | 1 |
| `2a1811e2` | How many days had passed between the Hindu festival of Holi and the Sunday mass at St. Mary's Church? | 46 | 018 @ 1, 026 @ 2 | 1 |
| `bbf86515` | How many days before the 'Rack Fest' did I participate in the 'Turbocharged Tuesdays' event? | 45 | 034 @ 1, 029 @ 2 | 1 |
| `gpt4_5dcc0aab` | Which pair of shoes did I clean last month? | 50 | 019 @ 3, 026 @ 5, 002 @ 7, 038 @ 9, 008 @ 20 | 3 |
| `gpt4_0b2f1d21` | Which event happened first, the purchase of the coffee maker or the malfunction of the stand mixer? | 53 | 013 @ 3, 042 @ 11 | 3 |
| `f0853d11` | How many days had passed between the 'Walk for Hunger' event and the 'Coastal Cleanup' event? | 46 | 023 @ 1, 019 @ 2 | 1 |
| `gpt4_6ed717ea` | Which item did I purchase first, the dog bed for Max or the training pads for Luna? | 46 | 021 @ 1, 015 @ 2 | 1 |
| `gpt4_70e84552` | Which task did I complete first, fixing the fence or trimming the goats' hooves? | 48 | 041 @ 1, 011 @ 2 | 1 |
| `a3838d2b` | How many charity events did I participate in before the 'Run for the Cure' event? | 47 | 013 @ 1, 025 @ 2, 038 @ 3, 036 @ 4, 031 @ 5, 034 @ 6 | 1 |
| `gpt4_93159ced` | How long have I been working before I started my current job at NovaTech? | 42 | 001 @ 1, 024 @ 2 | 1 |
| `gpt4_2d58bcd6` | Which book did I finish reading first, 'The Hate U Give' or 'The Nightingale'? | 46 | 005 @ 1, 044 @ 2 | 1 |
| `gpt4_65aabe59` | Which device did I set up first, the smart thermostat or the mesh network system? | 42 | 037 @ 2, 020 @ 3 | 2 |
| `982b5123` | How many months ago did I book the Airbnb in San Francisco? | 47 | 035 @ 1, 026 @ 3 | 1 |
| `b9cfe692` | How long did I take to finish 'The Seven Husbands of Evelyn Hugo' and 'The Nightingale' combined? | 48 | 012 @ 1, 010 @ 2, 026 @ 3 | 1 |
| `gpt4_4edbafa2` | What was the date on which I attended the first BBQ event in June? | 41 | 041 @ 5, 033 @ 28 | 5 |
| `c8090214` | How many days before I bought the iPhone 13 Pro did I attend the Holiday Market? | 47 | 028 @ 1, 015 @ 5 | 1 |
| `gpt4_483dd43c` | Which show did I start watching first, 'The Crown' or 'Game of Thrones'? | 52 | 040 @ 1, 020 @ 2 | 1 |
| `e4e14d04` | How long had I been a member of 'Book Lovers Unite' when I attended the meetup? | 45 | 041 @ 1, 012 @ 2 | 1 |
| `c9f37c46` | How long had I been watching stand-up comedy specials regularly when I attended the open mic night at the local comedy club? | 50 | 005 @ 1, 035 @ 3 | 1 |
| `gpt4_2c50253f` | What time do I wake up on Tuesdays and Thursdays? | 56 | 041 @ 1, 010 @ 4 | 1 |
| `dcfa8644` | How many days had passed since I bought my Adidas running shoes when I realized one of the shoelaces on my old Converse sneakers had broken? | 46 | 016 @ 1, 036 @ 2 | 1 |
| `gpt4_b4a80587` | Which event happened first, the road trip to the coast or the arrival of the new prime lens? | 47 | 026 @ 15, 012 @ 21 | 15 |
| `gpt4_9a159967` | Which airline did I fly with the most in March and April? | 46 | 023 @ 1, 029 @ 2, 007 @ 4 | 1 |
| `cc6d1ec1` | How long had I been bird watching when I attended the bird watching workshop? | 46 | 037 @ 1, 046 @ 2 | 1 |
| `gpt4_8c8961ae` | Which trip did I take first, the one to Europe with family or the solo trip to Thailand? | 50 | 006 @ 1, 020 @ 3 | 1 |
| `gpt4_d9af6064` | Which device did I set up first, the smart thermostat or the new router? | 51 | 042 @ 1, 040 @ 2 | 1 |
| `gpt4_7de946e7` | Which health issue did I deal with first, the persistent cough or the skin tag removal? | 49 | 040 @ 1, 028 @ 2 | 1 |
| `d01c6aa8` | How old was I when I moved to the United States? | 42 | 004 @ 2, 024 @ 3 | 2 |
| `993da5e2` | How long had I been using the new area rug when I rearranged my living room furniture? | 49 | 042 @ 1, 028 @ 3 | 1 |
| `a3045048` | How many days before my best friend's birthday party did I order her gift? | 53 | 034 @ 2, 025 @ 8 | 2 |
| `gpt4_d31cdae3` | Which trip did the narrator take first, the solo trip to Europe or the family road trip across the American Southwest? | 50 | 029 @ 1, 021 @ 2 | 1 |
| `gpt4_cd90e484` | How long did I use my new binoculars before I saw the American goldfinches returning to the area? | 52 | 039 @ 1, 034 @ 2 | 1 |
| `gpt4_88806d6e` | Who did I meet first, Mark and Sarah or Tom? | 49 | 042 @ 1, 010 @ 2 | 1 |
| `gpt4_4cd9eba1` | How many weeks have I been accepted into the exchange program when I started attending the pre-departure orientation sessions? | 45 | 022 @ 1, 013 @ 2 | 1 |
| `gpt4_93f6379c` | Which group did I join first, 'Page Turners' or 'Marketing Professionals'? | 42 | 004 @ 1, 015 @ 2, 037 @ 4 | 1 |
| `b29f3365` | How long had I been taking guitar lessons when I bought the new guitar amp? | 50 | 030 @ 1, 017 @ 2 | 1 |
| `gpt4_2f56ae70` | Which streaming service did I start using most recently? | 45 | 028 @ 4, 036 @ 18, 025 @ 19 | 4 |
| `6613b389` | How many months before my anniversary did Rachel get engaged? | 41 | 013 @ 1, 003 @ 2, 027 @ 6 | 1 |
| `gpt4_78cf46a3` | Which event happened first, the narrator losing their phone charger or the narrator receiving their new phone case? | 49 | 035 @ 1, 045 @ 3 | 1 |
| `gpt4_0a05b494` | Who did I meet first, the woman selling jam at the farmer's market or the tourist from Australia? | 45 | 008 @ 1, 037 @ 2 | 1 |
| `gpt4_1a1dc16d` | Which event happened first, the meeting with Rachel or the pride parade? | 46 | 041 @ 2, 033 @ 6 | 2 |
| `gpt4_2f584639` | Which gift did I buy first, the necklace for my sister or the photo album for my mom? | 45 | 019 @ 1, 010 @ 2 | 1 |
| `gpt4_213fd887` | Which event did I participate in first, the volleyball league or the charity 5K run to raise money for a local children's hospital? | 45 | 008 @ 1, 017 @ 4 | 1 |
| `gpt4_c27434e8` | Which project did I start first, the Ferrari model or the Japanese Zero fighter plane model? | 51 | 028 @ 1, 019 @ 2 | 1 |
| `8c18457d` | How many days had passed between the day I bought a gift for my brother's graduation ceremony and the day I bought a birthday gift for my best friend? | 41 | 010 @ 1, 031 @ 4 | 1 |
| `gpt4_70e84552_abs` | Which task did I complete first, fixing the fence or purchasing three cows from Peter? | 50 | Abstention | — |
| `gpt4_93159ced_abs` | How long have I been working before I started my current job at Google? | 44 | Abstention | — |
| `982b5123_abs` | When did I book the Airbnb in Sacramento? | 44 | Abstention | — |
| `c8090214_abs` | How many days before I bought my iPad did I attend the Holiday Market? | 53 | Abstention | — |
| `gpt4_c27434e8_abs` | Which project did I start first, the Ferrari model or the Porsche 991 Turbo S model? | 47 | Abstention | — |
| `gpt4_fe651585_abs` | Who became a parent first, Tom or Alex? | 49 | Abstention | — |
| `6aeb4375` | How many Korean restaurants have I tried in my city? | 47 | 047 @ 1, 036 @ 2 | 1 |
| `830ce83f` | Where did Rachel move to after her recent relocation? | 47 | 032 @ 9, 045 @ 15 | 9 |
| `852ce960` | What was the amount I was pre-approved for when I got my mortgage from Wells Fargo? | 39 | 003 @ 1, 037 @ 2 | 1 |
| `945e3d21` | How often do I attend yoga classes to help with my anxiety? | 48 | 004 @ 1, 020 @ 3 | 1 |
| `d7c942c3` | Is my mom using the same grocery list method as me? | 49 | 002 @ 5, 037 @ 11 | 5 |
| `71315a70` | How many hours have I spent on my abstract ocean sculpture? | 53 | 030 @ 7, 004 @ 20 | 7 |
| `89941a93` | How many bikes do I currently own? | 51 | 030 @ 4, 007 @ 11 | 4 |
| `ce6d2d27` | What day of the week do I take a cocktail-making class? | 51 | 018 @ 5, 002 @ 10 | 5 |
| `9ea5eabc` | Where did I go on my most recent family trip? | 53 | 007 @ 9, 046 @ 12 | 9 |
| `07741c44` | Where do I initially keep my old sneakers? | 50 | 031 @ 1, 008 @ 2 | 1 |
| `a1eacc2a` | How many short stories have I written since I started writing regularly? | 44 | 031 @ 1, 017 @ 4 | 1 |
| `184da446` | How many pages of 'A Short History of Nearly Everything' have I read so far? | 42 | 002 @ 1, 041 @ 2 | 1 |
| `031748ae` | How many engineers do I lead when I just started my new role as Senior Software Engineer? How many engineers do I lead now? | 46 | 001 @ 1, 007 @ 2 | 1 |
| `4d6b87c8` | How many titles are currently on my to-watch list? | 52 | 048 @ 1, 018 @ 10 | 1 |
| `0f05491a` | How many stars do I need to reach the gold level on my Starbucks Rewards app? | 45 | 005 @ 1, 044 @ 2 | 1 |
| `08e075c7` | How long have I been using my Fitbit Charge 3? | 45 | 041 @ 2, 005 @ 3 | 2 |
| `f9e8c073` | How many sessions of the bereavement support group did I attend? | 53 | 040 @ 1, 020 @ 3 | 1 |
| `41698283` | What type of camera lens did I purchase most recently? | 45 | 045 @ 8, 005 @ 12 | 8 |
| `2698e78f` | How often do I see my therapist, Dr. Smith? | 48 | 039 @ 1, 025 @ 3 | 1 |
| `b6019101` | How many MCU films did I watch in the last 3 months? | 49 | 046 @ 1, 042 @ 3 | 1 |
| `45dc21b6` | How many of Emma's recipes have I tried out? | 49 | 016 @ 5, 045 @ 11 | 5 |
| `5a4f22c0` | What company is Rachel, an old colleague from my previous company, currently working at? | 49 | 008 @ 1, 041 @ 2 | 1 |
| `6071bd76` | For the coffee-to-water ratio in my French press, did I switch to more water per tablespoon of coffee, or less? | 46 | 002 @ 1, 020 @ 2 | 1 |
| `e493bb7c` | Where is the painting 'Ethereal Dreams' by Emma Taylor currently hanging? | 51 | 031 @ 1, 009 @ 2 | 1 |
| `618f13b2` | How many times have I worn my new black Converse Chuck Taylor All Star sneakers? | 49 | 018 @ 1, 033 @ 2 | 1 |
| `72e3ee87` | How many episodes of the Science series have I completed on Crash Course? | 51 | 020 @ 1, 046 @ 2 | 1 |
| `c4ea545c` | Do I go to the gym more frequently than I did previously? | 46 | 008 @ 1, 030 @ 13 | 1 |
| `01493427` | How many new postcards have I added to my collection since I started collecting again? | 47 | 001 @ 1, 028 @ 2 | 1 |
| `6a27ffc2` | How many videos of Corey Schafer's Python programming series have I completed so far? | 51 | 044 @ 1, 020 @ 3 | 1 |
| `2133c1b5` | How long have I been living in my current apartment in Harajuku? | 51 | 024 @ 1, 035 @ 2 | 1 |
| `18bc8abd` | What brand of BBQ sauce am I currently obsessed with? | 44 | 044 @ 1, 018 @ 3 | 1 |
| `db467c8c` | How long have my parents been staying with me in the US? | 48 | 039 @ 1, 010 @ 2 | 1 |
| `7a87bd0c` | How long have I been sticking to my daily tidying routine? | 48 | 001 @ 1, 037 @ 3 | 1 |
| `e61a7584` | How long have I had my cat, Luna? | 50 | 017 @ 1, 032 @ 5 | 1 |
| `1cea1afa` | How many Instagram followers do I currently have? | 49 | 048 @ 1, 003 @ 2 | 1 |
| `ed4ddc30` | How many dozen eggs do we currently have stocked up in our refrigerator? | 46 | 002 @ 4, 041 @ 6 | 4 |
| `8fb83627` | How many issues of National Geographic have I finished reading? | 44 | 025 @ 1, 043 @ 12 | 1 |
| `b01defab` | Did I finish reading 'The Nightingale' by Kristin Hannah? | 50 | 047 @ 1, 003 @ 2 | 1 |
| `22d2cb42` | Where did I get my guitar serviced? | 48 | 011 @ 1, 025 @ 3 | 1 |
| `0e4e4c46` | What is my current highest score in Ticket to Ride? | 49 | 009 @ 1, 049 @ 3 | 1 |
| `4b24c848` | How many tops have I bought from H&M so far? | 51 | 008 @ 1, 047 @ 2 | 1 |
| `7e974930` | How much did I earn at the Downtown Farmers Market on my most recent visit? | 47 | 015 @ 1, 045 @ 2 | 1 |
| `603deb26` | How many times have I tried making a Negroni at home since my friend Emma showed me how to make it? | 48 | 047 @ 1, 002 @ 2 | 1 |
| `59524333` | What time do I usually go to the gym? | 44 | 041 @ 1, 007 @ 3 | 1 |
| `5831f84d` | How many Crash Course videos have I watched in the past few weeks? | 40 | 011 @ 1, 029 @ 2 | 1 |
| `eace081b` | Where am I planning to stay for my birthday trip to Hawaii? | 47 | 040 @ 1, 005 @ 10 | 1 |
| `affe2881` | How many different species of birds have I seen in my local park? | 44 | 017 @ 2, 025 @ 3 | 2 |
| `50635ada` | What was my previous frequent flyer status on United Airlines before I got the current status? | 48 | 020 @ 1, 043 @ 2 | 1 |
| `e66b632c` | What was my previous personal best time for the charity 5K run? | 47 | 046 @ 1, 005 @ 2 | 1 |
| `0ddfec37` | How many autographed baseballs have I added to my collection in the first three months of collection? | 50 | 033 @ 1, 019 @ 2 | 1 |
| `cc5ded98` | How much time do I dedicate to coding exercises each day? | 53 | 015 @ 1, 002 @ 2 | 1 |
| `dfde3500` | What day of the week did I meet with my previous language exchange tutor Juan? | 47 | 014 @ 1, 024 @ 11 | 1 |
| `69fee5aa` | How many pre-1920 American coins do I have in my collection? | 49 | 040 @ 1, 013 @ 2 | 1 |
| `cf22b7bf` | How much weight have I lost since I started going to the gym consistently? | 55 | 029 @ 1, 054 @ 2 | 1 |
| `a2f3aa27` | How many followers do I have on Instagram now? | 44 | 040 @ 1, 013 @ 2 | 1 |
| `c7dc5443` | What is my current record in the recreational volleyball league? | 46 | 008 @ 1, 044 @ 4 | 1 |
| `06db6396` | How many projects have I completed since starting painting classes? | 51 | 004 @ 4, 032 @ 13 | 4 |
| `3ba21379` | What type of vehicle model am I currently working on? | 44 | 008 @ 22, 009 @ 27 | 22 |
| `9bbe84a2` | What was my previous goal for my Apex Legends level before I updated my goal? | 48 | 015 @ 1, 006 @ 2 | 1 |
| `10e09553` | How many largemouth bass did I catch with Alex on the earlier fishing trip to Lake Michigan before the 7/22 trip? | 45 | 037 @ 1, 005 @ 2 | 1 |
| `dad224aa` | What time do I wake up on Saturday mornings? | 48 | 048 @ 3, 003 @ 4 | 3 |
| `ba61f0b9` | How many women are on the team led by my former manager Rachel? | 45 | 014 @ 1, 041 @ 2 | 1 |
| `c6853660` | Did I mostly recently increase or decrease the limit on the number of cups of coffee in the morning? | 46 | 003 @ 3, 014 @ 4 | 3 |
| `26bdc477` | How many trips have I taken my Canon EOS 80D camera on? | 48 | 022 @ 1, 041 @ 2 | 1 |
| `2133c1b5_abs` | How long have I been living in my current apartment in Shinjuku? | 50 | Abstention | — |
| `0ddfec37_abs` | How many autographed football have I added to my collection in the first three months of collection? | 45 | Abstention | — |
| `f685340e_abs` | How often do I play table tennis with my friends at the local park? | 43 | Abstention | — |
| `89941a94` | Before I purchased the gravel bike, do I have other bikes in addition to my mountain bike and my commuter bike? | 46 | 045 @ 1, 031 @ 2 | 1 |
| `07741c45` | Where do I currently keep my old sneakers? | 49 | 032 @ 3, 003 @ 4 | 3 |
| `7161e7e2` | I'm checking our previous chat about the shift rotation sheet for GM social media agents. Can you remind me what was the rotation for Admon on a Sunday? | 48 | 012 @ 1 | 1 |
| `c4f10528` | I'm planning to visit Bandung again and I was wondering if you could remind me of the name of that restaurant in Cihampelas Walk that serves a great Nasi Goreng? | 44 | 039 @ 2 | 2 |
| `89527b6b` | I'm going back to our previous conversation about the children's book on dinosaurs. Can you remind me what color was the scaly body of the Plesiosaur in the image? | 45 | 017 @ 18 | 18 |
| `e9327a54` | I'm planning to revisit Orlando. I was wondering if you could remind me of that unique dessert shop with the giant milkshakes we talked about last time? | 50 | 011 @ 4 | 4 |
| `4c36ccef` | Can you remind me of the name of the romantic Italian restaurant in Rome you recommended for dinner? | 49 | 047 @ 2 | 2 |
| `6ae235be` | I remember you told me about the refining processes at CITGO's three refineries earlier. Can you remind me what kind of processes are used at the Lake Charles Refinery? | 48 | 035 @ 1 | 1 |
| `7e00a6cb` | I'm planning my trip to Amsterdam again and I was wondering, what was the name of that hostel near the Red Light District that you recommended last time? | 62 | 036 @ 3 | 3 |
| `1903aded` | I think we discussed work from home jobs for seniors earlier. Can you remind me what was the 7th job in the list you provided? | 47 | 030 @ 46 | 46 |
| `ceb54acb` | In our previous chat, you suggested 'sexual compulsions' and a few other options for alternative terms for certain behaviors. Can you remind me what the other four options were? | 50 | 030 @ 46 | 46 |
| `f523d9fe` | I wanted to check back on our previous conversation about Netflix. I mentioned that I wanted to be able to access all seasons of old shows? Do you remember what show I used as an example, the one that only had the last season available? | 50 | 029 @ 9 | 9 |
| `0e5e2d1a` | I wanted to follow up on our previous conversation about binaural beats for anxiety and depression. Can you remind me how many subjects were in the study published in the journal Music and Medicine that found significant reductions in symptoms of depression, anxiety, and stress? | 46 | 024 @ 7 | 7 |
| `fea54f57` | I was thinking about our previous conversation about the Fifth Album, and I was wondering if you could remind me what song you said best exemplified the band's growth and development as artists? | 50 | 026 @ 1 | 1 |
| `cc539528` | I wanted to follow up on our previous conversation about front-end and back-end development. Can you remind me of the specific back-end programming languages you recommended I learn? | 48 | 035 @ 1 | 1 |
| `dc439ea3` | I was looking back at our previous conversation about Native American powwows and I was wondering, which traditional game did you say was often performed by skilled dancers at powwows? | 47 | 014 @ 1 | 1 |
| `18dcd5a5` | I'm going back to our previous chat about the Lost Temple of the Djinn one-shot. Can you remind me how many mummies the party will face in the temple? | 50 | 043 @ 14 | 14 |
| `488d3006` | I'm planning to go back to the Natural Park of Moncayo mountain in Aragón and I was wondering, what was the name of that hiking trail you recommended that takes you through the park's most stunning landscapes and offers panoramic views of the surrounding mountainside? | 47 | 045 @ 1 | 1 |
| `58470ed2` | I was going through our previous conversation about The Library of Babel, and I wanted to confirm - what did Borges say about the center and circumference of the Library? | 50 | 038 @ 1 | 1 |
| `8cf51dda` | I'm going back to our previous conversation about the grant aim page on molecular subtypes and endometrial cancer. Can you remind me what were the three objectives we outlined for the project? | 46 | 039 @ 25 | 25 |
| `1d4da289` | I was thinking about our previous conversation about data privacy and security. You mentioned that companies use two-factor authentication to enhance security. Can you remind me what kind of two-factor authentication methods you were referring to? | 55 | 017 @ 19 | 19 |
| `8464fc84` | I'm planning to visit the Vatican again and I was wondering if you could remind me of the name of that famous deli near the Vatican that serves the best cured meats and cheeses? | 45 | 027 @ 3 | 3 |
| `8aef76bc` | I'm going back to our previous conversation about DIY home decor projects using recycled materials. Can you remind me what sealant you recommended for the newspaper flower vase? | 48 | 001 @ 2 | 2 |
| `71a3fd6b` | I'm planning my trip to Speyer again and I wanted to confirm, what's the phone number of the Speyer tourism board that you provided me earlier? | 44 | 037 @ 5 | 5 |
| `2bf43736` | I was going through our previous chat and I wanted to clarify something about the prayer of beginners in Tanqueray's Spiritual Life treatise. Can you remind me which chapter of the second part discusses vocal prayer and meditation? | 44 | 041 @ 1 | 1 |
| `70b3e69b` | I was going through our previous conversation about the impact of the political climate in Catalonia on its literature and music. Can you remind me of the example you gave of a Spanish-Catalan singer-songwriter who supports unity between Catalonia and Spain? | 48 | 005 @ 1 | 1 |
| `8752c811` | I remember you provided a list of 100 prompt parameters that I can specify to influence your output. Can you remind me what was the 27th parameter on that list? | 56 | 014 @ 29 | 29 |
| `3249768e` | I'm looking back at our previous conversation about building a cocktail bar. You recommended five bottles to make the widest variety of gin-based cocktails. Can you remind me what the fifth bottle was? | 47 | 015 @ 28 | 28 |
| `1b9b7252` | I wanted to follow up on our previous conversation about mindfulness techniques. You mentioned some great resources for guided imagery exercises, can you remind me of the website that had free exercises like 'The Mountain Meditation' and 'The Body Scan Meditation'? | 46 | 024 @ 12 | 12 |
| `1568498a` | I'm looking back at our previous chess game and I was wondering, what was the move you made after 27. Kg2 Bd5+? | 47 | 005 @ 1 | 1 |
| `6222b6eb` | I was going through our previous conversation about atmospheric correction methods, and I wanted to confirm - you mentioned that 6S, MAJA, and Sen2Cor are all algorithms for atmospheric correction of remote sensing images. Can you remind me which one is implemented in the SIAC_GEE tool? | 46 | 031 @ 1 | 1 |
| `e8a79c70` | I was going through our previous conversation about making a classic French omelette, and I wanted to confirm - how many eggs did you say we need for the recipe? | 44 | 008 @ 5 | 5 |
| `d596882b` | I'm planning another trip to New York City and I was wondering if you could remind me of that vegan eatery you recommended last time, the one with multiple locations throughout the city? | 44 | 024 @ 2 | 2 |
| `e3fc4d6e` | I wanted to follow up on our previous conversation about the fusion breakthrough at Lawrence Livermore National Laboratory. Can you remind me who is the President's Chief Advisor for Science and Technology mentioned in the article? | 53 | 033 @ 15 | 15 |
| `51b23612` | I was going through our previous conversation about political propaganda and humor, and I was wondering if you could remind me of that Soviet cartoon you mentioned that mocked Western culture? | 47 | 041 @ 2 | 2 |
| `3e321797` | I wanted to follow up on our previous conversation about natural remedies for dark circles under the eyes. You mentioned applying tomato juice mixed with lemon juice, how long did you say I should leave it on for? | 50 | 040 @ 6 | 6 |
| `e982271f` | I was going through our previous chat. Can you remind me of the name of the last venue you recommended in the list of popular venues in Portland for indie music shows? | 54 | 035 @ 22 | 22 |
| `352ab8bd` | Can you remind me what was the average improvement in framerate when using the Hardware-Aware Modular Training (HAMT) agent in the 'To Adapt or Not to Adapt? Real-Time Adaptation for Semantic Segmentation' submission? | 49 | 011 @ 1 | 1 |
| `fca762bc` | I wanted to follow up on our previous conversation about language learning apps. You mentioned a few options, and I was wondering if you could remind me of the one that uses mnemonics to help learners memorize words and phrases? | 42 | 017 @ 30 | 30 |
| `7a8d0b71` | I'm looking back at our previous chat about the DHL Wellness Retreats campaign. Can you remind me how much was allocated for influencer marketing in the campaign plan? | 45 | 017 @ 1 | 1 |
| `a40e080f` | I was going through our previous conversation and I was wondering if you could remind me of the two companies you mentioned that prioritize employee safety and well-being like Triumvirate? | 48 | 031 @ 1 | 1 |
| `8b9d4367` | I wanted to follow up on our previous conversation about private sector businesses in Chaudhary. Can you remind me of the company that employs over 40,000 people in the rug-manufacturing industry? | 53 | 044 @ 1 | 1 |
| `5809eb10` | I'm looking back at our previous conversation about the Bajimaya v Reward Homes Pty Ltd case. Can you remind me what year the construction of the house began? | 52 | 052 @ 1 | 1 |
| `41275add` | I wanted to follow up on our previous conversation about YouTube videos for workplace posture. Can you remind me of the Mayo Clinic video you recommended? | 53 | 026 @ 46 | 46 |
| `4388e9dd` | I was going through our previous chat and I was wondering, what was Andy wearing in the script you wrote for the comedy movie scene? | 43 | 003 @ 1 | 1 |
| `4baee567` | I was looking back at our previous chat and I wanted to confirm, how many times did the Chiefs play the Jaguars at Arrowhead Stadium? | 49 | 038 @ 2 | 2 |
| `561fabcd` | I was thinking back to our previous conversation about the Radiation Amplified zombie, and I was wondering if you remembered what we finally decided to name it? | 49 | 047 @ 7 | 7 |
| `b759caee` | I was looking back at our previous conversation about buying unique engagement rings directly from designers. Can you remind me of the Instagram handle of the UK-based designer who works with unusual gemstones? | 53 | 036 @ 15 | 15 |
| `ac031881` | I'm trying to recall what the designation on my jumpsuit was that helped me find the file number in the records room? | 47 | 006 @ 1 | 1 |
| `28bcfaac` | I'm going back to our previous conversation about music theory. You mentioned some online resources for learning music theory. Can you remind me of the website you recommended for free lessons and exercises? | 50 | 004 @ 14 | 14 |
| `16c90bf4` | I'm looking back at our previous conversation about the Seco de Cordero recipe from Ancash. You mentioned using a light or medium-bodied beer, but I was wondering if you could remind me what type of beer you specifically recommended? | 55 | 042 @ 3 | 3 |
| `c8f1aeed` | I wanted to follow up on our previous conversation about fracking in the Marcellus Shale region. You mentioned that some states require fracking companies to monitor groundwater quality at nearby wells before drilling and for a certain period after drilling is complete. Can you remind me which state you mentioned as an example that has this requirement? | 50 | 008 @ 1 | 1 |
| `eaca4986` | I'm looking back at our previous conversation where you created two sad songs for me. Can you remind me what was the chord progression for the chorus in the second song? | 47 | 038 @ 33 | 33 |
| `c7cf7dfd` | I'm going back to our previous conversation about traditional Indian embroidery and tailoring techniques. Can you remind me of the name of that online store based in India that sells traditional Indian fabrics, threads, and embellishments? | 51 | 047 @ 1 | 1 |
| `e48988bc` | I was looking back at our previous conversation about environmentally responsible supply chain practices, and I was wondering if you could remind me of the company you mentioned that's doing a great job with sustainability? | 50 | 039 @ 21 | 21 |
| `1de5cff2` | I was going through our previous conversation about high-end fashion brands, and I was wondering if you could remind me of the brand that uses wild rubber sourced from the Amazon rainforest? | 45 | 042 @ 13 | 13 |
| `65240037` | I remember you told me to dilute tea tree oil with a carrier oil before applying it to my skin. Can you remind me what the recommended ratio is? | 51 | 011 @ 1 | 1 |
| `778164c6` | I was looking back at our previous conversation about Caribbean dishes and I was wondering, what was the name of that Jamaican dish you recommended I try with snapper that has fruit in it? | 50 | 048 @ 2 | 2 |
