# Project brief

## What and who
Andaaz Se ("by estimation") turns a phone video of someone cooking and talking in Hinglish, such as a grandmother making gajar ka halwa, into a recipe a first-timer can follow. Home cooks measure by feel ("thoda sa ghee", "jab tak rang badal jaaye"). The product resolves each vague phrase against the right moment in the video, shows an honest range instead of a fake number, and attaches a looping "it should look like this" clip to every step. Built for families who want to keep oral recipes, and for first-time cooks who learn from them.

## Goal
Win a place in the WeMakeDevs AWS Winter hackathon (idea "Andaaz Se"; theme: winter and festive season). Submit by Sun 20 Dec 2026 23:59 IST; our target is 21:30 IST. A submission is a public repo, a writeup and a YouTube demo of at most 3 minutes that shows AWS in use. Judging: idea and impact, built on AWS, design and usability, execution, demo video.

## Success criteria
- A consented sample video goes in and a recipe card comes out, end to end, on the deployed or local build.
- "Thoda sa"/"itna"/"aise" become ranges tied to a video frame; "jab tak X" shows a before and done pair even when X appears minutes later.
- Uncertain items become at most 6 Ask Dadi questions; answering one updates the recipe.
- Mini-eval on 2 videos reports real numbers (quantities confirmed, done-frames correct) and a side-by-side against a one-shot Gemini baseline.
- Everything runs free (AWS Free plan credits, Gemini free tier, open source), with a $5 AWS budget alert.

## Constraints
- Rules (wemakedevs.org/aws/rules): AWS services or AWS open source must be used and shown in the demo; only work done after 17 Dec counts; student verification on AWS Builder Center is mandatory; AI tools must be listed in the writeup; third-party code needs credit and a licence.
- Teams of 1 to 4; assume AI tools from more than one vendor are in use.

## Out of scope
- Live capture, nutrition, multi-cook merging, a public recipe feed, accounts beyond a simple family cookbook.
- Claims of accuracy beyond the measured mini-eval.
- Recording or processing anyone without consent.
