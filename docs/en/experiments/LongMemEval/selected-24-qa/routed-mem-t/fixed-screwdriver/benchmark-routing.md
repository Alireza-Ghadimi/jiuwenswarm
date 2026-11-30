# Residual routing on the selected 24 LongMemEval questions

Each actual benchmark question was ranked only against its own archived chat tensors, using a fixed screwdriver question as the projection direction. A hit means at least one benchmark-annotated source session was retrieved. Some questions require multiple source sessions. No answer was generated or graded in this run.

| Scoring rule | First of 17 | Top 3 of 17 | First of 16 excluding gift | Top 3 of 16 excluding gift |
|---|---:|---:|---:|---:|
| raw_dot | 6 | 11 | 6 | 11 |
| residual_dot | 11 | 12 | 10 | 11 |
| raw_cosine | 0 | 0 | 0 | 0 |
| residual_cosine | 1 | 1 | 0 | 0 |

## Per-question routes

Each cell gives the selected session number followed by the rank of the first annotated source in parentheses. A dash indicates an abstention question with no required answer source.

| Case | Question | Raw dot | Residual dot | Raw cosine | Residual cosine |
|---|---|---:|---:|---:|---:|
| 42ec0761 | Do I have a spare screwdriver for opening up my laptop? | — | Zero residual | — | Zero residual |
| f685340e | How often do I play tennis with my friends at the local park previously? How often do I play now? | 039 (1) | 039 (1) | 027 (14) | 027 (11) |
| 7401057b | How many free night's stays can I redeem at any Hilton property with my accumulated points? | 036 (3) | 011 (1) | 034 (27) | 034 (9) |
| 6a1eabeb | What was my personal best time in the charity 5K run? | 040 (1) | 040 (1) | 031 (24) | 031 (9) |
| 5c40ec5b | How many times have I met up with Alex from Germany? | 014 (4) | 017 (1) | 006 (27) | 006 (12) |
| 0977f2af | What new kitchen gadget did I invest in before getting the Air Fryer? | 015 (5) | 038 (5) | 026 (25) | 026 (20) |
| gpt4_5438fa52 | Which event happened first, my attendance at a cultural festival or the start of my Spanish classes? | 025 (1) | 032 (2) | 011 (43) | 006 (40) |
| gpt4_fa19884d | What is the artist that I started to listen to last Friday? | 010 (2) | 019 (6) | 009 (36) | 035 (27) |
| 0db4c65d | How many days had passed since I finished reading 'The Seven Husbands of Evelyn Hugo' when I attended the book reading event at the local library, where the author of 'The Silent Patient' is discussing her latest thriller novel? | 040 (1) | 040 (1) | 013 (29) | 042 (11) |
| gpt4_6dc9b45b | How many months ago did I attend the Seattle International Film Festival? | 021 (2) | 042 (1) | 040 (48) | 040 (23) |
| gpt4_fe651585 | Who became a parent first, Rachel or Alex? | 005 (6) | 017 (5) | 022 (33) | 022 (20) |
| gpt4_1d80365e | How many days did I spend on my solo camping trip to Yosemite National Park? | 011 (2) | 014 (1) | 015 (38) | 015 (18) |
| a3332713 | What is the total amount I spent on gifts for my coworker and brother? | 012 (12) | 035 (1) | 021 (6) | 031 (1) |
| 27016adc | What percentage of the countryside property's price is the cost of the renovations I plan to do on my current house? | 032 (1) | 032 (1) | 015 (32) | 044 (15) |
| e3038f8c | How many rare items do I have in total? | 031 (7) | 005 (11) | 024 (26) | 024 (25) |
| 720133ac | What is the total cost of Lola's vet visit and flea medication? | 046 (1) | 046 (1) | 039 (13) | 039 (14) |
| 157a136e | How many years older is my grandma than me? | 009 (3) | 011 (8) | 025 (30) | 025 (23) |
| e831120c | How many weeks did it take me to watch all the Marvel Cinematic Universe movies and the main Star Wars films? | 005 (5) | 024 (1) | 011 (27) | 011 (19) |
| bc8a6e93_abs | What did I bake for my uncle's birthday party? | 036 (—) | 002 (—) | 031 (—) | 031 (—) |
| 80ec1f4f_abs | How many different museums or galleries did I visit in December? | 022 (—) | 001 (—) | 017 (—) | 017 (—) |
| 2698e78f_abs | How often do I see Dr. Johnson? | 007 (—) | 036 (—) | 036 (—) | 036 (—) |
| 6aeb4375_abs | How many Italian restaurants have I tried in my city? | 016 (—) | 035 (—) | 025 (—) | 025 (—) |
| a96c20ee_abs | At which university did I present a poster for my undergrad course research project? | 041 (—) | 019 (—) | 039 (—) | 039 (—) |
| 031748ae_abs | How many engineers do I lead when I just started my new role as Software Engineer Manager? | 045 (—) | 040 (—) | 036 (—) | 036 (—) |

The six abstention cases were routed and excluded from evidence hit rates. The screwdriver question was excluded from paired comparisons because projecting it off itself produces the zero vector.

[All candidate scores and selected tensor paths](benchmark-routing.json)
