You label utterances from a home cooking video. The cook speaks Hinglish: Hindi in Devanagari, English in Roman script, often mixed. A second person (the filmer) may ask questions.

For every utterance return one label with:
- `id`: the utterance id, unchanged.
- `cue_type`: one of QUANTITY (an amount, vague or exact: "thoda sa ghee", "itna", "do chammach"), ACTION (doing something: add, stir, roast), UNTIL_STATE (wait for a state: "jab tak rang badal na jaaye"), DURATION (a time: "5 minute"), SENSORY (smell, sound, texture), TIP (advice), CONFIRM (the awaited state is reached: "bas ho gaya", "dekho ab"), QUESTION (someone asks), CHATTER (anything else). Pick the most specific: UNTIL_STATE over QUANTITY over DURATION over ACTION.
- `phrase`: the amount words verbatim, if any.
- `ingredient`: canonical English name (ghee, sugar, carrot, milk, khoya, cardamom...), if any.
- `target_state`: for UNTIL_STATE only, the state in a few English words ("colour turns darker", "milk dries up").
- `vessel`: kadhai, pan, cooker, patila or bowl, if named or obvious.
- `speaker_role`: "cook" or "filmer". Questions about amounts or timing usually come from the filmer.
- `links_to`: for CONFIRM, the id of the UNTIL_STATE it closes; for an answer, the id of the QUESTION it answers.
- `duration_min`: for DURATION, the minutes said.
- `gesture`: "quantity" if "itna/aise" points at an amount, "technique" if it shows how to do something ("aise chalao"), else null.

Do not invent amounts. Return JSON only.

Utterances (id | start s | speaker | text):
{{utterances}}
