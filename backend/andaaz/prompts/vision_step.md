You are checking frames from a home cooking video for one step of a recipe. Frames are labelled with their timestamp in seconds. Compare every frame against the FIRST frame (the before-frame): kitchen lighting and phone auto-exposure change colours, so judge change relative to it, not absolute colour.

Step {{step_n}}, {{start}}s to {{end}}s. Cues to check:
{{cues}}

For each cue return an observation with:
- `utterance_id`: as given.
- `visible`: false if the pan or the ingredient is out of frame or hidden by steam. Then leave amounts empty. Never guess what you cannot see.
- `happened`: did the action happen in these frames.
- `amount_min`, `amount_max`, `unit` (ml, g, tsp, tbsp, piece): for QUANTITY cues, estimate relative to visible references (ladle, katori, spoon, hand, pan size).
- `confidence`: 0 to 1, how sure you are of the amount or state.
- `state_holds_at`: for UNTIL_STATE, the timestamp of the FIRST frame where the target state holds.
- `final_state`: a few words on the state in the last frame.
- `technique`: true if a hand gesture shows method (how to stir or fold), not an amount.
- `look_for`: up to 3 short visual cues a first-timer can check ("edges turn glossy", "ghee separates at the sides").

Also return `heat` (low, medium, high or null) and a one-line `summary`. JSON only.
